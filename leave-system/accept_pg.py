"""End-to-end evaluation on a NEW disposable PostgreSQL cluster. Never accepts a target URL."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing,contextmanager
from datetime import date,timedelta
import os
from pathlib import Path
import re
import secrets
import socket
import sqlite3
import subprocess as sp
import sys
import tempfile
import threading
import time
from urllib.parse import quote
import psycopg
from accept_pilot import Browser
from backup import create_backup, verify_backup, DATABASE_NAME

HERE=Path(__file__).resolve().parent


def run(cmd,env,stdin=None,good=True):
    r=sp.run(list(map(str,cmd)),env=env,input=stdin,text=True,encoding='utf-8',errors='replace',capture_output=True,timeout=90)
    if (r.returncode==0)!=good:
        raise RuntimeError(f'{Path(cmd[0]).name} unexpected exit {r.returncode}: {r.stderr[-1500:]} {r.stdout[-400:]}')
    return r.stdout


@contextmanager
def running(cmd,env,ready,stop=None):
    seen=threading.Event(); lines=[]
    proc=sp.Popen(list(map(str,cmd)),env=env,stdout=sp.PIPE,stderr=sp.STDOUT,text=True,encoding='utf-8',errors='replace')
    def reader():
        for line in proc.stdout:
            lines.append(line)
            if ready in line: seen.set()
        seen.set()
    thread=threading.Thread(target=reader,daemon=True);thread.start()
    try:
        if not seen.wait(30) or not any(ready in line for line in lines): raise RuntimeError('Startup failed: '+''.join(lines[-12:]))
        yield
    except Exception:
        print(''.join(lines[-22:]),file=sys.stderr);raise
    finally:
        try:
            if proc.poll() is None:
                if stop: run(stop,env)
                else: proc.terminate()
        finally:
            try: proc.wait(15)
            except sp.TimeoutExpired: proc.kill();proc.wait(10)
            thread.join(2);proc.stdout.close()


def accept(bindir):
    bindir=bindir.resolve(); suffix='.exe' if os.name=='nt' else ''
    bin=lambda n:bindir/(n+suffix)
    env={k:v for k,v in os.environ.items() if not k.startswith(('LEAVE_','SSO_','PG'))}
    env.update(PYTHONUTF8='1',PYTHONIOENCODING='utf-8',LC_MESSAGES='C')
    with socket.socket() as s: s.bind(('127.0.0.1',5055))
    with socket.socket() as s: s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
    with tempfile.TemporaryDirectory(prefix='absence-pg-') as tmp:
        root=Path(tmp); cluster=root/'pg'; pw=secrets.token_urlsafe(32)+'K7a'; pwd=root/'init.pw';pwd.write_text(pw,encoding='ascii');pwd.chmod(0o600)
        run([bin('initdb'),'-D',cluster,'-A','scram-sha-256','--username=fixture','--encoding=UTF8','--locale=C','--pwfile',pwd],env);pwd.unlink()
        cli=[sys.executable,HERE/'pg_pilot.py']; pilot=[sys.executable,HERE/'pilot.py']; source=root/'source'
        run(pilot+['init','--password-stdin'],dict(env,LEAVE_STATE_DIR=str(source)),pw+'\n')
        with closing(sqlite3.connect(source/'pilot.db')) as d:
            hh=d.execute('SELECT password_hash FROM users').fetchone()[0]
            for role in ('advisor','faculty','student','student2'):
                d.execute('INSERT INTO users(username,password_hash,name,role,department,advisor_id) VALUES (?,?,?,?,?,?)',('fixture-'+role,hh,'Fixture '+role,'student' if role=='student2' else role,'Fixture',2 if role.startswith('student') else None))
            d.commit()
        (source/'uploads'/'fixture-note.txt').write_bytes(b'Synthetic attachment inventory only.')
        bundle=Path(create_backup(source/'pilot.db',source/'uploads')['bundle_path']); src_digest=(bundle/'manifest.json').read_bytes()
        dsn=f'postgresql://fixture:{quote(pw)}@127.0.0.1:{port}/'; live=dict(env,LEAVE_STATE_DIR=str(root/'site'),LEAVE_PG_DSN=dsn+'evaluation')
        with running([bin('postgres'),'-D',cluster,'-h','127.0.0.1','-p',str(port),'-c','lc_messages=C'],env,'ready to accept connections',[bin('pg_ctl'),'-D',cluster,'-m','fast','stop']):
            with psycopg.connect(dsn+'postgres',autocommit=True) as d:
                d.execute('CREATE DATABASE evaluation'); d.execute('CREATE DATABASE recovery')
                print('Database:',d.execute('SHOW server_version').fetchone()[0])
            run(cli+['import-backup',bundle],live);run(cli+['check'],live)
            run(cli+['import-backup',bundle],dict(live,LEAVE_STATE_DIR=str(root/'refused')),good=False)
            assert not (root/'refused').exists()
            with running(cli+['serve'],live,'Listening on'):
                admin=Browser();admin.login('pilot-admin',pw)
                clients={r:Browser() for r in ('student','advisor','faculty','student2')}
                for role,c in clients.items(): c.login('fixture-'+role,pw)
                accounts=[Browser() for _ in range(7)]
                for c in accounts:c.login('fixture-student',pw)
                start=date.today()+timedelta(days=10)
                forms=[dict(leave_type_id=1,start_date=start.isoformat(),end_date=(start+timedelta(days=7)).isoformat(),reason='Fixture leave',csrf_token=c.token('/new')) for c in accounts+[clients['student']]]
                with ThreadPoolExecutor(max_workers=8) as pool:
                    paths=list(pool.map(lambda x:x[0].request('/new',x[1])[0],zip(accounts+[clients['student']],forms)))
                successes=[s for s in paths if re.fullmatch(r'/request/\d+',s)]
                assert len(successes)==1,paths; detail=successes[0]; rid=int(detail.rsplit('/',1)[1])
                assert clients['student2'].request(detail)[0]!=detail
                for role,expected in [('advisor','pending'),('faculty','approved')]:
                    c=clients[role]; c.request(detail+'/decide',dict(action='approve',comment='Fixture',csrf_token=c.token(detail)))
                    with psycopg.connect(live['LEAVE_PG_DSN']) as d:
                        assert d.execute('SELECT status FROM leave_requests WHERE id=%s',(rid,)).fetchone()==(expected,)
                assert '已核准' in clients['student'].request(detail)[1]
                assert 'Fixture' in admin.request('/stats?q=fixture')[1]
                assert 'Fixture leave' in admin.request('/export?q=fixture')[1]
                for page in ('/admin/terms','/admin/timetable','/admin/users','/admin/delegations','/admin/logs','/notifications'):
                    assert admin.request(page)[0]==page,page
                print('HTTP: 8 competing submissions -> 1 case; two-stage decisions, student isolation, statistics and export passed.')
                def workload(client):
                    timings=[]
                    for _ in range(10):
                        started=time.perf_counter(); path,html=client.request('/my')
                        assert path=='/my' and f'href="{detail}"' in html
                        timings.append(1000*(time.perf_counter()-started))
                    return timings
                started=time.perf_counter()
                with ThreadPoolExecutor(max_workers=8) as pool:
                    lat=sorted(ms for series in pool.map(workload,accounts+[clients['student']]) for ms in series)
                print(f'Local sample: {len(lat)} authenticated list reads, 8 clients, 1 case; p95={lat[75]:.0f} ms, {len(lat)/(time.perf_counter()-started):.1f} requests/s. Not a capacity rating.')
            run(cli+['backup'],live)
            archived,=list((root/'site'/'backups').glob('leave-backup-*')); verify_backup(archived)
            recovered=dict(live,LEAVE_STATE_DIR=str(root/'restored'),LEAVE_PG_DSN=dsn+'recovery')
            run(cli+['import-backup',archived],recovered);run(cli+['check'],recovered)
            run(cli+['check'],dict(live,LEAVE_PG_DSN=dsn+'recovery'),good=False)
            assert (Path(recovered['LEAVE_STATE_DIR'])/'uploads'/'fixture-note.txt').read_bytes()==b'Synthetic attachment inventory only.'
            with psycopg.connect(recovered['LEAVE_PG_DSN']) as d:
                assert d.execute('SELECT id,status FROM leave_requests').fetchall()==[(rid,'approved')]
                assert d.execute('SELECT count(*) FROM approvals WHERE action=%s',('approve',)).fetchone()==(2,)
                assert d.execute('SELECT count(*) FROM users').fetchone()==(5,)
            with closing(sqlite3.connect(archived/DATABASE_NAME)) as d:
                assert d.execute('SELECT id,status FROM leave_requests').fetchall()==[(rid,'approved')]
            verify_backup(bundle);assert src_digest==(bundle/'manifest.json').read_bytes()
            print('Verified portable backup, independent PostgreSQL restore, SQLite read-back, site mismatch and overwrite refusal.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pg-bin',required=True,type=Path);accept(p.parse_args().pg_bin)
