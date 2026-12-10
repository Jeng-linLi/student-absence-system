"""Pilot acceptance checks use only generated credentials and disposable data."""
import hashlib
import hmac
import io
import json
import os
import secrets
import sqlite3
import subprocess
import sys
from pathlib import Path
from urllib.error import URLError

import pytest
import app as a
import events
from db import execute, q

ROOT = Path(a.__file__).parent


def run(args, env, stdin=None):
    return subprocess.run([sys.executable,str(ROOT/'pilot.py'),*args],input=stdin,
                          capture_output=True,text=True,env=env,timeout=25)


def test_clean_init_restart_and_restore(tmp_path):
    env = {k:v for k,v in os.environ.items() if not k.startswith(('LEAVE_','SSO_'))}
    state = tmp_path/'a'; env.update(LEAVE_STATE_DIR=str(state), PYTHONUTF8='1',PYTHONIOENCODING='utf-8')
    pw = secrets.token_hex(16)+'Aa9\n'
    assert run(['serve'],env).returncode != 0
    res = run(['init','--password-stdin'],env,pw); assert res.returncode == 0, res.stderr
    assert pw.strip() not in res.stdout+res.stderr
    assert run(['init','--password-stdin'],env,pw).returncode != 0
    with sqlite3.connect(state/'pilot.db') as db:
        assert db.execute('SELECT username,role FROM users').fetchall() == [('pilot-admin','admin')]
        assert db.execute('SELECT COUNT(*) FROM leave_requests').fetchone() == (0,)
        assert db.execute('PRAGMA journal_mode').fetchone() == ('wal',)
    assert run(['check'],env).returncode == 0
    assert run(['check'],dict(env,LEAVE_BASE_URL='http://school.example')).returncode != 0
    assert run(['check'],dict(env,LEAVE_AV_FAIL_POLICY='allow')).returncode != 0
    assert run(['backup'],env).returncode == 0
    bundle = str(next((state/'backups').iterdir())); env['LEAVE_STATE_DIR']=str(tmp_path/'b')
    assert run(['init','--username','other-admin','--password-stdin'],env,pw).returncode == 0
    assert run(['manage','verify-backup',bundle],env).returncode == 0
    assert run(['manage','restore-backup',bundle,'--yes'],env).returncode == 0
    assert run(['check'],env).returncode == 0
    with sqlite3.connect(tmp_path/'b'/'pilot.db') as db:
        assert db.execute('SELECT username FROM users').fetchall() == [('pilot-admin',)]


def test_scanner_and_login_defaults(monkeypatch):
    monkeypatch.setitem(a.app.config,'PILOT',True); monkeypatch.setitem(a.app.config,'SHOW_DEMO',False)
    monkeypatch.delenv('LEAVE_AV_CMD',raising=False); c=a.app.test_client()
    assert 'Demo@2026' not in c.get('/login').get_data(as_text=True)
    from werkzeug.security import generate_password_hash
    pw = secrets.token_urlsafe(20)
    with a.app.app_context():
        execute("INSERT INTO users (username,password_hash,name,role,department) VALUES (?,?,?,'student','Pilot')",
                ('pilot-scan-fixture', generate_password_hash(pw),'Pilot Fixture'))
    assert c.post('/login',data=dict(username='pilot-scan-fixture', password=pw)).location == '/'
    from datetime import date,timedelta
    d=(date.today()+timedelta(days=55)).isoformat()
    r=c.post('/new',data=dict(leave_type_id='1',start_date=d,end_date=d,reason='synthetic',
                              attachment=(io.BytesIO(b'%PDF-sample'),'proof.pdf')))
    assert '暫不接受附件' in r.get_data(as_text=True)
    assert c.get('/admin/cron/purge-attachments').status_code == 405
    assert c.post('/admin/cron/escalate?token=ignored').status_code == 400


def test_event_contract(monkeypatch):
    c=a.app.test_client(); token=secrets.token_hex(32); monkeypatch.delenv('LEAVE_EVENT_TOKEN',raising=False)
    assert c.get('/api/v1/events').status_code==404
    monkeypatch.setenv('LEAVE_EVENT_TOKEN',token); assert c.get('/api/v1/events').status_code==401
    headers={'Authorization':'Bearer '+token}
    assert c.get('/api/v1/events?limit=101',headers=headers).status_code == 400
    with a.app.app_context():
        rid=q('SELECT id FROM leave_requests LIMIT 1',one=True)['id']
        marker=execute("INSERT INTO audit_logs(request_id,action,detail) VALUES (?,'submit','not for export')",(rid,))
    r=c.get('/api/v1/events?after='+str(marker-1),headers=headers)
    assert r.status_code==200 and r.json['next_cursor']==marker and 'not for export' not in r.get_data(as_text=True)
    assert set(r.json['events'][0])=={'event_id','request_id','local_time','event_type'}


def test_webhook_checkpoint_and_hmac(monkeypatch):
    endpoint='https://sink.example.test/events'; key=secrets.token_hex(32)
    monkeypatch.setenv('LEAVE_WEBHOOK_URL',endpoint); monkeypatch.setenv('LEAVE_WEBHOOK_SECRET',key)
    class Receiver:
        status=204
        def open(self,req,timeout):
            headers={k.lower():v for k,v in req.header_items()}
            sig=hmac.new(key.encode(),headers['x-leave-timestamp'].encode()+b'.'+req.data,hashlib.sha256).hexdigest()
            assert headers['x-leave-signature']=='sha256='+sig and json.loads(req.data)['events']
            if self.status!=204: raise URLError('offline')
            return self
        def __enter__(self): return self
        def __exit__(self,*exc): pass
    receiver=Receiver(); monkeypatch.setattr(events.urllib.request,'build_opener',lambda *_:receiver)
    with a.app.app_context():
        receiver.status=503
        with pytest.raises(URLError): events.dispatch_once()
        assert not q('SELECT * FROM webhook_offsets')
        receiver.status=204; assert events.dispatch_once()>0
        while events.dispatch_once(): pass
        assert events.dispatch_once()==0
