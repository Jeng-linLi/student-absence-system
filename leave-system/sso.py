"""OIDC code flow. Only operator-bound (issuer, subject) identities can sign in."""
import json
import secrets
import urllib.parse
import urllib.request
from functools import lru_cache

import jwt
from flask import current_app


def sso_settings():
    keys = ('client_id', 'client_secret', 'authorize_url', 'token_url', 'userinfo_url',
            'redirect_uri', 'issuer', 'jwks_url', 'scopes')
    s = {k: current_app.config.get('SSO_' + k.upper(), '') for k in keys}
    s['scopes'] = s['scopes'] or 'openid'
    return s


def is_https_url(value):
    try:
        u = urllib.parse.urlsplit(value)
        return bool(u.scheme == 'https' and u.hostname and not u.username and not u.password
                    and not u.fragment and not any(c.isspace() for c in value))
    except ValueError:
        return False


def sso_configured():
    s = sso_settings()
    return bool(s['client_id'] and s['client_secret'] and 'openid' in s['scopes'].split()
                and all(is_https_url(s[k]) for k in
                        ('issuer', 'jwks_url', 'authorize_url', 'token_url', 'redirect_uri')))


def authorize_url(state, nonce):
    s = sso_settings()
    params = dict(response_type='code', client_id=s['client_id'], redirect_uri=s['redirect_uri'],
                  scope=s['scopes'], state=state, nonce=nonce)
    return s['authorize_url'] + ('&' if '?' in s['authorize_url'] else '?') + urllib.parse.urlencode(params)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def exchange_code(code):
    s = sso_settings()
    data = dict(grant_type='authorization_code', code=code, redirect_uri=s['redirect_uri'],
                client_id=s['client_id'], client_secret=s['client_secret'])
    req = urllib.request.Request(s['token_url'], data=urllib.parse.urlencode(data).encode(),
                                 headers={'Accept': 'application/json'})
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=10) as resp:
        return json.loads(resp.read(131073))


@lru_cache(maxsize=4)
def key_client(url):
    return jwt.PyJWKClient(url, timeout=5)


def verify_identity(raw, nonce):
    if not isinstance(raw, str) or not raw or len(raw) > 32768 or not nonce:
        raise ValueError('Missing identity proof')
    s = sso_settings()
    key = key_client(s['jwks_url']).get_signing_key_from_jwt(raw).key
    claims = jwt.decode(raw, key, algorithms=['RS256'], audience=s['client_id'], issuer=s['issuer'],
                        options={'require': ['exp', 'iat', 'aud', 'iss', 'sub', 'nonce']})
    aud = claims['aud']
    if ('azp' in claims or isinstance(aud, list) and len(aud) > 1) and claims.get('azp') != s['client_id']:
        raise ValueError('Wrong authorized party')
    if not isinstance(claims['nonce'], str) or not secrets.compare_digest(claims['nonce'], nonce):
        raise ValueError('Invalid nonce')
    if not isinstance(claims['sub'], str) or not 0 < len(claims['sub']) <= 255:
        raise ValueError('Invalid subject')
    return claims


def resolve_user(claims):
    from db import q
    return q('SELECT u.* FROM oidc_bindings b JOIN users u ON u.id=b.user_id '
             'WHERE b.issuer=? AND b.subject=? AND u.active=1',
             (claims['iss'], claims['sub']), one=True)
