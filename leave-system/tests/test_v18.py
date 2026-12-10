"""OIDC: signed offline tokens, one-use challenge and explicit campus mapping."""
import time
from types import SimpleNamespace
from urllib.parse import urlsplit, parse_qs

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
import app as routes
import sso
from db import execute, q

ISS = 'https://idp.example.edu'
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def oidc(monkeypatch):
    for k, v in dict(ISSUER=ISS, CLIENT_ID='pilot', CLIENT_SECRET='offline',
                     JWKS_URL=ISS+'/keys', TOKEN_URL=ISS+'/token', AUTHORIZE_URL=ISS+'/authorize',
                     REDIRECT_URI='https://leave.example.edu/callback').items():
        monkeypatch.setitem(routes.app.config, 'SSO_'+k, v)
    monkeypatch.setattr(sso, 'key_client', lambda url: SimpleNamespace(
        get_signing_key_from_jwt=lambda raw: SimpleNamespace(key=KEY.public_key())))
    with routes.app.app_context():
        uid = q("SELECT id FROM users WHERE username='T001'", one=True)['id']
        execute('INSERT OR IGNORE INTO oidc_bindings VALUES (?,?,?)', (ISS, 'bound', uid))
        yield routes.app.test_client()


def start(client):
    response = client.get('/login/sso')
    assert response.status_code == 302 and response.location.startswith(ISS+'/authorize?')
    return {k:v[0] for k,v in parse_qs(urlsplit(response.location).query).items()}


def claims(nonce):
    now = int(time.time())
    return dict(iss=ISS, aud='pilot', iat=now, exp=now+300, sub='bound', nonce=nonce)


def callback(client, state):
    return client.get('/callback', query_string=dict(code='offline-code', state=state)).location


def sign(monkeypatch, data, key=KEY):
    monkeypatch.setattr(routes, 'exchange_code', lambda code: {'id_token': jwt.encode(data, key, algorithm='RS256')})


def test_signed_callback(oidc, monkeypatch):
    a = start(oidc); sign(monkeypatch, claims(a['nonce']))
    assert callback(oidc, a['state']) == '/'
    assert oidc.get('/').status_code == 200
    assert callback(oidc, a['state']) == '/login'


@pytest.mark.parametrize('change', [dict(iss=ISS+'/other'), dict(aud='other'), dict(nonce='other'),
                         dict(exp=2), dict(iat=9999999999), dict(sub='unmapped', preferred_username='admin'),
                         dict(aud=['pilot','second']), dict(azp='other'), dict(sub='')])
def test_reject_invalid_claim(oidc, monkeypatch, change):
    a = start(oidc); data = claims(a['nonce']); data.update(change); sign(monkeypatch, data)
    assert callback(oidc, a['state']) == '/login'
    assert oidc.get('/').status_code == 302


def test_reject_wrong_key(oidc, monkeypatch):
    a = start(oidc); sign(monkeypatch, claims(a['nonce']), rsa.generate_private_key(public_exponent=65537, key_size=2048))
    assert callback(oidc, a['state']) == '/login'


def test_reject_missing_token(oidc, monkeypatch):
    a = start(oidc); monkeypatch.setattr(routes, 'exchange_code', lambda code: {'access_token':'offline'})
    assert callback(oidc, a['state']) == '/login'


def test_bad_state_prevents_exchange(oidc, monkeypatch):
    start(oidc); calls = []; monkeypatch.setattr(routes, 'exchange_code', lambda code: calls.append(code))
    assert callback(oidc, 'other') == '/login' and not calls


def test_config_requires_https(oidc, monkeypatch):
    monkeypatch.setitem(routes.app.config, 'SSO_JWKS_URL', 'http://idp.example.edu/keys')
    assert not sso.sso_configured() and oidc.get('/login/sso').location == '/login'


def test_local_fallback(oidc):
    assert oidc.post('/login', data={'username':'admin', 'password':'Demo@2026'}).location == '/'
