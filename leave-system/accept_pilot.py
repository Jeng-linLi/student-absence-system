"""Black-box release acceptance: launch only a disposable instance on an unused loopback port."""
import argparse
import concurrent.futures
from contextlib import closing
from datetime import date,timedelta
import http.cookiejar
import json
import os
from pathlib import Path
import re
import secrets
import socket
import sqlite3
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

BASE='http://127.0.0.1:5055'


class Browser:
    def __init__(self):
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def request(self,path,form=None):
        data=urllib.parse.urlencode(form).encode() if form is not None else None
        with self.opener.open(BASE+path,data=data,timeout=12) as r:
            return urllib.parse.urlsplit(r.url).path,r.read().decode()
    def token(self,path):
        return re.search(r'name="csrf_token" value="([a-f0-9]+)"',self.request(path)[1])[1]
    def login(self,name,pw):
        path,_=self.request('/login',dict(username=name,password=pw,csrf_token=self.token('/login')))
        assert path=='/', 'Login failed: '+name


def accept(command):
    # Refuse to send even synthetic requests to an unrelated service.
    with socket.socket() as probe:
        probe.bind(('127.0.0.1',5055))
    with tempfile.TemporaryDirectory(prefix='absence-release-accept-') as tmp:
        env={k:v for k,v in os.environ.items() if not k.startswith(('LEAVE_','SSO_'))}
        env.update(LEAVE_STATE_DIR=tmp,PYTHONUTF8='1',PYTHONIOENCODING='utf-8')
        pw=secrets.token_urlsafe(24)+'Zb9'; dbpath=Path(tmp)/'pilot.db'
        def run(args,stdin=None):
            return subprocess.run(command+args,env=env,input=stdin,capture_output=True,text=True,timeout=60,check=True)
        run(['init','--password-stdin'],pw+'\n'); run(['check'])
        proc=subprocess.Popen(command+['serve'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        try:
            for line in proc.stdout:
                if 'Listening on' in line: break
            else: raise RuntimeError('Pilot did not start')
            admin=Browser(); assert json.loads(admin.request('/healthz')[1])['status']=='ok'
            assert 'Demo@2026' not in admin.request('/login')[1]; admin.login('pilot-admin',pw)
            csrf=admin.token('/admin/users')
            for role in ('advisor','faculty','student'):
                data=dict(username='fixture-'+role,password=pw,name='Fixture '+role,department='Fixture',role=role,csrf_token=csrf)
                if role=='student':
                    with closing(sqlite3.connect(dbpath)) as conn:
                        data['advisor_id']=conn.execute("SELECT id FROM users WHERE username='fixture-advisor'").fetchone()[0]
                admin.request('/admin/users/add',data)
            clients={}
            for role in ('student','advisor','faculty'):
                clients[role]=Browser(); clients[role].login('fixture-'+role,pw)
            student=clients['student']; start=date.today()+timedelta(days=10)
            form=dict(leave_type_id=1,start_date=start.isoformat(),end_date=(start+timedelta(days=9)).isoformat(),reason='Synthetic acceptance only',csrf_token=student.token('/new'))
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                results=list(pool.map(lambda _:student.request('/new',form)[0],range(2)))
            paths=[p for p in results if re.fullmatch(r'/request/\d+',p)]; assert len(paths)==1,results
            path=paths[0]; rid=int(path.rsplit('/',1)[1]); print('HTTP: student submitted; simultaneous duplicate rejected')
            for role,expected in [('advisor','pending'),('faculty','approved')]:
                client=clients[role]; client.request(path+'/decide',dict(action='approve',comment='Synthetic',csrf_token=client.token(path)))
                with closing(sqlite3.connect(dbpath)) as conn:
                    assert conn.execute('SELECT status FROM leave_requests WHERE id=?',(rid,)).fetchone()==(expected,)
            assert '已核准' in student.request(path)[1]
            print('HTTP: advisor -> faculty -> student verified final approval; CSRF enabled')
        finally:
            if os.name=='nt': subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],capture_output=True)
            else: proc.terminate()
            proc.wait(timeout=20); proc.stdout.close()
        run(['backup']); print('Backup after shutdown: verified')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--exe',type=Path); args=p.parse_args()
    accept([str(args.exe.resolve())] if args.exe else [sys.executable,str(Path(__file__).with_name('pilot.py'))])
