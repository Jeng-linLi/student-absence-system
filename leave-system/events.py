"""Versioned, read-only integration feed. The sink owns its last committed cursor."""
import hashlib
import hmac
import json
import os
import time
import urllib.request
from flask import Blueprint, jsonify, request
from db import execute, q
from sso import NoRedirect, is_https_url

bp = Blueprint('workflow_events', __name__)


def page(after, limit):
    rows = q("SELECT id AS event_id, request_id, action AS event_type, created_at AS local_time "
             "FROM audit_logs WHERE id>? AND request_id IS NOT NULL AND action IN "
             "('submit','approve','reject','withdraw') ORDER BY id LIMIT ?", (after,limit+1))
    events = [dict(row) for row in rows[:limit]]
    return dict(version=1, events=events, next_cursor=events[-1]['event_id'] if events else after,
                has_more=len(rows)>limit)


@bp.get('/api/v1/events')
def events_feed():
    secret = os.getenv('LEAVE_EVENT_TOKEN','')
    if len(secret) < 32: return jsonify(error='disabled'),404
    auth = request.headers.get('Authorization','').encode()
    if not hmac.compare_digest(auth, ('Bearer '+secret).encode()):
        return jsonify(error='unauthorized'),401
    try:
        after = int(request.args.get('after','0')); limit = int(request.args.get('limit','50'))
        if not (0 <= after < 2**63 and 1 <= limit <= 100): raise ValueError()
    except ValueError:
        return jsonify(error='invalid_cursor_or_limit'),400
    result = page(after,limit)
    response = jsonify(result); response.headers['Cache-Control']='no-store'; return response


def dispatch_once():
    """One batch per invocation, at-least-once, no redirects. No student data in payload."""
    endpoint = os.getenv('LEAVE_WEBHOOK_URL',''); key = os.getenv('LEAVE_WEBHOOK_SECRET','')
    if not is_https_url(endpoint) or len(key) < 32: raise ValueError('Webhook requires HTTPS and a random secret of at least 32 characters.')
    sink = hashlib.sha256(endpoint.encode()).hexdigest()
    from db import using_postgres
    if not using_postgres():
        execute('CREATE TABLE IF NOT EXISTS webhook_offsets (sink TEXT PRIMARY KEY, cursor INTEGER NOT NULL)')
    current = q('SELECT cursor FROM webhook_offsets WHERE sink=?',(sink,),one=True)
    batch = page(current['cursor'] if current else 0,50)
    if not batch['events']: return 0
    body = json.dumps(batch,separators=(',',':')).encode(); ts = str(int(time.time()))
    sig = hmac.new(key.encode(),ts.encode()+b'.'+body,hashlib.sha256).hexdigest()
    req = urllib.request.Request(endpoint,data=body,headers={'Content-Type':'application/json',
          'X-Leave-Timestamp':ts,'X-Leave-Signature':'sha256='+sig},method='POST')
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=8) as response:
        if not 200 <= response.status < 300: raise ValueError('Webhook not acknowledged')
    execute('INSERT INTO webhook_offsets VALUES (?,?) ON CONFLICT(sink) DO UPDATE SET '
            'cursor=CASE WHEN webhook_offsets.cursor>excluded.cursor THEN webhook_offsets.cursor ELSE excluded.cursor END',(sink,batch['next_cursor']))
    return len(batch['events'])
