# 線上請假系統 · 1.21.0-pilot.1

## PostgreSQL 評估路徑（選配 · 非全量上線）

此路徑只供單校隔離評估，不能取代 Windows 單機試點。先在兩個**全新的空資料庫**中配置 PostgreSQL 14+，由校方 IT 建立只能連接評估庫的角色，並在受控工作站安裝 `pip install -r requirements-pg.txt`。先依上文建立並停止 SQLite 試點，執行 `pilot.py backup` 取得**含附件**的備份包。這個來源只應含虛構資料。

1. `set LEAVE_PG_DSN=postgresql://<role>:<password>@<host>:5432/<database>`（本機以外必須使用 `sslmode=verify-full`），`set LEAVE_STATE_DIR=<新的本機私有目錄>`。
2. `python pg_pilot.py import-backup <verified-bundle>`：只會寫入空 `public` schema；有任何物件即停止。來源、SQLite 資料庫和附件都不會被覆寫。本機目錄與資料庫以隨機 site ID 雙向綁定。
3. `python pg_pilot.py check`，再 `python pg_pilot.py serve`。首頁仍只有登入；`bind-sso` 和 `manage` 的可用範圍與 SQLite 版一致，但**禁止從 PostgreSQL 還原 SQLite 備份**。
4. `python pg_pilot.py backup` 會在可重複讀快照中匯出全部應用表，附掛附件後驗證雜湊與 SQLite 完整性；可再以 `import-backup` 還原到另一個全新資料庫與空本機目錄。
5. `python accept_pg.py --pg-bin <PostgreSQL bin 目錄>` 會自行建立並銷毀本機及時資料庫；只接受在本機空餘埠執行，不會連到既有服務。輸出包含功能結果與本機取樣延遲，不是容量認證。

已銷毀集群上的 PostgreSQL 17.12 實測：8 個並行提交只建立 1 張單、兩級審批、學生隔離、統計與 CSV 匯出、site 不匹配拒絕、覆寫拒絕，以及還原後資料核對皆通過。仍須校方在自己的 HA、TLS、連線數、備份與監控環境驗收；此路徑不提供多校租戶隔離、英文介面或正式 SLA。

## 單校試點

原倉 [LICENSE](../LICENSE) 僅免費授權內部評估；生產部署須另有商業授權。本次不修改原授權。Windows 建置：在 `leave-system` 安裝 `pyinstaller==6.22.3` 和 `requirements.txt`，執行 `python build_windows.py <輸出資料夾>`。

**用途：先在一台受控電腦，用虛構資料驗收。不是多校 SaaS，不是已獲校方批准的服務。** 試點使用 Waitress、SQLite WAL 和獨立資料目錄；不啟用示範帳號、虛構課表或預設密碼。

1. **Windows 發行包**：把 `AbsencePilot.exe` 放到只有自己或服務帳號能讀寫的本機資料夾，雙擊。首次依終端提示自訂管理員密碼（至少 12 碼，含大小寫與數字）；不要把密碼交給任何人。瀏覽器開 `http://127.0.0.1:5055`，帳號 `pilot-admin`。未提供程式碼簽章；遵守校方的執行政策，不要停用系統防護。
2. **從原始碼**：在 `leave-system/` 建 Python 3.11+ 虛擬環境，安裝 `python -m pip install -r requirements.txt`；執行 `python pilot.py init`、`python pilot.py check`、`python pilot.py serve`。Windows 可把 `python pilot.py` 替換成 `./AbsencePilot.exe`。啟動不覆寫舊庫。不要用下方示範版 `start.bat` 開放服務。
3. **走一張單**：管理員在「帳號管理」依序建同一測試院系的導師、院系審批人及虛構學生，為學生指定導師；在「學期與校曆」設定試用期。學生提交一天事假，由導師核准，學生重新登入核對結果。再新增「需院系」的假別，驗證只有第二級核准後生效。試點只有事假，其他假別、額度與留存期由學校決定。
4. **資料位置**：`.pilot-state/` 位於程式旁，可用 `LEAVE_STATE_DIR` 指向本地加密磁碟上的專用目錄；勿放網路磁碟、雲同步目錄、下載共用資料夾。Windows 需為服務帳號設定 NTFS ACL；資料庫及備份本身沒有加密。重啟必須沿用同一目錄；不得用 demo DB 覆蓋。
5. **維運**：`check` 檢查 DB 完整性與整合設定，`GET /healthz` 是存活探針，不代表郵件、SSO 或掃毒已驗通。`backup` 建立並驗證 DB＋活動附件快照。請先暫停寫入、將備份加密異地保存；`session.key`、退役附件與外部服務密鑰需分開保管。還原演練：在另一個空的測試目錄 `init` → `manage verify-backup <bundle>` → 確認指向測試目錄且服務停止後 `manage restore-backup <bundle> --yes` → `check` → 用原資料庫的帳號驗收。不要在運行中的正式庫試還原。
6. **課表與附件**：`manage import-timetable <UTF-8 CSV>`，實際學號需先建帳；請先備份再取代既有課表。未接掃毒引擎時拒收附件。啟用前由 IT 配置 `LEAVE_AV_CMD`（如 `clamdscan --no-summary {file}`，路徑含空白需加引號），驗證病毒庫、故障拒收與保存期限。先不用醫療資料。
7. **校內多人使用**：由校方在同主機配置 TLS reverse proxy 到 `127.0.0.1:5055`；設定 `LEAVE_BASE_URL` 為固定 HTTPS origin，重啟。不要直接轉發 HTTP 埠。設定服務自動重啟、每日備份、磁碟容量與 /healthz 監控及值班窗口。對外轉發前先驗收，不要公開實際資料。
8. **OIDC**：僅支援 confidential client、`client_secret_post`、RS256。設定 `SSO_ISSUER`、`SSO_JWKS_URL`、`SSO_CLIENT_ID`、`SSO_CLIENT_SECRET`、`SSO_AUTHORIZE_URL`、`SSO_TOKEN_URL`、`SSO_REDIRECT_URI`（必須為 HTTPS 服務 origin 加 `/callback`）。校方核實 subject 後執行 `bind-sso <本地帳號> <subject>`。檢查簽章、issuer、audience、nonce、效期與多 audience 的 azp。只按 issuer＋subject 綁定；不沿用舊 external_id、不按姓名或 Email 自動連結、不按 claims 自動給管理員權限。
9. **事件整合**：預設關閉。`LEAVE_EVENT_TOKEN` 設為至少 32 字元隨機值，僅透過 HTTPS 使用 `GET /api/v1/events?after=0&limit=50`，在 Authorization header 傳 Bearer token。欄位僅事件 ID、假單 ID、動作、本機時間；時間依主機時區設定。每次依 `next_cursor` 續讀，limit 上限 100。`LEAVE_WEBHOOK_URL` 與另一把獨立 `LEAVE_WEBHOOK_SECRET` 配妥後，排程單一 `dispatch` 作業，成功 2xx 才推進游標，每次最多 50 筆。接收端先校驗 HMAC-SHA256(`X-Leave-Timestamp` + `.` + 原始 body)，拒收過期時間戳，以 event_id 去重後才回 2xx。支援至少一次投遞，不是即時推播 SLA。事件 ID 可關聯假單，僅授權校內服務可取用。
10. **上線 Go/No-go**：教務核對課表來源、代理權限、兩級政策；IT 驗證真實 IdP、SMTP、TLS、掃毒、並發峰值、備份異地還原與監控；資料負責人簽核蒐集目的、保留期和備份存取。任一未核對就維持模擬資料，故障退回既有人工流程。PostgreSQL 遷移、多校租戶隔離、完整英文介面、法律簽核及 SLA 均非本版交付，不應據此承諾全校上線。

**重跑驗收**：確認 5055 未被使用，在 `leave-system/` 執行 `python accept_pilot.py` 或 `python accept_pilot.py --exe <AbsencePilot.exe 路徑>`。使用臨時資料目錄、真實 HTTP、三種角色與兩筆並行提交，檢查只有一張單被建立、順序核准、備份可驗證。這是功能驗收，不是容量壓測。

### 歷史原型說明（v1.20.0）

以下記錄保留供開發與示範；若與試點章節衝突，以試點章節為準。

學生線上提交假單 → 導師審批 → （必要時）院系複核 → 核准生效。Flask + SQLite，開箱即跑。

> **導讀**：本文件描述**原型已實作能力**；尚未關閉的工程缺口見
> [`../GAP-ANALYSIS.md`](../GAP-ANALYSIS.md)，整個 SaaS 提案包的痛點、現況標籤與
> 文件矛盾校準見 [`../SAAS-PAIN-POINTS.md`](../SAAS-PAIN-POINTS.md)，
> 智能化路線與倫理邊界見 [`../AI-ROADMAP.md`](../AI-ROADMAP.md)、
> [`../AI-ETHICS.md`](../AI-ETHICS.md)。版本歷程以 [`../CHANGELOG.md`](../CHANGELOG.md) 為準。

## 啟動

```bash
# 僅示範：Windows 可雙擊 start.bat；bash：
LEAVE_DEMO=1 python app.py
```

打開 <http://127.0.0.1:5055>。首次啟動自動建庫並寫入示範資料。

## 演示帳號（統一密碼 `Demo@2026`）

| 角色 | 帳號 | 姓名 | 能做的事 |
|---|---|---|---|
| 學生 | `2024001` | 李政霖 | 提交/查看/撤回自己的假單 |
| 學生 | `2024002` `2024003` `2024004` `2024005` | — | 同上 |
| 導師 | `T001` | 陳導師 | 審批 AI-1 班（第 1 級） |
| 導師 | `T002` | 林導師 | 審批 AI-2 班 |
| 院系 | `F001` | 王院辦 | 複核人工智能學域（第 2 級） |
| 管理員 | `admin` | 系統管理員 | 帳號管理、假別管理 |

## 審批規則

- 請假 **≤ 3 天**：導師核准即生效。
- 請假 **> 3 天**，或假別標記「需院系審批」（公假、喪假）：導師核准後自動轉院系複核。
- 病假**必須**上傳證明文件。
- 駁回必須填寫理由，理由會通知學生。
- 天數按半天粒度計：同日 AM→PM = 1 天，同日 AM→AM = 0.5 天。
- **批次審批（v1.6.0）**：待審清單可勾選多張一次核准／駁回，整批包在單一交易內
  （要嘛全成、要嘛全退）；每張都重新驗權，越權、已結案或已被他人處理的單只被略過，
  單次上限 50 張。

## 表單校驗

- 單張假單最多 **90 天**。
- 最多可回溯補請 **30 天**內的假。
- **同一區間不可重複請假**；被阻擋時會提示衝突的假單編號。已駁回／已撤回的假單不佔用區間。
- 同一天請假時，**結束時段不可早於開始時段**（同日「下午→上午」是矛盾輸入：天數算 0.5、受影響課程卻按全天計）。
- 自由文字長度上限：事由 **500 字**、審批意見 **300 字**、聯絡電話 **30 字**（前端 `maxlength` 先擋，後端再校驗）。
- 聯絡電話格式：僅能包含數字與 `+ ( ) -` 空格（非必填；填了就必須像支電話）。
- 附件上限 **8 MB**，超出時頁面提示「上傳內容過大」並導回（不會出現白底錯誤頁）。

## 課表 × 請假（受影響課程）

- 學生在「提交假單」頁選定**起訖日期**與**上午／下午時段**後，系統即時算出並顯示請假期間會錯過的課程（日期、星期、時段、課程代碼）。
- 按半天粒度：同日 AM→PM 為全天；單一時段只列該上午／下午的課；多日假的中間日為全天。
- 假單送出時，受影響課程一併寫入 `leave_requests.affected_courses`（JSON），假單詳情頁可見，方便導師判斷課程衝突。
- 資料來源為 `timetable` 表，**逐生存放**；`seed` 寫入的那份一律標 `source='demo'`，
  頁面會明白標示「這是示範資料」。正式環境請匯入真實課表或對接 SIS / LMS。

## 課表檔（v1.7.0 · 逐生課表）

一列一節課，CSV。`#` 開頭為註解，表頭可省略（省略時按下列順序解讀）：

```
# 學號,星期,開始時間,結束時間,課程代碼,類型,教室,備註
2024001,mon,09:00,10:20,AIAA 2205-L01,Lecture,"Rm 102, A棟",W4
2024002,mon,13:00,14:20,DSAA 2010-L02,Lab,Rm 205
```

- **欄名很寬鬆**：中英文、簡繁與常見別名都收（`student_no`／`學號`／`学号`、`weekday`／`星期`、
  `start_time`／`開始時間`、`course`／`課程代碼`…），教務處匯出的檔可以直接貼。
- **星期**：`mon`…`fri`、英文全名、`週一`／`周一`／`星期一`、`1`…`5`。週末列會被擋下並列為錯誤。
- **時間**：`9:00` 與 `09:00` 都收，一律以**零填充的 `HH:MM`** 存庫（`'9:00' < '12:00'` 是
  `False`，不補零會把上午的課判成下午的課）。
- **模式**：`replace`（預設）對「檔案中出現的學生」先清空再寫入，對應教務處整份匯出；
  `merge` 只新增／更新，適合增量補課。同一份檔重複匯入不會長出重複的課（冪等）。
- **查無學號、格式錯誤的列不中斷匯入**：錯列會連同行號回報，其餘照常寫入。
- 單次上限 5,000 節課。

三種進場方式：

| 方式 | 說明 |
|---|---|
| 管理後台 | `/admin/timetable`：覆蓋率警示 → 選學生 → 週課表 → 單筆增刪，或貼上／上傳 CSV |
| CLI | `flask import-timetable data/timetable-sample.csv`（加 `--merge` 走增量模式） |
| 檢視 | `/timetable`：學生看自己的；導師／院系／管理員可選學生查看 |

> 覆蓋率（`timetable_coverage()`）是管理頁第一眼的數字：**多少人的課表還是示範資料**。
> 不把它降下來，整套「課表感知」都只是裝飾。

## 校曆檔（學期／假日／補課日）

系統吃一份純文字校曆檔，三種行（`#` 開頭為註解）：

```
term    2026-09-01  2026-12-25  2026-27 秋季學期
holiday 2026-10-01  2026-10-07  國慶節
makeup  2026-10-10  fri         補星期五課程（國慶假期調課）
```

- `term`：學期起訖日＋標籤；`apply_calendar()` 會把涵蓋今天的學期自動設為目前（已有目前學期則不擅改）。
- `holiday`：放假區間，**含端點自動展開成每一天**；單日只需寫一個日期、第二欄留空。假日不列受影響課程。
- `makeup`：補課／調課日，第三欄是「被補的星期幾」——可用 `mon`…`fri`、英文全名、`週五`／`周五`／`星期五`、`1`…`5`，或直接給一個日期（取那天星期幾）。補課日即使落在週六／假日也照常上課，且改按被補那天的課表計缺課。
- 單行格式錯誤不會中止匯入：錯行會列在回應的 `errors`，其餘正確照常寫入。重複匯入採冪等 UPSERT，不會長出重複資料。

三種進場方式：

| 方式 | 說明 |
|---|---|
| 管理後台 | `/admin/terms` 的「校曆檔匯入」卡片：一鍵帶入內建預設，或貼上文字 |
| CLI | `flask import-calendar [path]`；不帶路徑時自動挑選涵蓋今天的內建校曆 |
| 首次啟動 | `terms` 表為空且內建檔涵蓋今天時，`seed_calendar()` 直接匯入真實校曆，否則回退佔位學期 |

內建檔放在 `data/`，目前收錄 `hkustgz-2026-27.txt`（港科大（廣州）2026–27 學年，四學期制）。檔頭記錄來源 URL 與原文「2027 假期為 TBC」警告——政府約 2026-11 公告後，改檔重跑 `flask import-calendar` 即可更新。`PRESETS` 白名單擋路徑穿越，只認登錄過的檔名。

## 備份、驗證與還原（v1.14.0）

備份包是一個目錄，內含一致性的 `database.sqlite3` 快照、可選的 `uploads/`，以及記錄
格式版本、應用版本、UTC 建立時間、每個檔案大小與 SHA-256 的 `manifest.json`。
資料庫使用 SQLite 在線備份 API，不是直接複製仍在寫入的資料庫檔。

```bash
# 建立完整備份；預設輸出至 backups/leave-backup-<UTC>-<id>/
flask backup

# 只備份資料庫；也可改用 --output-dir DIR 指定備份父目錄
flask backup --no-uploads

# 還原前必做：驗證清單、SHA-256、SQLite 完整性與核心資料表（不修改資料）
flask verify-backup backups/leave-backup-20261105T120000Z-abcd1234

# 先停止所有應用進程，再明確確認還原
flask restore-backup backups/leave-backup-20261105T120000Z-abcd1234 --yes

# 只還原資料庫，完整備份中的附件與目前 uploads/ 都不動
flask restore-backup backups/leave-backup-20261105T120000Z-abcd1234 --yes --db-only
```

- **還原前必須停止應用**：先跑 `verify-backup`，確認備份來源與時點正確，再加 `--yes`。
  還原只提供 CLI，沒有 Web 入口；未加 `--yes` 會在修改任何資料前拒絕執行。
- **可回退**：每次還原會把原資料庫、`-wal`／`-shm` sidecar 與將被替換的附件保存到
  `restore-rollbacks/pre-restore-*`。安裝後會再次檢查資料庫，失敗時嘗試補償原狀；
  無論成功或失敗都應保留該目錄，確認系統正常後再依留存政策處理。
- **附件語意**：資料庫專用備份本來就沒有附件；還原這種備份，或對完整備份加
  `--db-only`，都不會清空或替換目前的 `uploads/`。
- **遞迴防護**：完整備份拒絕把輸出目錄設在附件目錄內，避免暫存備份再次被納入複製。
- **安全驗證**：拒絕絕對路徑、`..` 路徑穿越、反斜線、重複或未列出檔案與符號連結；
  即使攻擊者重算 manifest 雜湊，非 SQLite 或缺少核心資料表的快照仍會被拒絕。
- **個資與密鑰邊界**：備份包及 pre-restore 副本含有學生資料與病假證明等個資，預設目錄
  已納入 `.gitignore`，不得提交 Git 或放進公開儲存；應限制檔案權限、加密異機副本並訂留存期。
  環境變數、SMTP 密碼、Flask secret、SSO client secret 與部署組態**不在備份包內**，
  災難復原時須由部署秘密管理流程另行恢復。
- **定期演練**：至少在隔離環境定期執行「備份 → 驗證 → 還原 → 登入抽查假單與附件」，
  並記錄恢復時間與結果；只確認備份目錄存在，不代表真的可復原。正式部署仍應安排異機
  備份、加密、留存輪替與監控告警。

## 未來智能化（v1.15.0–v1.16.0 規劃，非本版功能）

這兩版新增的是**路線、治理與倫理邊界**，不是模型功能。完整藍圖見
[`../AI-ROADMAP.md`](../AI-ROADMAP.md)，倫理框架與上線檢核表見
[`../AI-ETHICS.md`](../AI-ETHICS.md)，企業提案的交付閘門見
[`../saas/plan.html`](../saas/plan.html) §5.1／§5.2。

- **現況**：所有審批、額度、受影響課程、權限與稽核仍由確定性規則處理；沒有 AI／LLM 呼叫、
  沒有新套件、沒有個資外送。
- **順序**：H0 政策版本／去識別化／評估／特徵開關（**與倫理審查並行**）→ H1 規則式智慧 →
  H2 影子模式與受限建議 → H3 唯讀副本上的匯總洞察。
- **紅線**：AI 只能輔助，不得決定結果、不得放寬 `role_scope()`、不得自由生成政策、
  不得把原始事由或證明附件送外部模型；學生可無痕、免理由要求全程人工處理。
- **倫理**：合規不等於倫理。學生可查閱／更正／刪除建議且不影響正式假單；
  不得以建議採納率考核審批人；含學生代表的獨立倫理審查對每次升級有否決權；
  事故後須**復權**回原狀，舉證責任在學校。同意不是禁止用途的萬用授權。
- **回退**：特徵開關、逾時降級、熔斷與還原演練都通過前，不讓模型進生產路徑；
  發生自動決策、個資外流、無法解釋的建議，或學生拒絕 AI 被記錄／差別對待，即退回純規則流程。
- **維運勾稽**：未來若真的新增 `ai_suggestions` 等表，必須同步納入 `backup.py` 的備份、
  manifest 驗證與還原演練，否則「可刪除建議」與「可還原」會互相矛盾。

## Email 通知偏好與每日摘要（v1.19.0）

通知中心提供三種本人偏好：**即時 Email**、**每日摘要（合併為一封）**、**關閉一般通知 Email**。
沒有偏好記錄的既有帳號維持舊版即時 Email 行為。無論選哪種模式，**站內通知都會保留**；
密碼重設、Email 驗證等安全郵件不受一般通知退訂影響。

選擇每日摘要後，一般通知會以 `digest_pending=1` 持久化，不立即寄信。部署環境須每日由 cron
或工作排程器執行：

```bash
flask send-digests                 # 寄送所有到期待送摘要
flask send-digests --claim-ttl 30  # 回收超過 30 分鐘的異常中斷認領
```

worker 按使用者認領待送通知，在資料庫交易外合併寄信；失敗會保留待送並釋放認領，供下一輪
重試。SMTP 未配置時不會清除待送狀態。部分失敗時 CLI 回傳失敗狀態，便於排程監控。
切換為即時或關閉會取消尚未寄出的摘要，worker 也會複核目前偏好；已進入 SMTP 投遞的郵件
無法撤回，站內通知與寄送歷史不受影響。
**投遞語意為 at-least-once**：若 SMTP 已收信、但程序在資料庫標記完成前被強制終止，極端情況
仍可能重複寄送；正式環境應配置失敗告警與送達監控，不應宣稱 exactly-once。

## 安全設計

| 項目 | 做法 |
|---|---|
| CSRF | 所有 POST 表單需帶 session 內的 CSRF token，不符者直接拒絕 |
| 安全標頭 | 回應加 `X-Content-Type-Options: nosniff`、`X-Frame-Options: DENY`、`Referrer-Policy` 與基本 `Content-Security-Policy`（含 `frame-ancestors 'none'）；動態頁面另加 `Cache-Control: no-store`（登出後「後退」不復現資料） |
| Session | 登入成功時重設 session（防 fixation）；cookie 設 `HttpOnly` + `SameSite=Lax`；閒置超過 `LEAVE_SESSION_IDLE_MINUTES`（預設 480 分鐘）需重新登入 |
| Session 作廢 | 管理員重設密碼或使用者自改密碼後，`users.pwd_changed_at` 更新，登入早於此時間的舊 session 一律登出（簽名 cookie 無法逐出，以時間戳記檢驗） |
| 登入限流 | 兩把鎖：`IP+帳號` 與 `僅帳號`（換 IP 也躲不掉），5 分鐘內失敗 8 次即鎖定；計數寫入 `login_attempts` 表——重啟不清零、多進程一致（正式環境量大可換 Redis，介面已隔離） |
| 附件存取 | 僅本人、該生導師、同院系審批人、管理員可下載；檔名含隨機字串防枚舉 |
| 附件內容 | 副檔名白名單之外，另依檔案頭魔術位元組（`%PDF`／PNG／JFIF／OLE2／ZIP）驗證真實格式——副檔名可以改，檔案頭改不了 |
| 密碼 | 長度 8–128 碼、須含大寫／小寫字母與數字、不可與帳號相同、不可與舊密碼相同、不可為常見弱密碼（`COMMON_PASSWORDS` 擋鎖，比對忽略大小寫）；管理端設定的密碼只在回應中呈現一次，不寫進 session cookie |
| SQL | 全部參數化查詢 |
| CSV 匯出 | 自由文字若以 `= + - @` 開頭會加 `'` 前綴，防止 Excel／Sheets 公式注入 |
| 帳號枚舉 | 帳號不存在時也跑一次固定 dummy hash 比對，拉平與「密碼錯誤」的回應時間差 |
| 自助密碼重設 | `/forgot` 對已登記與未登記的 Email 一律回同一句泛用訊息（不洩漏帳號是否存在）；重設信含一次性時效連結（`LEAVE_RESET_TOKEN_MINUTES` 預設 30 分鐘），DB 只存 token 的 SHA-256 雜湊；兌換守衛 `used_at IS NULL` 與寫入新密碼同交易（併發雙開只有一方成功，守衛影響 0 列的後到請求會看到連結失效而非重設成功，v1.19.2）；同一帳號一小時內申請上限 `LEAVE_RESET_MAX_PER_HOUR`（預設 5，防郵件轟炸）；重設成功即視為 Email 已驗證並刷新 `pwd_changed_at` 使所有舊 session 立即失效（v1.12.0，對應 GAP-ANALYSIS B1） |
| Email 驗證 | `users.email_verified` 欄位（預設 0，舊庫自動遷移）；管理端新增含 Email 的帳號且 SMTP 已配置時自動寄驗證信，`/verify/<token>` 一次性連結兌換後轉 1 並留稽核——確保重設信不會發進死信箱（v1.12.0，對應 GAP-ANALYSIS B2）。管理員真正修改或清空 Email 時，會重設驗證狀態並作廢全部未使用的驗證／重設 token；新地址非空且 SMTP 已配置時，於交易提交後寄出新驗證信。僅調整大小寫或首尾空白不觸發重設（v1.20.0） |
| 郵件絕對連結 | 重設密碼與 Email 驗證連結只使用固定、經校驗的 `LEAVE_BASE_URL`，不從請求 `Host` 生成，避免 Host header poisoning 將一次性令牌導向攻擊者網域（v1.19.1） |
| 個資讀取稽核 | 三條跨範圍 PII 讀取路徑——統計頁（`/stats`）、CSV 匯出（`/export`）、帳號清單（`/admin/users`）——每次存取皆寫入 `view_pii`／`export` 稽核軌跡，誰看過／匯出過全範圍個資皆可追溯（v1.9.0，對應 GAP-ANALYSIS D3） |
| 單張詳情頁 PII 稽核 | `/request/<rid>` 會露出事由、聯絡電話、附件與各級審批意見；非當事人（導師／院系／管理員）每次檢視寫一筆帶 `request_id` 的 `view_pii`，學生看自己的單不記；稽核明細只記「誰、何時、看了哪一張」，**不抄學號／事由／電話**（v1.18.0，關閉 GAP-ANALYSIS D3 細粒度稽核） |
| 輸入與匯入邊界 | `MAX_AFFECTED_DAYS = 360` 擋掉課表預覽 API 的超大日期區間（原本單一 GET 可跑 3.6 萬次逐日迴圈）並白名單檢查時段；校曆檔與假日批次匯入整批包進 `atomic()`，失敗不再留下半批資料卻回報「資料庫未變更」；額度設定以 `math.isfinite()` 拒收 NaN／±Inf（原本會讓限額永久靜默失效）；Email 驗證改用 `execute_guard()` 的影響列數判定一次性 token，失敗不改 `users`、不留稽核（v1.18.0） |
| 附件留存期與銷毀 | 終態假單（approved／rejected／withdrawn）的證明附件超過 `LEAVE_ATTACHMENT_RETENTION_DAYS`（內建 365）後，由 `purge_expired_attachments()` 先備份至 `attachments_purged/` 再銷毀、清空 `attachment` 欄並寫一筆 `purge_attachment` 稽核（可由 `/admin/cron/purge-attachments` 或 `flask purge-attachments` 觸發，支援 `dry_run`），落實 PIPL 留存最小化（v1.10.0，對應 GAP-ANALYSIS D1）。同一檔案被多張假單引用時按檔名分組：仍有未到期引用就只解除到期假單的引用並保留實體檔；全部引用到期才移動一次，資料庫失敗會回滾並恢復檔案（v1.20.0） |
| 附件掃毒 | 上傳證明文件先落系統臨時檔過掃毒引擎（`scan_file_for_malware()`，相容 ClamAV 退出碼：0=乾淨／1=感染），乾淨才移入 `uploads/`——感染檔自始不進附件區、不寫假單、寫 `av_block` 稽核。組態門控：設 `LEAVE_AV_CMD`（如 `clamdscan --no-summary {file}`）即啟用，未配置則通道關閉照常運行；掃描器故障依 `LEAVE_AV_FAIL_POLICY`（預設 `reject` fail-closed）處理，逾時 `LEAVE_AV_TIMEOUT`（30 秒）。存量重掃 `flask av-scan`：感染檔隔離到 `uploads/quarantine/`、清空全部引用假單的欄位並逐張留稽核；資料庫更新失敗時會嘗試恢復原檔並以非零狀態中止，避免留下指向已隔離檔案的引用（v1.11.0，對應 GAP-ANALYSIS D2；共享引用與失敗補償於 v1.20.0 補強） |
| 備份與還原 | SQLite 在線快照＋可選附件；manifest 記錄大小與 SHA-256，並檢查 SQLite 完整性、核心資料表、檔案清單、路徑與符號連結。還原只走 CLI、須停止應用並加 `--yes`；保留 pre-restore 副本，失敗嘗試補償原狀。DB-only 不動現有附件（v1.14.0，對應 GAP-ANALYSIS E3） |
| 後台防呆 | 管理員不可停用自己、不可停用最後一位在職管理員；新增帳號強制角色白名單、帳號格式、Email 格式與導師歸屬校驗 |
| 角色下限 | 「待我審批／全部假單」僅審批人與管理員可進入（v1.0.0 前學生可翻全系統待審假單）；儀表板彙總數字同樣依角色收斂範圍 |
| 列表搜尋 | `/my`、`/approvals`、`/stats`、`/export` 共用 `q`／`date_from`／`date_to`：關鍵字一律參數化並以 `ESCAPE '!'` 跳脫 `%`／`_`／`!`（輸入 `%` 不會變成全表匯出），可搜欄名由程式碼寫死；日期採「請假區間與查詢區間有交集」語意；搜尋條件只 `AND` 上 `role_scope()`／`todo_scope()`，只收窄不放寬（v1.13.0，對應 GAP-ANALYSIS E4） |
| 上傳邊界 | 附件超過 8 MB 回 413 並友善導回；超長原始檔名先截斷再落盤（避免超過檔案系統檔名上限而 500） |
| 開放重定向 | 400／413 的導回目標只沿用 Host 與本站相同的 referrer，其餘一律回 dashboard（referrer 是攻擊者可控的完整 URL） |
| 寫入原子性 | 提交／審批／撤回的多表寫入包在交易裡：要麼全部生效、要麼全部不發生；審批與撤回另以 `action='pending'`／`status='pending'` 條件守衛，雙擊或併發點擊只會生效一次，第二位操作者收到明確提示 |
| 通知可靠性 | Email 通道連線帶逾時（預設 10 秒，`LEAVE_SMTP_TIMEOUT` 可調）——郵件伺服器不可達時請求不會無限期掛起；且郵件不在交易內同步寄出：交易期間只入佇列，最外層交易提交後才寄（回滾則作廢），SMTP 連線期間不會佔著 SQLite 寫入鎖；撤回院系級假單時院系審批人同樣收到通知 |
| 院系完整性 | 學生與院系帳號必須填寫院系（新增與編輯兩路校驗）——審批範圍依院系匹配，空院系的學生會掉進「沒人審得了」的死角 |

> `SECRET_KEY` 預設為開發用值，部署前請設環境變數 `LEAVE_SECRET`；
> 走 HTTPS 時再加 `LEAVE_COOKIE_SECURE=1`。

## 功能清單

| 角色 | 功能 |
|---|---|
| 學生 | 提交假單（含附件、**依課表預覽受影響課程**；受本學期額度限制，超額被擋）、我的假單（狀態篩選＋關鍵字／日期區間搜尋＋分頁）、**我的課表**、撤回、查看審批進度與操作日誌、儀表板額度用量板、修改密碼 |
| 導師 | 待我審批（分頁＋搜尋）、全部假單（分頁＋狀態篩選＋搜尋）、核准/駁回、**批次審批**、**查看轄下學生課表**、班級請假統計（可搜尋與限定日期區間）、CSV 匯出（串流，記憶體不隨資料量成長，可帶列表篩選）、修改密碼 |
| 代理人 | 被委託期間與原審批人同一視角：看得到、審得動、附件打得開、通知同步收（過期自動失效） |
| 院系 | 同導師（第 2 級複核，範圍為所屬院系）；亦受院系層級委託；**可查本院系學生課表** |
| 管理員 | 帳號管理（分頁＋角色篩選）、停用/編輯、重設密碼、假別管理（是否需證明、是否需院系）、稽核日誌（動作篩選＋分頁）、委託審批管理（新增/刪除）、改派導師、學期管理（目前學期互斥）、每學期每假別額度設定、校曆假日（單日新增＋批次匯入）、**校曆檔匯入（學期／假日區間／補課日，內建預設一鍵帶入）**、**補課日管理（移除）**、**課表管理（覆蓋率警示／逐生週課表／單筆增刪／CSV 匯入）**、手動觸發催辦 |
共通：站內通知（分頁＋未讀篩選＋單則標為已讀；可選 Email 通道，需設定 `LEAVE_SMTP_*`）、操作日誌（誰在何時做了什麼）、PII 讀取稽核（統計頁／CSV 匯出／帳號清單每次存取皆留 view_pii／export 軌跡）、附件留存期與銷毀（終態假單逾保存期即先備份再銷毀並留 purge_attachment 稽核）、附件掃毒（上傳先掃後落盤、感染拒收並留 av_block 稽核）、淺色/深色主題切換。
維運：`GET /healthz` 健康檢查（無需登入，回傳 JSON，資料庫異常時回 503）；`/admin/cron/escalate` 催辦升級（可設 `LEAVE_CRON_TOKEN` 給外部 cron，`LEAVE_ESCALATE_DAYS` 調門檻，同一單 24 小時只催一次）；`/admin/cron/purge-attachments` 附件留存期銷毀（同 escalate 之 token 鑑權，`LEAVE_ATTACHMENT_RETENTION_DAYS` 調留存期，支援 `dry_run`）、`flask purge-attachments [--days N] [--dry-run]` 手動觸發同一邏輯；`flask av-scan [--no-quarantine]` 存量附件重掃（感染檔隔離到 `uploads/quarantine/`，供病毒庫更新後補掃）；`flask import-calendar [path]` 匯入／更新校曆、`flask import-timetable <csv> [--merge]` 匯入／更新課表（皆為冪等，政府公告假期或課表異動後重跑即可）；`flask backup [--no-uploads]`、`flask verify-backup <bundle>`、`flask restore-backup <bundle> --yes [--db-only]` 提供可驗證、可回退的備份還原（詳見「備份、驗證與還原」）。

## 目錄結構

```
leave-system/
  app.py              路由與業務流程（常數與純函式、DB 輔助分別見 utils.py / db.py）
  utils.py            純函式與常數（calc_days、validate_password、csv_safe 等，可單元測試）
  db.py               SQLite 連線 / 查詢輔助 / 通用 migrate
  backup.py           SQLite 在線備份、manifest 驗證與可回退還原（v1.14.0）
  calendar_import.py  校曆檔解析（純函式）＋ 冪等寫庫 ＋ 內建預設
  timetable_import.py 課表 CSV 解析（純函式）＋ 冪等寫庫 ＋ 覆蓋率統計（v1.7.0）
  schema.sql          資料庫結構
  data/               內建校曆檔（hkustgz-2026-27.txt）、課表範例（timetable-sample.csv）
  smoke_test.py       全鏈路冒煙測試（263 項）
  tests/              單元測試（pytest，302 項；本機 301 通過、1 略過）
  start.bat           一鍵啟動（預設含 LEAVE_DEBUG=1 自動重載）
  templates/          Jinja2 頁面模板
  static/css/         樣式
  uploads/            上傳的證明文件
  backups/            可驗證備份包（自動生成，含個資，Git 忽略）
  restore-rollbacks/  還原前副本（自動生成，含個資，Git 忽略）
  leave_system.db     SQLite 資料庫（自動生成）
```

## 測試

```bash
python -m pytest tests/ -v   # 302 項單元測試（本機 301 通過、1 略過；calc_days / 審批層級 / 學年 / 副檔名 / 密碼策略 / CSV 安全 / 認證加固 / 健壯性 / 範圍隔離 / v1.0.0 / v1.1.0 / v1.2.0 / v1.4.0 / v1.5.0 校曆檔 / v1.6.0 批次審批 / v1.7.0 課表真實化 / v1.8.0 單一登入 SSO / v1.9.0 PII 讀取稽核 / v1.10.0 附件留存期與銷毀 / v1.11.0 附件掃毒通道 / v1.12.0 自助密碼重設與 Email 驗證 / v1.13.0 列表搜尋與核准意見通知 / v1.14.0 備份驗證與可回退還原 / v1.18.0 假防護補強與單張詳情頁稽核 / v1.19.0 通知偏好、每日摘要與交易可靠性 / v1.19.1 安全郵件固定網域與 Host 偽造防護 / v1.19.2 密碼重設併發兌換 / v1.20.0 共享附件清理、存量隔離與 Email 生命週期）
python smoke_test.py         # 263 項全鏈路冒煙：兩級審批、撤回、CSRF、附件權限與內容嗅探、分頁、受影響課程、密碼策略、CSV 注入、統計範圍、healthz、session 失效、限流持久化、後台防呆、弱密碼擋鎖、通知分頁、快取標頭、一次性密碼、範圍隔離、假別管理、儀表板範圍、角色下限、撤回通知、稽核日誌、待辦分頁、重複審批守衛、撤回院系通知、單則已讀、電話格式、referrer 防護、SMTP 逾時、院系必填、交易內不寄信、狀態篩選、帳號分頁、CSV 串流、孤兒附件預檢、批次審批（越權／已結案略過、單次上限、模板勾選）、課表真實化（逐生課表、CSV 匯入與冪等、時間補零、覆蓋率、單筆增刪、課表檢視權限）、單一登入 SSO（預設關閉不顯示按鈕、/login/sso 導回登入、開啟後跳轉 IdP、/callback 身分對映並建立 session、自助密碼重設（忘記密碼頁、寄重設信、一次性連結、重放被擋、重設後視為已驗證、未知 Email 泛用回應、無效驗證連結））、v1.18.0 假防護補強（超大區間課表預覽、校曆／假日匯入回滾、Email 驗證一次性守衛、NaN 額度擋鎖、詳情頁逐筆 `view_pii` 且明細不抄個資）、v1.19.0 通知偏好與每日摘要（CSRF、待送狀態、合併寄送與冪等）
```

測試會使用**全新的暫存資料庫**，不會動到 `leave_system.db`。

## 環境變數

| 變數 | 預設 | 說明 |
|---|---|
| `LEAVE_SECRET` | `dev-only-change-me-in-production` | Flask `SECRET_KEY`，**部署前務必覆寫** |
| `LEAVE_COOKIE_SECURE` | `0` | 設 `1` 時 session cookie 加上 `Secure`（僅 HTTPS） |
| `LEAVE_SESSION_IDLE_MINUTES` | `480` | 閒置多久（分鐘）需重新登入 |
| `LEAVE_DB` | `leave_system.db` | 資料庫路徑（測試隔離用） |
| `LEAVE_UPLOAD_DIR` | `uploads/` | 附件上傳目錄 |
| `LEAVE_SMTP_HOST` / `LEAVE_SMTP_USER` / `LEAVE_SMTP_FROM` / `LEAVE_SMTP_PASS` / `LEAVE_SMTP_PORT` / `LEAVE_SMTP_TLS` | （未設則不啟用） | 選用 Email 通知通道；`HOST`/`USER`/`FROM` 三者齊全才啟用，發送失敗不影響主流程 |
| `LEAVE_SMTP_TIMEOUT` | `10` | SMTP 連線逾時（秒）。防止郵件伺服器不可達時請求無限期掛起 |
| `LEAVE_RESET_TOKEN_MINUTES` | `30` | 自助重設連結時效（分鐘），逾時即作廢（v1.12.0） |
| `LEAVE_RESET_MAX_PER_HOUR` | `5` | 同一帳號每小時重設信申請上限，超出靜默壓下（防郵件轟炸，v1.12.0） |
| `LEAVE_BASE_URL` | `http://localhost:5000` | 重設密碼與 Email 驗證連結的固定對外 origin；**永不採用請求 `Host`**。只接受 HTTP(S)、主機與可選埠號，不可含帳密、路徑、查詢或片段；正式部署必須改為實際 HTTPS 網址（v1.19.1 安全修復） |
| `LEAVE_DEBUG` | `0` | 設 `1` 開啟 Flask debug（自動重載＋除錯器）；`start.bat` 已預設開啟，正式部署請保持 `0` |
| `SSO_CLIENT_ID` | （未設則不啟用） | OIDC client_id；與下方四個 `SSO_*` 端點齊全時 SSO 才啟用 |
| `SSO_CLIENT_SECRET` | （未設則不啟用） | OIDC client_secret（授權碼兌換 access_token 用） |
| `SSO_AUTHORIZE_URL` | （未設則不啟用） | IdP 授權端點（跳轉登入） |
| `SSO_TOKEN_URL` | （未設則不啟用） | IdP 換 token 端點 |
| `SSO_USERINFO_URL` | （未設則不啟用） | IdP userinfo 端點（取身分聲明） |
| `SSO_REDIRECT_URI` | （未設則不啟用） | 回呼網址，須與 IdP 登記一致（本系統為 `/callback`） |
| `SSO_SCOPES` | `openid email profile` | 請求的 scope |
| `SSO_USERNAME_CLAIM` | `email` | 用來識別帳號的 claim（學號／教工號通常為 `preferred_username` 或 `sub`） |
| `SSO_ROLE_CLAIM` | （空） | 群組／角色聲明；有值且開啟自動開通時用來決定新帳號角色 |
| `SSO_DEFAULT_ROLE` | `student` | 自動開通時的預設角色（claim 角色不在白名單內時回落到此） |
| `SSO_PROVISION` | `0` | 設 `1` 時對「對應不到的 IdP 使用者」自動開通新帳號（密碼為隨機強雜湊，只能走 SSO） |
| `SSO_AUTO_LINK_EMAIL` | `1` | 設 `1` 時用 email 自動連結既有本地帳號；設 `0` 關閉此行為 |

## 單一登入（SSO / OIDC，v1.8.0）

標準 OIDC 授權碼流程已接好，但**預設關閉**——四個必要 `SSO_*` 端點／參數（`SSO_CLIENT_ID`、
`SSO_AUTHORIZE_URL`、`SSO_TOKEN_URL`、`SSO_USERINFO_URL`）齊全才啟用。啟用後：

- 登入頁出現「使用學校帳號登入」按鈕，點擊跳轉 `/login/sso` → IdP；
- IdP 回呼 `/callback`：先校驗 `state`（防 CSRF／授權碼注入），再兌換 code → 取 userinfo →
  對映到本地使用者 → 建立 session。任一環節失敗一律退回本地登入並閃錯，**不暴露錯誤細節**。
- 身分對映優先序（`sso.resolve_user`）：① `external_id` → ② username claim →
  ③ email 自動連結（可關） → ④ 自動開通（僅 `SSO_PROVISION=1`，新帳號給隨機強雜湊，
  **只能走 SSO**）。
- **本地帳密登入永遠保留為災難備援**：SSO 掛掉時管理員仍能以帳密進系統。

> ⚠️ 本版交付的是**接線通道**，不是「已完成 SSO 對接」：真實 IdP 連線參數與
> 群組／角色聲明 → 本地角色的對映規則屬各校部署設定，本倉不內含任何一家學校的憑證或假設。
> 生產環境還應補：ID-token 簽章驗證、nonce 重放防護。

## 上生產前還要補

1. **認證**：v1.8.0 已備妥 OIDC 授權碼接線通道（見「單一登入（SSO）」一節），填入校方 IdP 參數與角色對映即可啟用；本地帳密保留為災難備援。上線前仍應補 ID-token 簽章驗證與 nonce 重放防護。
2. **安全**：內容層惡意程式掃描**通道已於 v1.11.0 落地**（v0.9.0 先有檔案頭魔術位元組嗅探，
   擋掉改名偽裝；v1.11.0 起設定 `LEAVE_AV_CMD` 即啟用先掃後落盤，感染檔拒收並留 `av_block`
   稽核，`flask av-scan` 可重掃存量），但**掃毒引擎本體（ClamAV 等）仍須由部署環境安裝配置**；
   弱密碼擋鎖目前是靜態清單，正式環境可改
   Have I Been Pwned 的 k-anonymity API；`SECRET_KEY` 走密鑰管理服務；登入限流已
   持久化到 SQLite 並有按帳號鍵（多進程一致），量大後可再換 Redis 橫向擴展。
   （CSRF token、參數化 SQL、`SECRET_KEY` 環境變數、附件權限已於 v0.2.0 補上。）
3. **部署**：換 Gunicorn/Waitress + Nginx，SQLite 換 PostgreSQL（DDL 見 `../saas/schema.sql`）。
   v1.14.0 已有本機 SQLite 備份、驗證與可回退還原；正式部署仍須補異機加密副本、留存輪替、
   監控告警與定期還原演練，部署密鑰則由秘密管理系統另行保存。
4. **業務**：假期額度上限與學期/校曆已於 v1.4.0／v1.5.0 補上（假日不列受影響課程、補課日按被補星期幾計缺課）；課表已於 v1.7.0 改為**逐生可匯入**（CSV／CLI／管理後台），但真實課表仍須由學校匯出或對接 SIS/LMS，示範資料不可直接上線。仍待補：銷假流程、與教務考勤系統對接、企業微信通知（站內通知已就緒，Email 為可選通道，需自備 SMTP 伺服器）。
5. **合規**：個資讀取路徑稽核已於 v1.9.0 落地（**D3**：統計頁／CSV 匯出／帳號清單每次存取皆留 `view_pii`／`export` 軌跡）；附件留存期與銷毀已於 v1.10.0 落地（**D1**：終態假單逾保存期即先備份再銷毀並留 `purge_attachment` 稽核）；附件掃毒已於 v1.11.0 落地（**D2**：上傳先掃後落盤、感染拒收並留 `av_block` 稽核）——**D1／D2／D3 三項已關閉**；**v1.18.0 再補上單張假單詳情頁的逐筆 PII 檢視稽核**（非當事人每次檢視寫一筆 `view_pii`，明細不抄學號／事由／電話），因此 **D 組目前僅剩 D4 郵件偏好／通知頻率控制**（見 `../GAP-ANALYSIS.md` D3／D4 及 `../SAAS-PAIN-POINTS.md` §3、§7；用語與 `COMMERCIAL.md` §4 的 Readiness gate 統一）。另 `GAP-ANALYSIS.md` D5／`SAAS-PAIN-POINTS.md` D-9／T-10 登錄的**代理人範圍口徑不一致刻意未修**：放寬 `role_scope()` 等於讓代理人匯出委託人全系學生個資，屬政策決策而非技術債。掃毒引擎（ClamAV 等）須由部署環境安裝並配置 `LEAVE_AV_CMD` 後生效。個資（請假事由、病假證明）保存期限與存取權限仍須符合學校與《個人信息保護法》要求。
6. **智能化**：v1.15.0／v1.16.0 只訂路線與倫理邊界，v1.17.0 再補上整個 SaaS 的痛點與就緒度登錄（`../SAAS-PAIN-POINTS.md`，含工程前置與文件矛盾對照），皆不實作 AI；v1.18.0 是程式碼型改版（把假防護補成真的、關閉細粒度 PII 稽核），同樣沒有模型呼叫、新依賴或個資外送。任何模型功能都必須先完成 A1 唯讀副本、E1 事件契約、E2 雙語政策語料、D4 通知偏好與 H0 治理地基，再依 `../AI-ROADMAP.md` 的離場條件逐級審查，並通過 `../AI-ETHICS.md` §11 的上線前倫理檢核表（任一項未勾選即 No-Go）；預設關閉、可熔斷、可降級，學生可無痕要求全程人工處理。
