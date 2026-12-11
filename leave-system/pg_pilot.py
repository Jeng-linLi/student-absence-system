"""Single-campus PostgreSQL evaluation. Start with a verified, offline pilot snapshot."""
import argparse
import os
from pathlib import Path
import secrets
import sys
import tempfile
from urllib.parse import urlsplit

import psycopg
from backup import BackupError, create_backup, verify_backup, _copy_uploads
from pg_store import connect, import_snapshot, export_snapshot


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    sub.add_parser('import-backup').add_argument('bundle', type=Path)
    for name in ('check', 'serve', 'backup', 'dispatch'):
        sub.add_parser(name)
    bind = sub.add_parser('bind-sso'); bind.add_argument('username'); bind.add_argument('subject')
    cli = sub.add_parser('manage'); cli.add_argument('args', nargs=argparse.REMAINDER)
    args = p.parse_args()
    if not os.getenv('LEAVE_STATE_DIR'):
        raise ValueError('Set LEAVE_STATE_DIR to a private site-specific directory.')
    state = Path(os.environ['LEAVE_STATE_DIR']).resolve()
    if args.cmd == 'import-backup':
        bundle = args.bundle.resolve()
        if state == bundle or bundle in state.parents or state in bundle.parents or state.exists():
            raise ValueError('Use a new, nonexistent state directory outside the input bundle.')
        if not state.parent.is_dir():
            raise ValueError('Create the private parent directory first.')
        if not verify_backup(bundle)['includes_uploads']:
            raise ValueError('Database-only backups cannot be migrated.')
        with connect() as pg, tempfile.TemporaryDirectory(dir=state.parent, prefix='.pg-stage-') as tmp:
            stage = Path(tmp)/'state'; stage.mkdir(mode=0o700)
            with pg.transaction():
                site = secrets.token_hex(32)
                import_snapshot(pg,bundle,site)
                _copy_uploads(bundle/'uploads',stage/'uploads')
                (stage/'session.key').write_text(secrets.token_urlsafe(48),encoding='ascii')
                (stage/'session.key').chmod(0o600)
                (stage/'site.id').write_text(site,encoding='ascii')
                # Use exclusive mkdir to protect a concurrently created destination.
                state.mkdir(mode=0o700)
                for item in stage.iterdir():
                    item.rename(state/item.name)
        print('Migration complete. Source unchanged. Run check before serving.'); return
    if not (state/'site.id').is_file() or not (state/'session.key').is_file():
        raise ValueError('Not an initialized PostgreSQL site directory.')
    secret = (state/'session.key').read_text().strip()
    if len(secret)<48: raise ValueError('Invalid session key.')
    base=os.getenv('LEAVE_BASE_URL','http://127.0.0.1:5055').rstrip('/'); u=urlsplit(base)
    if base!='http://127.0.0.1:5055' and (u.scheme!='https' or not u.hostname or u.username or u.password or u.path or u.query or u.fragment):
        raise ValueError('Use loopback or an HTTPS origin behind the trusted proxy.')
    if os.getenv('LEAVE_DEBUG')=='1' or os.getenv('LEAVE_AV_FAIL_POLICY','reject')!='reject':
        raise ValueError('Debug or fail-open scanning is forbidden.')
    if os.getenv('LEAVE_AV_CMD') and '{file}' not in os.environ['LEAVE_AV_CMD']:
        raise ValueError('Invalid scanner command.')
    if os.getenv('LEAVE_SMTP_HOST') and os.getenv('LEAVE_SMTP_TLS','1')!='1':
        raise ValueError('SMTP requires STARTTLS.')
    for key in ('LEAVE_EVENT_TOKEN','LEAVE_CRON_TOKEN'):
        if os.getenv(key) and (u.scheme!='https' or len(os.environ[key])<32):
            raise ValueError('External tokens require HTTPS and a strong secret.')
    os.environ.update(LEAVE_SECRET=secret, LEAVE_PG_ACTIVE='1',LEAVE_PILOT='1',LEAVE_DEMO='0',LEAVE_DEBUG='0',LEAVE_BASE_URL=base,LEAVE_COOKIE_SECURE='1' if u.scheme=='https' else '0',LEAVE_UPLOAD_DIR=str(state/'uploads'),LEAVE_ATTACHMENT_BACKUP_DIR=str(state/'purged'))
    with connect() as pg:
        if not pg.execute('SELECT 1 FROM pilot_binding WHERE site_id=%s',((state/'site.id').read_text().strip(),)).fetchone():
            raise ValueError('Database and local site directory do not match.')
        if not pg.execute("SELECT id FROM users WHERE role='admin' AND active=1 LIMIT 1").fetchone():
            raise ValueError('No active administrator.')
        if args.cmd=='backup':
            with tempfile.TemporaryDirectory(dir=state) as tmp:
                snap=Path(tmp)/'portable.db'; export_snapshot(pg,snap)
                result=create_backup(snap,state/'uploads',state/'backups',app_version='pg-evaluation-1')
            print('Verified backup:',result['bundle_path']); return
    import app as a
    with a.app.app_context():
        if any(os.getenv(k) for k in ('SSO_ISSUER','SSO_JWKS_URL','SSO_CLIENT_ID','SSO_CLIENT_SECRET','SSO_AUTHORIZE_URL','SSO_TOKEN_URL','SSO_REDIRECT_URI')):
            if not a.sso_configured() or os.getenv('SSO_REDIRECT_URI')!=base+'/callback':
                raise ValueError('Invalid OIDC configuration or callback.')
        if args.cmd=='check':
            print('PostgreSQL: site binding and active administrator verified.'); return
        if args.cmd=='bind-sso':
            if not a.sso_configured() or not 0<len(args.subject)<=255:
                raise ValueError('Enable OIDC and supply the verified immutable subject.')
            with a.transaction():
                user=a.q('SELECT id FROM users WHERE username=? AND active=1',(args.username,),one=True)
                if not user: raise ValueError('No active local user.')
                a.execute('INSERT INTO oidc_bindings VALUES (?,?,?)',(os.environ['SSO_ISSUER'],args.subject,user['id']))
                a.log_action(None,None,'sso_binding',f"CLI binding for local user #{user['id']}")
            return
        if args.cmd=='dispatch':
            from events import dispatch_once
            print('Acknowledged events:',dispatch_once()); return
        if args.cmd=='manage':
            if not args.args or args.args[0] not in {'import-timetable','import-calendar','av-scan','send-digests','purge-attachments'}:
                raise ValueError('Use an allowed management command; SQLite restore is forbidden.')
            from flask.cli import ScriptInfo
            a.app.cli.main(args=args.args,obj=ScriptInfo(create_app=lambda:a.app)); return
    from waitress import serve
    print('Listening on http://127.0.0.1:5055',flush=True)
    serve(a.app,host='127.0.0.1',port=5055,threads=4,max_request_body_size=a.app.config['MAX_CONTENT_LENGTH']+65536)

if __name__=='__main__':
    try:
        main()
    except psycopg.Error as e:
        sys.exit('PostgreSQL operation failed (SQLSTATE '+str(e.sqlstate or 'connection')+'). Check the private server logs.')
    except (OSError,ValueError,BackupError) as e:
        sys.exit(str(e))
