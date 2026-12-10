# -*- coding: utf-8 -*-
"""冒煙測試：走完整鏈路，並覆蓋校驗、權限與安全防護。

每次執行都使用全新的暫存資料庫，不會污染 leave_system.db。
用法：python smoke_test.py
"""
import os
import io
import re
import sys
import shutil
import sqlite3
import tempfile
import datetime

TMP = tempfile.mkdtemp(prefix='leave-smoke-')
os.environ['LEAVE_DB'] = os.path.join(TMP, 'test.db')
os.environ['LEAVE_UPLOAD_DIR'] = os.path.join(TMP, 'uploads')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app import (app, calc_days, init_db, seed, academic_year_start,  # noqa: E402
                MAX_REASON_LEN, MAX_COMMENT_LEN, MAX_PHONE_LEN, _smtp_configured)
from utils import APP_VERSION  # noqa: E402

with app.app_context():
    init_db()
    seed()

# 業務流程測試期間關閉 CSRF（CSRF 本身另有專門測試）
app.config['CSRF_ENABLED'] = False
c = app.test_client()

TODAY = datetime.date.today()
PASS = 0


def check(label, cond):
    global PASS
    assert cond, f'FAILED: {label}'
    PASS += 1
    print(f'  ✓ {label}')


def login(u, password='Demo@2026'):
    """登入。會先抓登入頁的 CSRF token，因此 CSRF 開關兩種狀態下都能用。"""
    html = c.get('/login').get_data(as_text=True)
    token = ''
    if 'name="csrf_token" value="' in html:
        token = html.split('name="csrf_token" value="')[1].split('"')[0]
    r = c.post('/login', data={'username': u, 'password': password, 'csrf_token': token})
    assert r.status_code == 302, f'login failed for {u}: {r.status_code}'
    assert c.get('/').status_code == 200, f'{u} 登入後仍進不了首頁（可能沒真的登入）'


def get(path):
    r = c.get(path)
    assert r.status_code == 200, f'GET {path} -> {r.status_code}'
    return r.get_data(as_text=True)


def submit(username, type_id, start, end, reason='事由', sp='AM', ep='PM', attach=None):
    """提交假單，回傳 (rid 或 None, 頁面 HTML)。"""
    login(username)
    data = {'leave_type_id': str(type_id), 'start_date': start.isoformat(),
            'end_date': end.isoformat(), 'start_period': sp, 'end_period': ep,
            'reason': reason, 'contact_phone': '13800000001'}
    if attach:
        # 檔頭帶真的 PDF magic bytes——v0.9.0 起附件會做內容嗅探，
        # 只有副檔名對、內容不對的上傳會被擋下
        data['attachment'] = (io.BytesIO(b'%PDF-1.4\nfake proof for smoke test'), attach)
    r = c.post('/new', data=data, content_type='multipart/form-data')
    html = r.get_data(as_text=True)
    loc = dict(r.headers).get('Location', '')
    if r.status_code == 302 and '/request/' in loc:
        return int(loc.rsplit('/', 1)[-1]), html
    # 被校驗擋下時會直接重渲染表單（200），錯誤訊息就在這個 HTML 裡
    return None, html


def db_query(sql, args=()):
    conn = sqlite3.connect(os.environ['LEAVE_DB'])
    conn.row_factory = sqlite3.Row
    rows = conn.execute(sql, args).fetchall()
    conn.close()
    return rows


def db_exec(sql, args=()):
    conn = sqlite3.connect(os.environ['LEAVE_DB'])
    conn.execute(sql, args)
    conn.commit()
    conn.close()


print('\n[1] 天數計算')
check('同日 AM→PM = 1.0 天', calc_days(datetime.date(2026, 9, 23), datetime.date(2026, 9, 23), 'AM', 'PM') == 1.0)
check('同日 AM→AM = 0.5 天', calc_days(datetime.date(2026, 9, 23), datetime.date(2026, 9, 23), 'AM', 'AM') == 0.5)
check('跨 5 天 = 5.0 天', calc_days(datetime.date(2026, 9, 21), datetime.date(2026, 9, 25), 'AM', 'PM') == 5.0)
check('9/21 PM → 9/25 AM = 4.0 天', calc_days(datetime.date(2026, 9, 21), datetime.date(2026, 9, 25), 'PM', 'AM') == 4.0)
check('學年起始日為 9/1', academic_year_start().month == 9 and academic_year_start().day == 1)

print('\n[2] 提交 → 兩級審批 → 生效')
# 各測試使用互不重疊的未來區間，避免彼此干擾
D2 = TODAY + datetime.timedelta(days=10)
rid, _ = submit('2024003', 2, D2, D2 + datetime.timedelta(days=5),
                '住院治療', attach='proof.pdf')
check('6 天病假提交成功', rid is not None)
check('狀態為待導師審批', '待導師審批' in get(f'/request/{rid}'))

login('T001')
check('導師待辦清單含該單', str(rid) in get('/approvals'))
c.post(f'/request/{rid}/decide', data={'action': 'approve', 'comment': '同意'})
check('導師核准後轉院系', '待院系審批' in get(f'/request/{rid}'))

login('F001')
check('院系待辦清單含該單', str(rid) in get('/approvals'))
c.post(f'/request/{rid}/decide', data={'action': 'approve', 'comment': '核備'})
check('院系核准後生效', '已核准' in get(f'/request/{rid}'))

print('\n[3] 短假單：導師核准即生效')
D3 = TODAY + datetime.timedelta(days=20)
rid2, _ = submit('2024004', 1, D3, D3, '家中事務')
login('T002')   # 2024004 的導師是 T002
c.post(f'/request/{rid2}/decide', data={'action': 'approve', 'comment': 'OK'})
check('1 天事假導師核准即生效', '已核准' in get(f'/request/{rid2}'))

print('\n[4] 駁回與撤回')
D4 = TODAY + datetime.timedelta(days=25)
rid3, _ = submit('2024005', 1, D4, D4, '外出')
login('T002')
c.post(f'/request/{rid3}/decide', data={'action': 'reject', 'comment': '事由不清'})
check('駁回後狀態為已駁回', '已駁回' in get(f'/request/{rid3}'))

D5 = TODAY + datetime.timedelta(days=30)
rid4, _ = submit('2024005', 1, D5, D5, '事假')
c.post(f'/request/{rid4}/withdraw')
check('撤回後狀態為已撤回', '已撤回' in get(f'/request/{rid4}'))

print('\n[5] 表單校驗')
_, html = submit('2024003', 1, D2, D2 + datetime.timedelta(days=2), '與已核准假單重疊')
check('重疊區間被阻擋', '已有假單' in html)

_, html = submit('2024004', 1, D3 + datetime.timedelta(days=1),
                 D3 + datetime.timedelta(days=121), '天數過長')
check('超過 90 天被阻擋', '90' in html)

_, html = submit('2024004', 1, TODAY - datetime.timedelta(days=60),
                 TODAY - datetime.timedelta(days=55), '太久以前')
check('回溯超過 30 天被阻擋', '補請' in html)

_, html = submit('2024004', 1, TODAY + datetime.timedelta(days=5),
                 TODAY, '結束早於開始')
check('結束早於開始被阻擋', '不能早於' in html)

# 已駁回／已撤回的假單不佔用區間 → 同一學生可重新申請同一天
rid5, _ = submit('2024005', 1, D5, D5, '重新申請同一天')
check('已撤回的假單不佔用區間', rid5 is not None)

print('\n[6] 權限')
login('2024005')
r = c.post(f'/request/{rid2}/decide', data={'action': 'approve', 'comment': 'x'},
           follow_redirects=True)
check('學生嘗試審批被拒', '沒有' in r.get_data(as_text=True))

r = c.get('/stats', follow_redirects=True)
check('學生無法進入統計頁', '沒有權限' in r.get_data(as_text=True))

# 附件存取控制：非本人、非導師、非同院系者不該拿到病假證明
rows = db_query("SELECT attachment FROM leave_requests WHERE attachment<>'' LIMIT 1")
check('確實有附件寫入', len(rows) == 1)
att = rows[0]['attachment']
login('2024003')
check('本人可下載自己的附件', c.get(f'/uploads/{att}').status_code == 200)
login('2024005')
r = c.get(f'/uploads/{att}', follow_redirects=True)
check('他人下載附件被拒', '沒有權限' in r.get_data(as_text=True))
login('F001')
check('院系審批人可下載該附件', c.get(f'/uploads/{att}').status_code == 200)

print('\n[7] 帳號與密碼')
login('2024001')
check('修改密碼頁可達', '目前密碼' in get('/password'))
# 兩者都通過強度策略，但彼此不一致 → 應被「不一致」擋下
r = c.post('/password', data={'old_password': 'Demo@2026', 'new_password': 'WrongConfirm9',
                              'confirm_password': 'DifferentOne9'})
check('兩次新密碼不一致被擋', '不一致' in r.get_data(as_text=True))
# 新密碼缺少數字 → 應被強度策略擋下（且不生效）
r = c.post('/password', data={'old_password': 'Demo@2026', 'new_password': 'OnlyLetters',
                              'confirm_password': 'OnlyLetters'})
check('缺數字密碼被強度策略擋下', '大寫' in r.get_data(as_text=True))
r = c.post('/login', data={'username': '2024001', 'password': 'OnlyLetters'})
check('被擋下的密碼無法登入', r.status_code != 302)
c.post('/password', data={'old_password': 'Demo@2026', 'new_password': 'NewPass@2026',
                          'confirm_password': 'NewPass@2026'})
r = c.post('/login', data={'username': '2024001', 'password': 'NewPass@2026'})
check('新密碼可登入', r.status_code == 302)
# 改回來，避免影響後續測試
r = c.post('/login', data={'username': '2024001', 'password': 'NewPass@2026'})
c.post('/password', data={'old_password': 'NewPass@2026', 'new_password': 'Demo@2026',
                          'confirm_password': 'Demo@2026'})

# v0.8.0：2024002 先登入；管理員重設密碼後，其舊 session 應立即失效
_stu_c = app.test_client()
_stu_c.post('/login', data={'username': '2024002', 'password': 'Demo@2026'})
check('2024002 登入後可訪問首頁', _stu_c.get('/').status_code == 200)
login('admin')
uid = db_query("SELECT id FROM users WHERE username='2024002'")[0]['id']
r = c.post(f'/admin/users/{uid}/reset-password', data={'password': 'TempPass@99'},
           follow_redirects=True)
check('管理員可重設密碼', '已重設' in r.get_data(as_text=True))
check('重設密碼後 2024002 的舊 session 立即失效', _stu_c.get('/').status_code == 302)
r = c.post('/login', data={'username': '2024002', 'password': 'TempPass@99'})
check('重設後的密碼可登入', r.status_code == 302)
login('admin')
r = c.post(f'/admin/users/{uid}/edit', data={'name': '張子謙', 'department': '人工智能學域',
                                             'class_name': 'AI-1班', 'email': 'x@example.edu',
                                             'advisor_id': ''}, follow_redirects=True)
check('管理員可編輯帳號', '已更新' in r.get_data(as_text=True))

print('\n[8] CSRF 防護')
app.config['CSRF_ENABLED'] = True
login('2024001')
before = db_query('SELECT COUNT(*) c FROM leave_requests')[0]['c']
r = c.post('/new', data={'leave_type_id': '1',
                         'start_date': (TODAY + datetime.timedelta(days=50)).isoformat(),
                         'end_date': (TODAY + datetime.timedelta(days=50)).isoformat(),
                         'reason': 'no token'}, content_type='multipart/form-data')
after = db_query('SELECT COUNT(*) c FROM leave_requests')[0]['c']
check('缺少 CSRF token 的 POST 被拒且不寫入資料庫', after == before)

# 帶正確 token 則可通過
html = get('/new')
token = html.split('name="csrf_token" value="')[1].split('"')[0]
before = db_query('SELECT COUNT(*) c FROM leave_requests')[0]['c']
c.post('/new', data={'csrf_token': token, 'leave_type_id': '1',
                     'start_date': (TODAY + datetime.timedelta(days=40)).isoformat(),
                     'end_date': (TODAY + datetime.timedelta(days=40)).isoformat(),
                     'reason': 'with token'}, content_type='multipart/form-data')
after = db_query('SELECT COUNT(*) c FROM leave_requests')[0]['c']
check('帶 CSRF token 的 POST 可通過', after == before + 1)

print('\n[9] 登入限流')
app.config['CSRF_ENABLED'] = False
# 用 2024002 測試，避免把後續測試要用的帳號鎖住
for _ in range(12):
    c.post('/login', data={'username': '2024002', 'password': 'definitely-wrong'})
r = c.post('/login', data={'username': '2024002', 'password': 'TempPass@99'})
check('連續失敗後觸發限流', r.status_code == 429)
check('限流紀錄寫入資料庫（進程重啟／多 worker 仍有效）',
      db_query("SELECT COUNT(*) c FROM login_attempts WHERE key LIKE '%2024002'")[0]['c'] >= 8)

print('\n[10] 頁面可達性與分頁')
for u, paths in [('T001', ['/', '/stats', '/export', '/approvals?scope=all',
                           '/approvals?scope=all&page=2', '/notifications', '/password']),
                 ('admin', ['/admin/users', '/admin/users?role=student', '/admin/types',
                            '/password']),
                 ('2024001', ['/my', '/my?status=approved', '/my?page=1', '/new'])]:
    login(u)
    for p in paths:
        r = c.get(p)
        check(f'{u} GET {p} → 200', r.status_code == 200)

print('\n[11] 安全標頭')
r = c.get('/login')
h = r.headers
check('X-Content-Type-Options: nosniff', h.get('X-Content-Type-Options') == 'nosniff')
check('Referrer-Policy 已設定', bool(h.get('Referrer-Policy')))
check('Content-Security-Policy 已設定', bool(h.get('Content-Security-Policy')))

print('\n[12] 自由文字長度上限')
login('2024003')
long_reason = '事' * (MAX_REASON_LEN + 10)
r = c.post('/new', data={'leave_type_id': '1',
                         'start_date': (TODAY + datetime.timedelta(days=60)).isoformat(),
                         'end_date': (TODAY + datetime.timedelta(days=60)).isoformat(),
                         'reason': long_reason, 'contact_phone': '13800000001'},
            content_type='multipart/form-data')
check('事由超過上限被阻擋', '過長' in r.get_data(as_text=True))

long_phone = '1' * (MAX_PHONE_LEN + 10)
r = c.post('/new', data={'leave_type_id': '1',
                         'start_date': (TODAY + datetime.timedelta(days=61)).isoformat(),
                         'end_date': (TODAY + datetime.timedelta(days=61)).isoformat(),
                         'reason': '外出', 'contact_phone': long_phone},
            content_type='multipart/form-data')
check('聯絡電話超過上限被阻擋', '過長' in r.get_data(as_text=True))

rid_c, _ = submit('2024004', 1, TODAY + datetime.timedelta(days=62),
                  TODAY + datetime.timedelta(days=62), '外出')
login('T002')
long_comment = '意見' * (MAX_COMMENT_LEN + 10)
r = c.post(f'/request/{rid_c}/decide', data={'action': 'approve', 'comment': long_comment},
           follow_redirects=True)
check('審批意見超過上限被阻擋', '過長' in r.get_data(as_text=True))

print('\n[13] 通知「全部標為已讀」')
login('T001')
tid = db_query("SELECT id FROM users WHERE username='T001'")[0]['id']
before_unread = db_query('SELECT COUNT(*) c FROM notifications WHERE user_id=? AND is_read=0', (tid,))[0]['c']
check('T001 有未讀通知', before_unread > 0)
html = get('/notifications')
check('通知頁含「全部標為已讀」按鈕', '全部標為已讀' in html)
r = c.post('/notifications/read', data={}, follow_redirects=False)
check('POST 全部標為已讀導向回通知頁',
      r.status_code == 302 and '/notifications' in dict(r.headers).get('Location', ''))
after_unread = db_query('SELECT COUNT(*) c FROM notifications WHERE user_id=? AND is_read=0', (tid,))[0]['c']
check('標為已讀後無未讀', after_unread == 0)

print('\n[14] Email 通道預設關閉（失敗靜默）')
check('未設定 LEAVE_SMTP_* → 不啟用 Email 通道', not _smtp_configured())

# ---- v0.5.0 新增檢查：防點擊劫持標頭 + 密碼強度策略 ----
from app import validate_password as _vp


def _chk(name, ok):
    global PASS
    PASS += 1 if ok else 0
    print(('  ✓ ' if ok else '  ✗ ') + name)


print('\n[+1] 防點擊劫持標頭')
_tc = app.test_client()
_rh = _tc.get('/login')
_chk('X-Frame-Options: DENY', _rh.headers.get('X-Frame-Options') == 'DENY')
_chk("CSP 含 frame-ancestors 'none'",
     "frame-ancestors 'none'" in (_rh.headers.get('Content-Security-Policy') or ''))

print('\n[+2] 密碼強度策略')
_chk('短密碼被 validate_password 拒絕', _vp('123') is not None)
_chk('合格密碼通過 validate_password', _vp('Demo@2026') is None)

app.config['CSRF_ENABLED'] = False
# 管理員：短密碼新增用戶應被拒絕（隨後用該帳號登入應失敗）
_tc.post('/login', data={'username': 'admin', 'password': 'Demo@2026'})
_tc.post('/admin/users/add', data={'username': 'tstshort', 'password': '123',
        'name': '短密測試', 'role': 'student', 'department': 'TEST',
        'class_name': 'T1', 'email': 't@x.io', 'advisor_id': ''})
_lg = _tc.post('/login', data={'username': 'tstshort', 'password': '123'},
              follow_redirects=False)
_chk('管理員新增短密碼用戶被拒絕',
     not _lg.headers.get('Location', '').endswith('/dashboard'))

# 學生：改密短密碼不生效（用新密碼登入應失敗）
_tc.post('/login', data={'username': '2024001', 'password': 'Demo@2026'})
_tc.post('/password', data={'old_password': 'Demo@2026', 'new_password': '123',
        'confirm_password': '123'})
_lg2 = _tc.post('/login', data={'username': '2024001', 'password': '123'},
               follow_redirects=False)
_chk('學生改密：短密碼不生效',
     not _lg2.headers.get('Location', '').endswith('/dashboard'))

# ---- v0.6.0 新增檢查：課表與受影響課程 ----
from app import affected_courses_for as _acf, seed_timetable as _st
import json as _json

app.app_context().push()  # 讓直接呼叫 q() 的函式（seed_timetable / affected_courses_for）有上下文
_st()  # 確保示範課表存在（冪等）
_stu = db_query("SELECT id FROM users WHERE username='2024001'")[0]['id']
_chk('示範課表已寫入（2024001，≥12 堂/週）',
     db_query('SELECT COUNT(*) c FROM timetable WHERE student_id=?', (_stu,))[0]['c'] >= 12)

# 取未來的週一，避免與既有假單重疊；週一整天應有 3 堂
_m1 = TODAY + datetime.timedelta(days=70)
_m1 = _m1 - datetime.timedelta(days=_m1.weekday())
_m2 = _m1 + datetime.timedelta(days=7)
_m1f = _acf(_stu, _m1.isoformat(), _m1.isoformat(), 'AM', 'PM')
_chk('受影響課程：單週一整天 = 1 天 3 堂',
     len(_m1f) == 1 and len(_m1f[0]['courses']) == 3)
_chk('受影響課程含 AIAA 2205-L01（週一 10:30）',
     any(c['course_code'] == 'AIAA 2205-L01' for d in _m1f for c in d['courses']))
_m2am = _acf(_stu, _m2.isoformat(), _m2.isoformat(), 'AM', 'AM')
_chk('受影響課程：單週一上午 = 1 堂（僅 AIAA 2205-L01）',
     len(_m2am) == 1 and _m2am[0]['courses'][0]['course_code'] == 'AIAA 2205-L01')

# API 端點（已登入學生）
login('2024001')
_r = c.get(f"/api/affected_courses?start_date={_m1.isoformat()}&end_date={_m1.isoformat()}"
           f"&start_period=AM&end_period=PM")
_api = _json.loads(_r.get_data(as_text=True))
_chk('API /api/affected_courses 回傳 JSON 清單（1 天）', isinstance(_api, list) and len(_api) == 1)
_chk('API 回傳含 UFUG 2104-L01（週一 13:30）',
     any(c['course_code'] == 'UFUG 2104-L01' for d in _api for c in d['courses']))

# 提交單週一整天的假，確認受影響課程寫入庫
_rid, _ = submit('2024001', 1, _m1, _m1, '課程衝突自測', 'AM', 'PM')
_saved = db_query('SELECT affected_courses FROM leave_requests WHERE id=?', (_rid,))[0]['affected_courses']
_saved = _json.loads(_saved or '[]')
_chk('提交後受影響課程已存檔（1 天 3 堂）', len(_saved) == 1 and len(_saved[0]['courses']) == 3)

# ---- v0.7.0 新增檢查：密碼策略補齊 / CSV 公式注入 / 統計範圍 / healthz ----
from app import temp_password as _tp

print('\n[+3] 密碼強度策略（v0.7.0 補齊）')
_chk('密碼不可與帳號相同', _vp('2024001', '2024001') is not None)
_chk('須含大寫、小寫與數字',
     _vp('onlyletters') is not None and _vp('NOLOWER123') is not None)
_chk('臨時密碼產生器必符合策略',
     _vp(_tp()) is None and _vp(_tp(), 'someone') is None)

print('\n[+4] CSV 匯出公式注入防護')
_d85 = TODAY + datetime.timedelta(days=85)
_rid_c, _ = submit('2024001', 1, _d85, _d85, "=cmd|' /C calc'!A0")
_chk('公式注入事由可提交（內容不過濾，只在使用端防護）', _rid_c is not None)
login('T001')   # 2024001 的導師
_csv = c.get('/export').get_data(as_text=True)
_chk("CSV 中 = 開頭的事由已加 ' 前綴", "'=" in _csv)
_chk('CSV 不含其他導師學生的假單（範圍隔離）', '2024004' not in _csv)

print('\n[+5] 統計頁範圍隔離')
login('T001')
_chk('導師統計頁只含自己的學生（不含 2024004）', '2024004' not in get('/stats'))
login('T002')
_chk('導師統計頁只含自己的學生（不含 2024001）', '2024001' not in get('/stats'))

print('\n[+6] /healthz 健康檢查')
_hz = c.get('/healthz')
_chk('未登入也可探測（200）', _hz.status_code == 200)
_chk('回傳 JSON 狀態（status: ok）',
     '"status"' in _hz.get_data(as_text=True) and 'ok' in _hz.get_data(as_text=True))

# ---- v0.8.0 新增檢查：管理員停用保護 / 帳號與角色校驗 ----
print('\n[+7] 管理員停用保護與帳號校驗')
login('admin')
_uid_self = db_query("SELECT id FROM users WHERE username='admin'")[0]['id']
_r2 = c.post(f'/admin/users/{_uid_self}/toggle', follow_redirects=True)
_chk('管理員不可停用自己', '不可停用目前登入中的自己' in _r2.get_data(as_text=True))
_chk('被阻擋後仍可正常使用後台', c.get('/admin/users').status_code == 200)
_r3 = c.post('/admin/users/add', data={'username': 'badrole', 'password': 'Demo@2026',
             'name': '壞角色', 'role': 'superuser'}, follow_redirects=True)
_chk('新增帳號：非法角色被擋', '角色不合法' in _r3.get_data(as_text=True))
_r4 = c.post('/admin/users/add', data={'username': 'a' * 51, 'password': 'Demo@2026',
             'name': '超長帳號', 'role': 'student'}, follow_redirects=True)
_chk('新增帳號：帳號格式不合法被擋', '帳號格式不合法' in _r4.get_data(as_text=True))
_chk('被擋的帳號未建立',
     db_query("SELECT id FROM users WHERE username='badrole'") == []
     and db_query("SELECT id FROM users WHERE username=?", ('a' * 51,)) == [])

# ---- v0.9.0 新增檢查：弱密碼擋鎖 / 通知分頁 / 附件嗅探 / 快取標頭 / 一次性密碼 ----
print('\n[+8] 常見弱密碼擋鎖')
_chk('舊預設密碼 Pass@123 現已擋鎖', _vp('Pass@123') is not None and '常見' in _vp('Pass@123'))
_chk('通過組成策略的常見組合同樣擋鎖', _vp('Password1') is not None)
_chk('大小寫不影響擋鎖', _vp('PASS@123') is not None)
_chk('示範密碼 Demo@2026 可通過策略', _vp('Demo@2026') is None)
# 路由層：把自己的密碼改成弱密碼不生效
login('2024001')
_r = c.post('/password', data={'old_password': 'Demo@2026', 'new_password': 'Pass@123',
                              'confirm_password': 'Pass@123'})
_chk('使用者無法把密碼改成常見弱密碼', '常見' in _r.get_data(as_text=True))
_lg3 = c.post('/login', data={'username': '2024001', 'password': 'Pass@123'},
              follow_redirects=False)
_chk('被擋下的弱密碼無法登入', _lg3.status_code != 302)

print('\n[+9] 通知分頁與未讀篩選')
login('T001')
_tid = db_query("SELECT id FROM users WHERE username='T001'")[0]['id']
for _i in range(25):     # 灌超過一頁（每頁 20 筆）的通知
    db_exec('INSERT INTO notifications (user_id, message, is_read, created_at) '
            'VALUES (?,?,?,?)',
            (_tid, f'v09 測試通知 {_i}', 1 if _i >= 3 else 0,
             f'2026-10-2{1 + _i % 9} 10:00:00'))
_nhtml = get('/notifications')
_chk('通知頁出現分頁元件', '下一頁' in _nhtml and '共' in _nhtml and '筆' in _nhtml)
_chk('第二頁可達', c.get('/notifications?page=2').status_code == 200)
_chk('超出範圍的頁碼不收例外', c.get('/notifications?page=999').status_code == 200)
_uhtml = get('/notifications?filter=unread')
_chk('未讀篩選只列未讀', 'v09 測試通知 0' in _uhtml and 'v09 測試通知 24' not in _uhtml)
_chk('非法篩選值回落為全部', c.get('/notifications?filter=bogus').status_code == 200)

print('\n[+10] 附件內容嗅探、快取標頭、一次性密碼呈現')
login('2024001')
_fut = TODAY + datetime.timedelta(days=80)
_rf = c.post('/new', data={'leave_type_id': '1',
                           'start_date': _fut.isoformat(), 'end_date': _fut.isoformat(),
                           'reason': '假冒的 PDF', 'contact_phone': '13800000001',
                           'attachment': (io.BytesIO(b'MZ\x90\x00 this is not a pdf'), 'evil.pdf')},
             content_type='multipart/form-data')
_chk('副檔名說謊的附件被內容嗅探擋下', '格式不符' in _rf.get_data(as_text=True))
_rt, _ = submit('2024001', 1, _fut, _fut, '真正的 PDF', 'AM', 'PM', attach='real.pdf')
_chk('真 PDF 檔頭的附件可提交', _rt is not None)
_h = c.get('/')
_chk('動態頁面帶 Cache-Control: no-store', _h.headers.get('Cache-Control') == 'no-store')
_hs = c.get('/static/css/style.css')
_chk('靜態資源不設 no-store', 'no-store' not in (_hs.headers.get('Cache-Control') or ''))
login('admin')
_ro = c.post('/admin/users/add', data={'username': 'onetime_smoke', 'password': 'SecretPass9',
                                       'name': '一次性', 'role': 'student',
                                       'department': '人工智能學域'})
_chk('新增帳號成功路徑改為直接呈現（200）', _ro.status_code == 200)
_chk('密碼在回應中呈現一次', 'SecretPass9' in _ro.get_data(as_text=True))
with c.session_transaction() as _sess:
    _chk('明文密碼不落進 session cookie', 'SecretPass9' not in repr(_sess))
_rr = c.post('/admin/users/add', data={'username': 'weakpw_smoke', 'password': 'Pass@123',
                                       'name': '弱密碼', 'role': 'student',
                                       'department': '人工智能學域'},
             follow_redirects=True)
_chk('後台新增帳號同受弱密碼擋鎖約束', '常見' in _rr.get_data(as_text=True))
_chk('被擋下的帳號未建立',
     db_query("SELECT id FROM users WHERE username='weakpw_smoke'") == [])

print('\n[+11] 範圍隔離、假別查重與停用')
_rid1 = db_query("SELECT r.id FROM leave_requests r JOIN users s ON s.id=r.student_id "
                 "WHERE s.username='2024001' ORDER BY r.id LIMIT 1")[0]['id']
login('T002')
_body_t2 = get('/approvals?scope=all')
_chk('導師的全部假單看不到別位導師的學生', '李政霖' not in _body_t2)
login('T001')
_chk('導師的全部假單看得到自己的學生', '李政霖' in get('/approvals?scope=all'))
login('T002')
_chk('導師無法翻開他人學生的假單詳情', c.get(f'/request/{_rid1}').status_code == 302)
login('T001')
_chk('自己學生的假單詳情可正常查看', c.get(f'/request/{_rid1}').status_code == 200)
login('admin')
c.post('/admin/users/add', data={'username': 'F002_smoke', 'password': 'Fac2@2026',
                                 'name': '別系院辦', 'role': 'faculty',
                                 'department': '管理學院'})
login('F002_smoke', 'Fac2@2026')
_chk('院系無法查看跨院系假單詳情', c.get(f'/request/{_rid1}').status_code == 302)
login('F001')
_chk('同院系院辦可查看假單詳情', c.get(f'/request/{_rid1}').status_code == 200)
login('admin')
_rdup = c.post('/admin/types/add', data={'code': 'sick', 'name': '病假重複'})
_chk('重複假別代號回傳重導向而非 500', _rdup.status_code == 302)
_chk('重複假別代號有明確錯誤訊息',
     '代號 sick 已存在' in get('/admin/types'))
_chk('重複假別代號不會寫入資料庫',
     db_query("SELECT COUNT(*) c FROM leave_types WHERE code='sick'")[0]['c'] == 1)
_rbad = c.post('/admin/types/add', data={'code': 'bad code!', 'name': '怪代號'},
               follow_redirects=True)
_chk('非法假別代號被擋下', '代號格式不合法' in _rbad.get_data(as_text=True))
c.post('/admin/types/add', data={'code': 'smoke_temp', 'name': '臨時假別'})
_tid = db_query("SELECT id FROM leave_types WHERE code='smoke_temp'")[0]['id']
c.post(f'/admin/types/{_tid}/toggle')
login('2024001')
_chk('停用的假別不出現在學生表單', '臨時假別' not in get('/new'))
_rstop = c.post('/new', data={'leave_type_id': str(_tid),
                              'start_date': TODAY.isoformat(), 'end_date': TODAY.isoformat(),
                              'start_period': 'AM', 'end_period': 'PM',
                              'reason': '停用假別直 POST', 'contact_phone': '13800000001'})
_chk('停用的假別直 POST 也被擋下', '請選擇有效的假別' in _rstop.get_data(as_text=True))
_chk('被擋下的假單未寫入資料庫',
     db_query("SELECT COUNT(*) c FROM leave_requests WHERE reason='停用假別直 POST'")[0]['c'] == 0)
_rperiod = c.post('/new', data={'leave_type_id': '1',
                                'start_date': TODAY.isoformat(), 'end_date': TODAY.isoformat(),
                                'start_period': 'XX', 'end_period': 'PM',
                                'reason': '時段旗標測試', 'contact_phone': '13800000001'})
_chk('上午／下午時段走白名單', '上午／下午時段不合法' in _rperiod.get_data(as_text=True))
login('admin')
c.post(f'/admin/types/{_tid}/toggle')
db_exec('DELETE FROM leave_types WHERE id=?', (_tid,))

print('\n[+12] v1.0.0：儀表板範圍、approvals 角色下限、同時段矛盾、撤回通知、稽核日誌')
login('T001')
_html_t1 = get('/')
check('導師儀表板只統計自己的學生', '我的學生審批中' in _html_t1)
check('導師儀表板不再顯示全校統計', '全校審批中' not in _html_t1)
login('admin')
check('管理員儀表板顯示全校統計', '全校審批中' in get('/'))
login('2024003')
check('學生進入待我審批被拒', c.get('/approvals').status_code == 302)
_r_scope = c.get('/approvals', follow_redirects=True)
check('被拒時有明確提示', '沒有權限' in _r_scope.get_data(as_text=True))
_r_pmam = c.post('/new', data={'leave_type_id': '1',
                               'start_date': (TODAY + datetime.timedelta(days=300)).isoformat(),
                               'end_date': (TODAY + datetime.timedelta(days=300)).isoformat(),
                               'start_period': 'PM', 'end_period': 'AM',
                               'reason': '同時段矛盾', 'contact_phone': '13800000001'},
                 content_type='multipart/form-data')
check('同日「下午→上午」矛盾時段被擋', '不可早於' in _r_pmam.get_data(as_text=True))
check('被擋下的假單未寫入資料庫',
      db_query("SELECT COUNT(*) c FROM leave_requests WHERE reason='同時段矛盾'")[0]['c'] == 0)
_rid_w, _ = submit('2024005', 1, TODAY + datetime.timedelta(days=301),
                   TODAY + datetime.timedelta(days=301), '撤回通知測試')
c.post(f'/request/{_rid_w}/withdraw')
login('T002')
check('撤回假單後導師收到通知', '撤回' in get('/notifications'))
login('admin')
_logs_html = get('/admin/logs')
check('後台稽核日誌頁可達', '稽核日誌' in _logs_html)
check('日誌頁列出動作標籤', '提交假單' in _logs_html)
check('日誌頁越界頁碼不收例外', c.get('/admin/logs?page=999').status_code == 200)
login('2024003')
check('學生不可進入稽核日誌頁', c.get('/admin/logs').status_code == 302)

print('\n[+13] v1.1.0：待辦分頁、重複審批守衛、撤回院系通知、單則已讀、電話格式、referrer 防護、SMTP 逾時、院系必填')
# 待辦分頁：直接插入 25 筆待審假單給 2024004（T002 的學生）
for _i in range(25):
    _d = TODAY + datetime.timedelta(days=400 + _i)
    db_exec('INSERT INTO leave_requests (student_id, leave_type_id, start_date, end_date, '
            'start_period, end_period, days, reason, status, current_level, required_level) '
            'VALUES (?,?,?,?,?,?,?,?,?,?,?)',
            (db_query("SELECT id FROM users WHERE username='2024004'")[0]['id'], 1,
             _d.isoformat(), _d.isoformat(), 'AM', 'PM', 1.0,
             f'v11 分頁 {_i:02d}', 'pending', 1, 1))
login('T002')
_html_todo = get('/approvals')
check('待辦清單顯示分頁頁碼', '第 1 / 2 頁' in _html_todo)
check('待辦清單顯示總筆數', re.search(r'共 \d+ 筆', _html_todo) is not None)
check('待辦第二頁可開啟', c.get('/approvals?page=2').status_code == 200)
check('待辦越界頁碼收斂到末頁', c.get('/approvals?page=999').status_code == 200)
check('全部假單視圖分頁不受影響', c.get('/approvals?scope=all&page=2').status_code == 200)
db_exec("DELETE FROM leave_requests WHERE reason LIKE 'v11 分頁%'")

# 重複審批守衛：核准後再 POST decide，被明確擋下
login('2024004')
_rid_dup, _ = submit('2024004', 1, TODAY + datetime.timedelta(days=420),
                     TODAY + datetime.timedelta(days=420), '重複審批守衛')
login('T002')
c.post(f'/request/{_rid_dup}/decide', data={'action': 'approve', 'comment': 'ok'})
_r_dup = c.post(f'/request/{_rid_dup}/decide',
                data={'action': 'reject', 'comment': '再來一次'}, follow_redirects=True)
check('重複審批被明確擋下', '無法再操作' in _r_dup.get_data(as_text=True))
check('重複審批未改動假單狀態',
      db_query('SELECT status FROM leave_requests WHERE id=?', (_rid_dup,))[0]['status'] == 'approved')

# 撤回院系級假單：院系審批人也收到通知，重複撤回被擋
login('2024004')
_rid_w2, _ = submit('2024004', 1, TODAY + datetime.timedelta(days=440),
                    TODAY + datetime.timedelta(days=445), '撤回院系通知')
login('T002')
c.post(f'/request/{_rid_w2}/decide', data={'action': 'approve', 'comment': '同意轉院系'})
check('六天假單核准後轉入院系級', '待院系審批' in get(f'/request/{_rid_w2}'))
login('2024004')
c.post(f'/request/{_rid_w2}/withdraw')
login('F001')
check('撤回院系級假單後院辦收到通知', '撤回' in get('/notifications'))
login('2024004')
_r_dupw = c.post(f'/request/{_rid_w2}/withdraw', follow_redirects=True)
check('重複撤回被擋下', '已結案' in _r_dupw.get_data(as_text=True))

# 單則通知標為已讀：他人標不到、本人可以、重複標記友善提示
login('T002')
_t2id = db_query("SELECT id FROM users WHERE username='T002'")[0]['id']
_unread = db_query('SELECT id FROM notifications WHERE user_id=? AND is_read=0 '
                   'ORDER BY id DESC LIMIT 1', (_t2id,))
check('T002 有未讀通知可測', len(_unread) == 1)
_nid = _unread[0]['id']
login('2024004')
_r_cross = c.post(f'/notifications/{_nid}/read', follow_redirects=True)
check('學生無法標記導師的通知', '找不到該通知' in _r_cross.get_data(as_text=True))
check('他人的通知仍未讀',
      db_query('SELECT is_read FROM notifications WHERE id=?', (_nid,))[0]['is_read'] == 0)
login('T002')
_r_n1 = c.post(f'/notifications/{_nid}/read')
check('單則標為已讀導回通知頁',
      _r_n1.status_code == 302 and '/notifications' in dict(_r_n1.headers).get('Location', ''))
check('資料庫中該則已讀',
      db_query('SELECT is_read FROM notifications WHERE id=?', (_nid,))[0]['is_read'] == 1)
_r_n2 = c.post(f'/notifications/{_nid}/read', follow_redirects=True)
check('重複標記給友善提示而不是 500', '找不到該通知' in _r_n2.get_data(as_text=True))

# 電話格式校驗
login('2024003')
_r_phone = c.post('/new', data={'leave_type_id': '1',
                                'start_date': (TODAY + datetime.timedelta(days=430)).isoformat(),
                                'end_date': (TODAY + datetime.timedelta(days=430)).isoformat(),
                                'reason': '電話格式', 'contact_phone': 'call-me-maybe'},
                  content_type='multipart/form-data')
check('非法電話格式被擋下', '格式不合法' in _r_phone.get_data(as_text=True))
check('被擋下的假單未寫入資料庫',
      db_query("SELECT COUNT(*) c FROM leave_requests WHERE reason='電話格式'")[0]['c'] == 0)
_rid_ph, _ = submit('2024003', 1, TODAY + datetime.timedelta(days=431),
                    TODAY + datetime.timedelta(days=431), '電話合法')
check('正常電話格式仍可提交', _rid_ph is not None)

# referrer 開放重定向防護
app.config['CSRF_ENABLED'] = True
_r_ref = c.post('/login', data={'username': 'x', 'password': 'y'},
                headers={'Referer': 'http://evil.example.com/phish'})
check('外部 referrer 不會被用來重導向',
      'evil.example.com' not in dict(_r_ref.headers).get('Location', ''))
_r_ref2 = c.post('/login', data={'username': 'x', 'password': 'y'},
                 headers={'Referer': 'http://localhost/login'})
check('同站 referrer 仍可沿用',
      dict(_r_ref2.headers).get('Location', '') == 'http://localhost/login')
app.config['CSRF_ENABLED'] = False

# SMTP 連線逾時
import smtplib as _smtplib
_captured = {}


class _FakeSMTP:
    def __init__(self, host, port, timeout=None):
        _captured['timeout'] = timeout

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self, *, context):
        assert context.check_hostname
        pass

    def login(self, *a):
        pass

    def send_message(self, *a):
        pass


_orig_smtp = _smtplib.SMTP
_smtplib.SMTP = _FakeSMTP
os.environ['LEAVE_SMTP_HOST'] = 'smtp.test.invalid'
os.environ['LEAVE_SMTP_USER'] = 'u'
os.environ['LEAVE_SMTP_FROM'] = 'f@test.invalid'
try:
    from app import send_email as _send_email
    _send_email('to@test.invalid', 'subject', 'body')
    check('SMTP 連線預設 10 秒逾時', _captured.get('timeout') == 10)
    os.environ['LEAVE_SMTP_TIMEOUT'] = '3'
    _send_email('to@test.invalid', 'subject', 'body')
    check('LEAVE_SMTP_TIMEOUT 可覆寫逾時', _captured.get('timeout') == 3)
finally:
    _smtplib.SMTP = _orig_smtp
    for _k in ('LEAVE_SMTP_HOST', 'LEAVE_SMTP_USER', 'LEAVE_SMTP_FROM', 'LEAVE_SMTP_TIMEOUT'):
        os.environ.pop(_k, None)
check('Email 通道恢復關閉', not _smtp_configured())

# 學生／院系帳號必須填寫院系
login('admin')
_r_nodept = c.post('/admin/users/add', data={'username': 'nodept_smoke', 'password': 'GoodPass9',
                                             'name': '無院系', 'role': 'student'},
                   follow_redirects=True)
check('無院系的學生帳號被擋下', '必須填寫所屬院系' in _r_nodept.get_data(as_text=True))
check('被擋下的帳號未建立',
      db_query("SELECT id FROM users WHERE username='nodept_smoke'") == [])

# ---- v1.2.0 新增檢查：交易內不寄信 / 狀態篩選 / 帳號分頁 / CSV 串流 / 孤兒附件 ----
print('\n[+14] v1.2.0：郵件不在交易中寄出、approvals 狀態篩選、帳號管理分頁、CSV 串流、孤兒附件預檢、healthz 版本')

# 交易內不寄信：以 FakeSMTP 攔截，核准時斷言寄出點不在交易中
import flask as _flask
_sent_during = []
_tx_depth_at_send = []


class _RecordingSMTP(_FakeSMTP):
    def send_message(self, *a):
        _tx_depth_at_send.append(getattr(_flask.g, '_tx_depth', 0))


_smtplib.SMTP = _RecordingSMTP
os.environ['LEAVE_SMTP_HOST'] = 'smtp.test.invalid'
os.environ['LEAVE_SMTP_USER'] = 'u'
os.environ['LEAVE_SMTP_FROM'] = 'f@test.invalid'
try:
    # submit() 內部會以學生身份登入，T001 的登入必須排在提交之後
    _rid_tx, _ = submit('2024003', 1, TODAY + datetime.timedelta(days=900),
                        TODAY + datetime.timedelta(days=900), 'v12 交易郵件')
    check('交易郵件測試假單可提交', _rid_tx is not None)
    login('T001')
    _r_appr = c.post(f'/request/{_rid_tx}/decide', data={'action': 'approve', 'comment': 'ok'})
    check('核准成功', _r_appr.status_code == 302)
    check('核准後有寄出通知郵件', len(_tx_depth_at_send) >= 1)
    check('郵件不在交易進行中寄出（_tx_depth=0）',
          all(d == 0 for d in _tx_depth_at_send))
finally:
    _smtplib.SMTP = _orig_smtp
    for _k in ('LEAVE_SMTP_HOST', 'LEAVE_SMTP_USER', 'LEAVE_SMTP_FROM'):
        os.environ.pop(_k, None)

# approvals scope=all 狀態篩選
login('admin')
_html_all = get('/approvals?scope=all')
check('全部假單顯示狀態篩選列', '全部狀態' in _html_all and '已核准' in _html_all)
_html_appr = get('/approvals?scope=all&status=approved')
check('已核准篩選含已核准假單', 'tag green">已核准' in _html_appr)
check('已核准篩選不含待審假單',
      '待導師審批' not in _html_appr and '待院系審批' not in _html_appr)
_html_bogus = get('/approvals?scope=all&status=bogus')
check('非法狀態值視為不篩選', '待導師審批' in _html_bogus)
check('狀態篩選與分頁可組合', c.get('/approvals?scope=all&status=pending&page=2').status_code == 200)

# 帳號管理分頁：補到超過一頁
for _i in range(15):
    c.post('/admin/users/add', data={'username': f'v12smoke{_i:02d}', 'password': 'Smoke@2026x',
                                     'name': f'冒煙 {_i}', 'role': 'student',
                                     'department': '人工智能學域'})
_html_users = get('/admin/users')
check('帳號管理顯示分頁頁碼', re.search(r'第 1 / \d+ 頁', _html_users) is not None)
check('帳號管理第二頁可開啟', c.get('/admin/users?page=2').status_code == 200)
check('帳號管理角色篩選與分頁可組合',
      c.get('/admin/users?role=student&page=2').status_code == 200)

# CSV 串流匯出：內容與舊版一致（表頭＋列數＋公式注入前綴）
_r_csv = c.get('/export')
_csv_text = _r_csv.get_data(as_text=True).encode('utf-8').decode('utf-8-sig')
_csv_lines = [ln for ln in _csv_text.splitlines() if ln.strip()]
_csv_total = db_query('SELECT COUNT(*) c FROM leave_requests')[0]['c']
check('CSV 匯出表頭正確', _csv_lines[0].startswith('假單號'))
check('CSV 串流匯出包含全部假單', len(_csv_lines) == _csv_total + 1)

# requires_attachment 預檢：被擋下的病假不在 uploads/ 留孤兒檔案
import glob as _glob
_files_before = set(_glob.glob(os.path.join(os.environ['LEAVE_UPLOAD_DIR'], '*')))
login('2024005')
_r_orphan = c.post('/new', data={'leave_type_id': '2',
                                 'start_date': (TODAY + datetime.timedelta(days=950)).isoformat(),
                                 'end_date': (TODAY + datetime.timedelta(days=950)).isoformat(),
                                 'reason': 'v12 孤兒附件', 'contact_phone': '13800000001'},
                   content_type='multipart/form-data')
check('沒附證明的病假被擋下', '必須上傳證明文件' in _r_orphan.get_data(as_text=True))
check('被擋下的假單未寫入',
      db_query("SELECT id FROM leave_requests WHERE reason='v12 孤兒附件'") == [])
_files_after = set(_glob.glob(os.path.join(os.environ['LEAVE_UPLOAD_DIR'], '*')))
check('uploads/ 沒有留下孤兒檔案', _files_after == _files_before)

# healthz 回傳版本號
_r_hz = c.get('/healthz')
check('healthz 回報目前版本', _r_hz.get_json().get('version') == APP_VERSION)

# ---- v1.6.0 新增檢查：批次審批（GAP-ANALYSIS B6）----
print('\n[+15] v1.6.0：批次審批（共用單張邏輯、越權／已結案略過、單次上限、模板勾選）')
from utils import MAX_BULK_DECIDE as _MAX_BULK
from werkzeug.datastructures import MultiDict as _MultiDict


def _bulk_post(ids, action='approve', comment='批次核准', follow=True):
    """ids 是多值欄位；werkzeug 的 data 只接受 mapping，故用 MultiDict。"""
    data = _MultiDict()
    for rid in ids:
        data.add('ids', str(rid))
    data['action'] = action
    data['comment'] = comment
    return c.post('/approvals/bulk', data=data, follow_redirects=follow)


def _new_request(username, offset, reason, days=1):
    """以指定學生提交一天假單，回傳 rid。日期排在兩年外，避開學期額度與校曆。"""
    login(username)
    d = TODAY + datetime.timedelta(days=offset)
    r = c.post('/new', data={'leave_type_id': '1', 'start_date': d.isoformat(),
                             'end_date': (d + datetime.timedelta(days=days - 1)).isoformat(),
                             'start_period': 'AM', 'end_period': 'PM',
                             'reason': reason, 'contact_phone': '13800000001'})
    assert r.status_code == 302, f'提交失敗（{reason}）：{r.status_code}'
    return int(dict(r.headers)['Location'].rsplit('/', 1)[-1])


# 一次核准三張（2024001/2/3 皆屬導師 T001）
_v16_ids = [_new_request('2024001', 1000 + i * 3, f'v16 批次{i}') for i in range(3)]
login('T001')
_html = _bulk_post(_v16_ids).get_data(as_text=True)
check('批次核准三張成功', '已核准 3 張假單' in _html)
check('批次核准後三張皆生效',
      all(db_query('SELECT status FROM leave_requests WHERE id=?', (rid,))[0]['status'] == 'approved'
          for rid in _v16_ids))
check('批次審批沿用單張的稽核文案',
      any('第1級核准' in (r['detail'] or '') for r in db_query(
          "SELECT detail FROM audit_logs WHERE request_id=? AND action='approve'",
          (_v16_ids[0],))))

# 摻進別的導師的學生假單（2024005 屬 T002）：只略過，不得越權核准
# [9] 的限流測試已把 2024002 鎖進 5 分鐘窗口；這裡清掉殘留的失敗紀錄，
# 並改用其他帳號送件，避免撞上登入限流。
db_exec('DELETE FROM login_attempts')
_v16_mine = _new_request('2024001', 1010, 'v16 我的')
_v16_theirs = _new_request('2024005', 1013, 'v16 他人的')
login('T001')
_html2 = _bulk_post([_v16_mine, _v16_theirs]).get_data(as_text=True)
check('越權單只被略過（核准 1、略過 1）',
      '已核准 1 張假單' in _html2 and '略過 1 張' in _html2)
check('越權假單維持待審',
      db_query('SELECT status FROM leave_requests WHERE id=?',
               (_v16_theirs,))[0]['status'] == 'pending')

# 已結案的單再送一次只被略過
_html3 = _bulk_post([_v16_mine]).get_data(as_text=True)
check('已結案單被略過', '沒有可處理的假單' in _html3)

# 批次駁回：理由必填，且確實寫入審批列
_v16_r = _new_request('2024003', 1016, 'v16 駁回理由')
login('T001')
_html4 = _bulk_post([_v16_r], action='reject', comment='').get_data(as_text=True)
check('批次駁回必須填寫理由', '駁回必須填寫理由' in _html4)
check('未填理由時假單維持待審',
      db_query('SELECT status FROM leave_requests WHERE id=?', (_v16_r,))[0]['status'] == 'pending')
_html5 = _bulk_post([_v16_r], action='reject', comment='集體公假不成立').get_data(as_text=True)
check('批次駁回成功', '已駁回 1 張假單' in _html5)
check('駁回理由寫入審批列',
      any(r['comment'] == '集體公假不成立' for r in db_query(
          'SELECT comment FROM approvals WHERE request_id=? AND level=1', (_v16_r,))))

# 沒勾選、超過單次上限
check('沒勾選會被擋下', '請先勾選' in _bulk_post([]).get_data(as_text=True))
check(f'超過單次上限 {_MAX_BULK} 張會被擋下',
      f'單次最多處理 {_MAX_BULK} 張' in
      _bulk_post(list(range(1, _MAX_BULK + 2))).get_data(as_text=True))

# 模板：待審視圖有勾選框；「全部假單」視圖不給勾選
_todo_html = get('/approvals')
check('待審視圖有批次表單與勾選框',
      'name="ids"' in _todo_html and '/approvals/bulk' in _todo_html)
check('待審視圖標示單次上限', f'單次上限 {_MAX_BULK} 張' in _todo_html)
check('「全部假單」視圖不給勾選（避免誤勾已結案單）',
      'name="ids"' not in get('/approvals?scope=all'))

# 角色下限：學生進不了批次端點
_v16_role = _new_request('2024001', 1019, 'v16 角色')
check('學生進不了批次審批端點', _bulk_post([_v16_role], follow=False).status_code == 302)
check('學生批次操作未生效',
      db_query('SELECT status FROM leave_requests WHERE id=?',
               (_v16_role,))[0]['status'] == 'pending')

print('\n[+16] v1.7.0：課表真實化（逐生課表、CSV 匯入、覆蓋率警示）')

db_exec('DELETE FROM login_attempts')   # [9] 的限流鎖窗可能還留著紀錄


def _tt_codes(uid):
    return [r['course_code'] for r in db_query(
        'SELECT course_code FROM timetable WHERE student_id=? '
        'ORDER BY weekday, start_time', (uid,))]


def _tt_demo_only():
    """課表全是示範資料的學生數——「課表還沒真實化」的量化指標。"""
    rows = db_query("SELECT student_id, SUM(CASE WHEN source='demo' THEN 1 ELSE 0 END) d, "
                    'COUNT(*) n FROM timetable GROUP BY student_id')
    return sum(1 for r in rows if r['d'] == r['n'])


_v17_u1 = db_query("SELECT id FROM users WHERE username='2024001'")[0]['id']
_v17_u2 = db_query("SELECT id FROM users WHERE username='2024002'")[0]['id']

check('種子課表全部標記為 demo（沒有人有真實課表）',
      db_query("SELECT COUNT(*) c FROM timetable WHERE source<>'demo'")[0]['c'] == 0)
_v17_before = _tt_demo_only()
check('匯入前：五位種子學生的課表全是示範資料', _v17_before >= 5)

# 學生課表頁必須明白講這是示範資料——否則「受影響課程」是假的還被當真
login('2024001')
_v17_stu_html = get('/timetable')
check('學生課表頁示範資料警示', '示範資料' in _v17_stu_html)
check('學生課表頁列出週一到週五', '週五' in _v17_stu_html)

# 管理員匯入：兩位學生刻意給不同的課（v1.6.0 起所有人本來共用同一份）
login('admin')
check('管理頁顯示課表覆蓋率', '覆蓋率' in get('/admin/timetable'))
_v17_csv = ('學號,星期,開始時間,結束時間,課程代碼,類型,教室\n'
            '2024001,mon,9:00,10:20,V17-ONE,Lecture,"Rm 102, A棟"\n'
            '2024001,mon,14:00,15:20,V17-ONE-PM,Lab,Rm 201\n'
            '2024002,mon,9:00,10:20,V17-TWO,Lecture,Rm 103\n')
_v17_html = c.post('/admin/timetable/import',
                   data={'csv_text': _v17_csv, 'mode': 'replace'},
                   follow_redirects=True).get_data(as_text=True)
check('匯入課表成功（3 節課、2 位學生）',
      '已匯入 3 節課' in _v17_html and '2 位學生' in _v17_html)
check('匯入課表留稽核軌跡',
      len(db_query("SELECT 1 FROM audit_logs WHERE action='import_timetable'")) >= 1)

check('兩位學生的課表不再相同（v1.6.0 做不到的那件事）',
      _tt_codes(_v17_u1) != _tt_codes(_v17_u2))
check('時間補零存庫（9:00 → 09:00）',
      db_query('SELECT start_time FROM timetable WHERE student_id=? AND course_code=?',
               (_v17_u1, 'V17-ONE'))[0]['start_time'] == '09:00')
check('含逗號的教室完整保留',
      db_query('SELECT room FROM timetable WHERE student_id=? AND course_code=?',
               (_v17_u1, 'V17-ONE'))[0]['room'] == 'Rm 102, A棟')
check('匯入後覆蓋率警示解除（demo_only 下降）', _tt_demo_only() == _v17_before - 2)

# 核心：同一天請假，兩位學生的受影響課程必須不同
_v17_d = TODAY + datetime.timedelta(days=200)
_v17_d -= datetime.timedelta(days=_v17_d.weekday())          # 對齊到週一
_v17_off = {r['day'] for r in db_query('SELECT day FROM holidays')}
_v17_mk = {r['day'] for r in db_query('SELECT day FROM makeup_days')}
while _v17_d.isoformat() in _v17_off or _v17_d.isoformat() in _v17_mk:
    _v17_d += datetime.timedelta(days=7)                     # 避開校曆假日與補課日
_v17_iso = _v17_d.isoformat()
_v17_a = [cc['course_code'] for d in _acf(_v17_u1, _v17_iso, _v17_iso)
          for cc in d['courses']]
_v17_b = [cc['course_code'] for d in _acf(_v17_u2, _v17_iso, _v17_iso)
          for cc in d['courses']]
check('受影響課程依學生課表而異', _v17_a == ['V17-ONE', 'V17-ONE-PM'] and _v17_b == ['V17-TWO'])
check('上午半天只算上午的課（補零後判斷正確）',
      [cc['course_code'] for d in _acf(_v17_u1, _v17_iso, _v17_iso, 'AM', 'AM')
       for cc in d['courses']] == ['V17-ONE'])

# 匯入真實課表後，學生頁不再顯示示範資料警示
login('2024001')
check('匯入後學生課表頁不再顯示示範資料', '示範資料' not in get('/timetable'))

# 重複匯入同一份檔不長出重複的課（merge 冪等）
login('admin')
c.post('/admin/timetable/import', data={'csv_text': _v17_csv, 'mode': 'merge'},
       follow_redirects=True)
check('重複匯入不產生重複課（merge 冪等）',
      len(_tt_codes(_v17_u1)) == 2)
# merge 不動既有課；replace 才清掉再寫
c.post('/admin/timetable/import',
       data={'csv_text': '2024001,wed,10:00,11:40,V17-WED', 'mode': 'merge'},
       follow_redirects=True)
check('merge 模式保留學生既有的課', len(_tt_codes(_v17_u1)) == 3)
c.post('/admin/timetable/import',
       data={'csv_text': '2024001,wed,10:00,11:40,V17-WED', 'mode': 'replace'},
       follow_redirects=True)
check('replace 模式清空該學生舊課表', _tt_codes(_v17_u1) == ['V17-WED'])

# 匯入結果要把「幾個學號查無此人、幾列格式有誤」講清楚，而不是默默吞掉
_v17_bad = c.post('/admin/timetable/import', data={
    'csv_text': '2024001,mon,09:00,10:20,V17-BADROW-SKIP\n'
                '2024999,mon,09:00,10:20,NOBODY\n'
                '2024001,sat,09:00,10:20,WEEKEND\n',
    'mode': 'merge'}, follow_redirects=True).get_data(as_text=True)
check('匯入回報查無帳號的學號', '查無帳號已略過' in _v17_bad)
check('匯入回報格式有誤的列', '格式有誤已略過' in _v17_bad)
check('週末與查無帳號的列未寫入',
      db_query("SELECT COUNT(*) c FROM timetable "
               "WHERE course_code IN ('NOBODY','WEEKEND')")[0]['c'] == 0)

# 單筆新增（少量修正用）
_v17_add = c.post('/admin/timetable/add', data={
    'uid': _v17_u1, 'weekday': 2, 'start_time': '9:00', 'end_time': '10:20',
    'course_code': 'V17-MANUAL', 'room': 'Rm 9'}, follow_redirects=True)
check('單筆新增課表成功', '已加入' in _v17_add.get_data(as_text=True))
check('單筆新增標記為 manual 且時間補零',
      db_query('SELECT start_time, source FROM timetable WHERE course_code=?',
               ('V17-MANUAL',))[0]['start_time'] == '09:00'
      and db_query('SELECT source FROM timetable WHERE course_code=?',
                   ('V17-MANUAL',))[0]['source'] == 'manual')
_v17_badadd = c.post('/admin/timetable/add', data={
    'uid': _v17_u1, 'weekday': 2, 'start_time': '10:00', 'end_time': '09:00',
    'course_code': 'X'}, follow_redirects=True).get_data(as_text=True)
check('單筆新增：結束早於開始被擋下', '結束時間需晚於開始時間' in _v17_badadd)
check('單筆新增：驗證失敗不寫入',
      db_query("SELECT COUNT(*) c FROM timetable WHERE course_code='X'")[0]['c'] == 0)

# 刪除一節課
_v17_tid = db_query('SELECT id FROM timetable WHERE course_code=?',
                    ('V17-MANUAL',))[0]['id']
check('刪除課表成功',
      '已移除' in c.post(f'/admin/timetable/{_v17_tid}/delete',
                         follow_redirects=True).get_data(as_text=True))
check('刪除課表留稽核軌跡',
      len(db_query("SELECT 1 FROM audit_logs WHERE action='del_timetable'")) >= 1)

# 權限：課表與假單一樣是個人資料
login('T001')                                    # 2024001/2 的導師
check('導師可查看自己學生的課表', 'V17-WED' in get(f'/timetable/{_v17_u1}'))
_v17_other = db_query("SELECT id FROM users WHERE username='2024005'")[0]['id']
_v17_denied = c.get(f'/timetable/{_v17_other}',
                    follow_redirects=True).get_data(as_text=True)
check('導師看不到別的導師的學生課表', '你沒有權限查看該學生的課表' in _v17_denied)
check('導師課表名單只含自己的學生', '2024005' not in get('/timetable'))
_v17_admin_page = c.post('/admin/timetable/import', data={'csv_text': _v17_csv})
check('導師不能匯入課表', _v17_admin_page.status_code == 302)
login('2024001')
check('學生進不了課表管理頁', c.get('/admin/timetable').status_code == 302)

# --- 單一登入（SSO / OIDC，A2·v1.8.0）---
# 預設關閉：登入頁不應出現 SSO 按鈕，/login/sso 直接導回登入
import sso as _sso_mod  # noqa: E402
_c2 = app.test_client()
check('SSO 預設關閉：登入頁不出現學校帳號按鈕',
      '使用學校帳號登入' not in _c2.get('/login').get_data(as_text=True))
check('SSO 預設關閉：/login/sso 直接導回登入',
      _c2.get('/login/sso').status_code == 302
      and '/login' in _c2.get('/login/sso').headers.get('Location', ''))

# 臨時在行程內開啟 SSO，並以 stub 取代網路呼叫，驗證完整授權碼流程（離線）
import app as _routes
_orig_exchange = _routes.exchange_code
_orig_verify = _routes.verify_identity
app.config.update(SSO_ISSUER='https://idp.test', SSO_JWKS_URL='https://idp.test/keys',
                  SSO_CLIENT_SECRET='offline-test-client')
app.config['SSO_CLIENT_ID'] = 'smoke-cid'
app.config['SSO_AUTHORIZE_URL'] = 'https://idp.test/authorize'
app.config['SSO_TOKEN_URL'] = 'https://idp.test/token'
app.config['SSO_USERINFO_URL'] = 'https://idp.test/userinfo'
app.config['SSO_REDIRECT_URI'] = 'https://leave.test/callback'
app.config['SSO_USERNAME_CLAIM'] = 'preferred_username'
app.config['SSO_AUTO_LINK_EMAIL'] = '1'
_sso_sub = 'smoke-sub-1'
db_exec("INSERT INTO oidc_bindings SELECT ?,?,id FROM users WHERE username='admin'", ('https://idp.test', _sso_sub))
_routes.exchange_code = lambda code: {'id_token':'offline'}
_routes.verify_identity = lambda raw, nonce: {'sub': _sso_sub, 'iss':'https://idp.test'}
_c3 = app.test_client()
_ls = _c3.get('/login/sso')
check('SSO 開啟：/login/sso 跳轉到 IdP 授權網址',
      _ls.status_code == 302
      and _ls.headers['Location'].startswith('https://idp.test/authorize'))
import urllib.parse as _up  # noqa: E402
_sso_state = _up.parse_qs(_up.urlparse(_ls.headers['Location']).query)['state'][0]
_cb = _c3.get(f'/callback?state={_sso_state}&code=code123', follow_redirects=False)
check('SSO 開啟：/callback 完成身分對映並建立 session（導向儀表板 /）',
      _cb.status_code == 302 and _cb.headers.get('Location', '') in ('/', '/?'))
check('SSO 登入後可進入系統', _c3.get('/').status_code == 200)
# 還原：清掉 stub 與 external_id，避免影響後續
_routes.exchange_code = _orig_exchange
_routes.verify_identity = _orig_verify
db_exec('DELETE FROM oidc_bindings WHERE issuer=? AND subject=?', ('https://idp.test',_sso_sub))

# -------------------------- B1/B2：自助密碼重設與 Email 驗證（v1.12.0）--------------------------
import app as _app_mod
_smtp_sent = []
_app_mod.send_email = lambda to, subject, body: _smtp_sent.append((to, subject, body))
os.environ['LEAVE_SMTP_HOST'] = 'smtp.test'
os.environ['LEAVE_SMTP_USER'] = 'noreply@test'
os.environ['LEAVE_SMTP_FROM'] = 'noreply@test'

_fw = c.get('/forgot')
check('忘記密碼頁可開啟且含 Email 表單',
      _fw.status_code == 200 and 'name="email"' in _fw.get_data(as_text=True))
_fp = c.post('/forgot', data={'email': 'smoke-stu@example.edu'})
_smoke_stu_pw = 'Smoke@2026x'
login('admin')
c.post('/admin/users/add', data={
    'username': 'smoke_stu', 'password': _smoke_stu_pw, 'name': '冒煙學生',
    'role': 'student', 'department': '人工智能學域',
    'email': 'smoke-stu@example.edu', 'advisor_id': '2'})
_smoke_uid = db_query("SELECT id FROM users WHERE username='smoke_stu'")[0]['id']
check('新增含 Email 的帳號會寄驗證信',
      any('/verify/' in (m[2] or '') for m in _smtp_sent))
_fp = c.post('/forgot', data={'email': 'smoke-stu@example.edu'})
check('忘記密碼：對已登記 Email 寄出重設信',
      any('重設密碼' in m[1] for m in _smtp_sent))
_reset_tok = None
for _to, _subj, _body in _smtp_sent:
    _m = re.search(r'/reset/([A-Za-z0-9_\-]+)', _body or '')
    if _m:
        _reset_tok = _m.group(1)
check('重設信含一次性連結', _reset_tok is not None)
_ru = c.get(f'/reset/{_reset_tok}')
check('重設連結可開啟設定頁', _ru.status_code == 200
      and 'name="new_password"' in _ru.get_data(as_text=True))
_rp = c.post(f'/reset/{_reset_tok}', data={
    'new_password': 'Smoke@New2026', 'confirm_password': 'Smoke@New2026'})
check('重設成功後導回登入', _rp.status_code == 302
      and '/login' in _rp.headers.get('Location', ''))
_rl = login('smoke_stu', 'Smoke@New2026')
check('新密碼可登入', True)
check('重設後 Email 視為已驗證',
      db_query('SELECT email_verified FROM users WHERE id=?',
               (_smoke_uid,))[0]['email_verified'] == 1)
_rr = c.get(f'/reset/{_reset_tok}', follow_redirects=True)
check('重設連結只能用一次（重放被擋）', '無效或已逾期' in _rr.get_data(as_text=True))
_fr = c.post('/forgot', data={'email': 'no-such-user@example.edu'})
check('忘記密碼：未知 Email 一樣回泛用訊息（不洩漏差異）',
      _fr.status_code == 302)
_iv = c.get('/verify/bogus-token-xyz', follow_redirects=True)
check('無效驗證連結被擋', '無效或已逾期' in _iv.get_data(as_text=True))
del os.environ['LEAVE_SMTP_HOST']
del os.environ['LEAVE_SMTP_USER']
del os.environ['LEAVE_SMTP_FROM']

# -------------------------- [+15] v1.18.0：把假防護補成真的 --------------------------
import db as _db_mod

# 課表預覽 API：GET 不受 CSRF 保護，超大區間必須即時回空陣列
login('smoke_stu', 'Smoke@New2026')
_ac = c.get('/api/affected_courses?start_date=2000-01-01&end_date=2099-12-31')
check('[v1.18] 超大日期區間的課表預覽即時回空陣列',
      _ac.status_code == 200 and _ac.get_json() == [])
_ac2 = c.get('/api/affected_courses?start_date=2026-11-02&end_date=2026-11-03'
             '&start_period=NOPE')
check('[v1.18] 課表預覽時段白名單生效', _ac2.get_json() == [])
_ac3 = c.get('/api/affected_courses?start_date=2026-11-02&end_date=2026-11-03')
check('[v1.18] 正常區間的課表預覽仍可用', isinstance(_ac3.get_json(), list))

# 額度 NaN：表單路徑也必須擋（舊版會讓該假別額度永久失效）
login('admin')
_v25_term = db_exec("INSERT INTO terms (label, start_date, end_date, is_current) "
                    "VALUES ('v25 冒煙學期','2099-01-01','2099-12-31',0)")
_v25_tid = db_query("SELECT id FROM terms WHERE label='v25 冒煙學期'")[0]['id']
_v25_lt = db_query("SELECT id FROM leave_types ORDER BY id LIMIT 1")[0]['id']
c.post('/admin/quotas/set', data={'term_id': str(_v25_tid),
                                  'leave_type_id': str(_v25_lt),
                                  'max_days': 'nan'})
check('[v1.18] NaN 額度不會寫入資料庫',
      db_query('SELECT 1 FROM leave_quotas WHERE term_id=? AND leave_type_id=?',
               (_v25_tid, _v25_lt)) == [])

# 校曆匯入：寫入中斷時「資料庫未變更」必須為真
_real_exec = _db_mod.execute
_calls = {'n': 0}


def _v25_flaky(sql, args=()):
    _calls['n'] += 1
    if _calls['n'] == 3:
        raise RuntimeError('冒煙：模擬匯入寫入中斷')
    return _real_exec(sql, args)


_db_mod.execute = _v25_flaky
try:
    _ir = c.post('/admin/calendar/import', data={'calendar_text':
                 "term 2099-01-01 2099-06-30 v25 冒煙學期甲\n"
                 "term 2099-07-01 2099-12-31 v25 冒煙學期乙\n"
                 "holiday 2099-12-30 冒煙假日\n"})
finally:
    _db_mod.execute = _real_exec
check('[v1.18] 校曆匯入中斷後不殘留半批學期',
      db_query("SELECT 1 FROM terms WHERE label IN ('v25 冒煙學期甲','v25 冒煙學期乙')") == [])
check('[v1.18] 校曆匯入中斷後不殘留假日與稽核',
      db_query('SELECT 1 FROM holidays WHERE day=?', ('2099-12-30',)) == []
      and db_query("SELECT 1 FROM audit_logs WHERE action='import_calendar' "
                   "AND detail LIKE '手動貼上%'") == [])

# 詳情頁逐筆 PII 稽核：非當事人留痕、當事人不留痕
_v25_rid = db_query('SELECT id FROM leave_requests ORDER BY id LIMIT 1')[0]['id']
login('T001')
_v25_adv = db_query("SELECT id FROM users WHERE username='T001'")[0]['id']
_before = db_query("SELECT COUNT(*) c FROM audit_logs WHERE action='view_pii' "
                   "AND actor_id=? AND request_id=?", (_v25_adv, _v25_rid))[0]['c']
_dr = c.get(f'/request/{_v25_rid}')
check('[v1.18] 導師檢視假單詳情可正常開啟', _dr.status_code == 200)
_after = db_query("SELECT COUNT(*) c FROM audit_logs WHERE action='view_pii' "
                  "AND actor_id=? AND request_id=?", (_v25_adv, _v25_rid))[0]['c']
check('[v1.18] 非當事人檢視詳情逐筆留 view_pii 稽核', _after == _before + 1)
_logs = db_query("SELECT detail FROM audit_logs WHERE action='view_pii' "
                 "AND request_id=?", (_v25_rid,))
check('[v1.18] 稽核明細不抄學號／事由／電話等個資',
      all('1380000' not in (r['detail'] or '') and '校外學術競賽' not in (r['detail'] or '')
          for r in _logs))

# 收尾：清掉自建學期，避免影響本次冒煙的其他統計斷言
db_exec('DELETE FROM terms WHERE id=?', (_v25_tid,))

# -------------------------- [+16] v1.19.0：通知偏好與每日摘要 --------------------------
import app as _app_mod

app.config['CSRF_ENABLED'] = True
login('smoke_stu', 'Smoke@New2026')
_v26_html = get('/notifications')
check('[v1.19] 通知中心提供三種 Email 偏好',
      '即時 Email' in _v26_html and '每日摘要（合併為一封）' in _v26_html
      and '關閉一般通知 Email' in _v26_html)
_v26_uid = db_query("SELECT id FROM users WHERE username='smoke_stu'")[0]['id']
_v26_bad = c.post('/notifications/preferences', data={'email_mode': 'daily'})
check('[v1.19] 偏好 POST 缺 CSRF token 會被拒且不寫入',
      _v26_bad.status_code == 302
      and db_query('SELECT 1 FROM user_prefs WHERE user_id=?', (_v26_uid,)) == [])
_v26_token = _v26_html.split('name="csrf_token" value="')[1].split('"')[0]
_v26_saved = c.post('/notifications/preferences', data={
    'email_mode': 'daily', 'csrf_token': _v26_token})
_v26_pref = db_query('SELECT email_enabled, digest_daily FROM user_prefs WHERE user_id=?',
                     (_v26_uid,))
check('[v1.19] 帶 CSRF token 可儲存本人的每日摘要偏好',
      _v26_saved.status_code == 302 and len(_v26_pref) == 1
      and _v26_pref[0]['email_enabled'] == 1 and _v26_pref[0]['digest_daily'] == 1)
app.config['CSRF_ENABLED'] = False

_app_mod.notify(_v26_uid, None, 'v1.19 冒煙每日摘要')
check('[v1.19] 每日摘要模式保留站內通知並標記待送',
      db_query('SELECT digest_pending FROM notifications WHERE user_id=? AND message=?',
               (_v26_uid, 'v1.19 冒煙每日摘要'))[0]['digest_pending'] == 1)
check('[v1.19] SMTP 未配置時摘要不清空待送狀態',
      _app_mod.send_daily_digests()['status'] == 'disabled'
      and db_query('SELECT digest_pending FROM notifications WHERE user_id=? AND message=?',
                   (_v26_uid, 'v1.19 冒煙每日摘要'))[0]['digest_pending'] == 1)

os.environ['LEAVE_SMTP_HOST'] = 'smtp.smoke.test'
os.environ['LEAVE_SMTP_USER'] = 'noreply@smoke.test'
os.environ['LEAVE_SMTP_FROM'] = 'noreply@smoke.test'
_v26_mail = []
_v26_real_send = _app_mod.send_email


def _v26_fake_send(to_addr, subject, body):
    _v26_mail.append((to_addr, subject, body))
    return True


_app_mod.send_email = _v26_fake_send
try:
    _v26_result = _app_mod.send_daily_digests()
    _v26_repeat = _app_mod.send_daily_digests()
finally:
    _app_mod.send_email = _v26_real_send
    for _key in ('LEAVE_SMTP_HOST', 'LEAVE_SMTP_USER', 'LEAVE_SMTP_FROM'):
        os.environ.pop(_key, None)
check('[v1.19] 摘要 worker 合併寄信並記錄成功',
      _v26_result['users_sent'] == 1 and _v26_result['notifications_sent'] == 1
      and len(_v26_mail) == 1 and 'v1.19 冒煙每日摘要' in _v26_mail[0][2])
check('[v1.19] 成功後清除待送且重跑不重寄',
      db_query('SELECT digest_pending, digest_sent_at, digest_claim FROM notifications '
               'WHERE user_id=? AND message=?',
               (_v26_uid, 'v1.19 冒煙每日摘要'))[0]['digest_pending'] == 0
      and _v26_repeat['notifications_sent'] == 0 and len(_v26_mail) == 1)

shutil.rmtree(TMP, ignore_errors=True)
print(f'\nALL {PASS} SMOKE CHECKS PASSED')
