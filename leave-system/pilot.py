"""Single-host pilot entry point. The state directory must be private to the service account."""
import argparse
import getpass
import os
import secrets
import sqlite3
import sys
from pathlib import Path
from urllib.parse import urlsplit


def configure(args):
    if os.getenv('LEAVE_PG_DSN') or os.getenv('LEAVE_PG_ACTIVE'):
        raise ValueError('This launcher is SQLite only. Use pg_pilot.py for PostgreSQL.')
    home = Path(sys.executable if getattr(sys, 'frozen', False) else __file__).resolve().parent
    state = Path(os.getenv('LEAVE_STATE_DIR') or home / '.pilot-state').resolve()
    key = state / 'session.key'
    if args.command == 'init':
        if state.exists() and any(state.iterdir()):
            raise ValueError('Initialization requires an empty state directory; nothing was overwritten.')
        state.mkdir(parents=True, exist_ok=True, mode=0o700)
    elif not key.is_file() or not (state/'pilot.db').is_file():
        raise ValueError('Pilot not initialized. Run: python pilot.py init')
    base = os.getenv('LEAVE_BASE_URL', 'http://127.0.0.1:5055').rstrip('/')
    u = urlsplit(base)
    if base != 'http://127.0.0.1:5055' and (u.scheme != 'https' or not u.hostname or u.username or u.password or u.query or u.fragment or u.path):
        raise ValueError('Use the default loopback origin or an HTTPS origin behind a trusted reverse proxy.')
    if os.getenv('LEAVE_DEBUG') == '1' or os.getenv('LEAVE_AV_FAIL_POLICY', 'reject') != 'reject':
        raise ValueError('Pilot forbids debug mode and fail-open scanning.')
    if os.getenv('LEAVE_EVENT_TOKEN') and (len(os.environ['LEAVE_EVENT_TOKEN']) < 32 or u.scheme != 'https'):
        raise ValueError('Event export requires HTTPS and a random token of at least 32 characters.')
    if os.getenv('LEAVE_SMTP_HOST') and os.getenv('LEAVE_SMTP_TLS','1') != '1':
        raise ValueError('SMTP requires STARTTLS in pilot mode.')
    if os.getenv('LEAVE_CRON_TOKEN') and len(os.environ['LEAVE_CRON_TOKEN']) < 32:
        raise ValueError('Cron requires a random token of at least 32 characters.')
    if args.command == 'init':
        # Validate the bootstrap password before creating any persistent credential.
        from utils import validate_password, valid_username
        if not valid_username(args.username):
            raise ValueError('Invalid administrator username.')
        if args.password_stdin and sys.stdin.isatty():
            raise ValueError('--password-stdin requires a pipe from your secret manager.')
        pw = sys.stdin.readline().rstrip('\r\n') if args.password_stdin else getpass.getpass('New administrator password (12+ characters): ')
        if (not args.password_stdin and pw != getpass.getpass('Confirm password: ')) or len(pw) < 12 or validate_password(pw, args.username):
            raise ValueError('Password mismatch or insufficient strength.')
        with os.fdopen(os.open(key, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'w') as f:
            f.write(secrets.token_urlsafe(48))
    else:
        pw = None
    secret = key.read_text().strip()
    if len(secret) < 48:
        raise ValueError('Invalid session key; restore it from secure storage.')
    if os.getenv('LEAVE_AV_CMD') and '{file}' not in os.environ['LEAVE_AV_CMD']:
        raise ValueError('The scanner command requires a separate {file} argument.')
    os.environ.update(LEAVE_SECRET=secret, LEAVE_PILOT='1', LEAVE_DEMO='0', LEAVE_DEBUG='0',
                      LEAVE_COOKIE_SECURE='1' if u.scheme == 'https' else '0', LEAVE_BASE_URL=base,
                      LEAVE_DB=str(state/'pilot.db'), LEAVE_UPLOAD_DIR=str(state/'uploads'),
                      LEAVE_ATTACHMENT_BACKUP_DIR=str(state/'purged'))
    return state, pw


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest='command', required=True)
    init = cmds.add_parser('init'); init.add_argument('--username', default='pilot-admin')
    init.add_argument('--password-stdin', action='store_true', help='Read bootstrap password from a pipe (not argv).')
    cmds.add_parser('serve'); cmds.add_parser('check'); cmds.add_parser('backup'); cmds.add_parser('dispatch')
    cli = cmds.add_parser('manage'); cli.add_argument('flask_args', nargs=argparse.REMAINDER)
    bind = cmds.add_parser('bind-sso'); bind.add_argument('username'); bind.add_argument('subject')
    if argv is None and len(sys.argv) == 1 and getattr(sys, 'frozen', False):
        folder = Path(os.getenv('LEAVE_STATE_DIR') or Path(sys.executable).parent / '.pilot-state')
        if not (folder / 'pilot.db').exists():
            main(['init'])
        argv = ['serve']
    args = parser.parse_args(argv)
    state, pw = configure(args)
    import app as a
    from db import get_db, init_db, execute, q, transaction
    from sso import sso_configured
    from werkzeug.security import generate_password_hash
    if any(os.getenv(k) for k in ('SSO_CLIENT_ID', 'SSO_ISSUER','SSO_JWKS_URL','SSO_AUTHORIZE_URL','SSO_TOKEN_URL','SSO_REDIRECT_URI','SSO_CLIENT_SECRET')):
        with a.app.app_context():
            if not sso_configured() or os.getenv('SSO_REDIRECT_URI') != os.environ['LEAVE_BASE_URL']+'/callback':
                raise ValueError('Incomplete or unsafe OIDC configuration. Check HTTPS origin and callback.')
    with a.app.app_context():
        if args.command == 'init':
            init_db()
            get_db().execute('PRAGMA journal_mode=WAL')
            with transaction():
                execute('CREATE TABLE pilot_installation (version INTEGER PRIMARY KEY CHECK(version=1))')
                execute('INSERT INTO pilot_installation VALUES (1)')
                execute('INSERT INTO users (username,password_hash,name,role) VALUES (?,?,?,?)',
                        (args.username, generate_password_hash(pw), '試點管理員', 'admin'))
                execute('INSERT INTO leave_types (code,name) VALUES (?,?)', ('personal','事假'))
            print('Initialized: one administrator, one leave type, no students or requests.')
            return
        # Never serve a demo DB or create a fresh DB implicitly on restart.
        if not q('SELECT version FROM pilot_installation WHERE version=1', one=True):
            raise ValueError('Not a pilot database.')
        if args.command == 'serve':
            get_db().execute('PRAGMA journal_mode=WAL').fetchone()
        if args.command == 'check':
            if not q("SELECT id FROM users WHERE role='admin' AND active=1 LIMIT 1", one=True):
                raise ValueError('No active administrator.')
            if get_db().execute('PRAGMA quick_check').fetchone()[0] != 'ok':
                raise ValueError('Database integrity check failed.')
            print('Database: OK | OIDC: '+('configured' if sso_configured() else 'off')+
                  ' | attachments: '+('scanner configured (verify engine)' if a.av_configured() else 'disabled')+
                  ' | mail: '+('configured' if a._smtp_configured() else 'off'))
            return
        if args.command == 'bind-sso':
            if not sso_configured() or not 0 < len(args.subject) <= 255:
                raise ValueError('Configure OIDC and supply the verified immutable subject first.')
            user = q('SELECT id FROM users WHERE username=? AND active=1', (args.username,), one=True)
            if not user: raise ValueError('No active local user.')
            with transaction():
                execute('INSERT INTO oidc_bindings VALUES (?,?,?)', (os.environ['SSO_ISSUER'],args.subject,user['id']))
                a.log_action(None, None, 'sso_binding', f"CLI binding for local user #{user['id']}")
            return
        if args.command == 'dispatch':
            from events import dispatch_once
            print('Acknowledged events:', dispatch_once()); return
        if args.command == 'backup':
            result = a.create_backup(a.DB_PATH, a.UPLOAD_DIR, app_version=a.APP_VERSION)
            a.verify_backup(result['bundle_path']); print('Verified backup:',result['bundle_path']); return
        if args.command == 'manage':
            allowed = {'verify-backup','restore-backup','import-calendar','import-timetable','send-digests','av-scan','purge-attachments'}
            if not args.flask_args or args.flask_args[0] not in allowed:
                raise ValueError('Allowed management commands: '+', '.join(sorted(allowed)))
            a.close_db()  # Windows cannot atomically replace a DB with an open connection.
            from flask.cli import ScriptInfo
            a.app.cli.main(args=args.flask_args, prog_name='pilot.py manage', obj=ScriptInfo(create_app=lambda:a.app)); return
    from waitress import serve
    print('Listening on http://127.0.0.1:5055 (Ctrl+C to stop)', flush=True)
    serve(a.app, host='127.0.0.1', port=5055, threads=4, max_request_body_size=a.app.config['MAX_CONTENT_LENGTH']+65536)


if __name__ == '__main__':
    try: main()
    except (ValueError, OSError, sqlite3.Error) as e:
        sys.exit('Pilot: '+str(e))
