# Changelog ｜更新日誌

本專案所有變更記錄於此。格式參考 [Keep a Changelog](https://keepachangelog.com/)，
版本號依 [Semantic Versioning](https://semver.org/)（MAJOR.MINOR.PATCH）。

All notable changes to this project are documented in this file.

---

## [Unreleased]

### 1.21.0-pilot.1 — 單校試點候選版

- `pilot.py`：Waitress 回環監聽、獨立資料目錄、互動建管、SQLite WAL、檢查／備份／還原；不寫示範學生，不接受未掃描的附件。
- OIDC 改為 RS256 + JWKS、iss/aud/azp/nonce/時效及人工 issuer/subject 綁定。**不繼承舊 email／username 自動綁定，升級須重新核對身分。**
- 有界唯讀事件 API、HMAC Webhook（持久化游標，至少一次）；課表動態預覽採純文字渲染；同時提交的配額／日期在寫交易內重新驗證。
- Windows 本機驗收：302 passed、1 skipped（無建立符號連結權限）；263 smoke checks passed。原始碼和獨立 EXE 均透過真實 HTTP 完成建帳、兩筆並行提交僅一張成功、兩級審批、學生查結果及停服備份。另以獨立目錄完成還原演練。
- 不宣稱校方對接、全校負載、完整英文介面、法律／SLA 或商用發行已驗收。

### PostgreSQL 隔離評估（未發佈、非全校生產）

- 新增只進步匯入的 `pg_pilot.py`／`pg_store.py`：拒絕非空目标 schema、隨機 site ID 雙向綁定、遠端連線強制 verify-full、SQLite 备份還原禁止寫入 PostgreSQL；匯入前核對完整性、管理員、表格欄位、附件與列數。
-  調整交易、RETURNING id、PostgreSQL 並行送單的 row lock、HAVING 別名與 CASE max 相容性；事件饋送在中國本地時區下以交易順序推進。
- 新增可重複讀快照的可驗證可攜備份及 `accept_pg.py` 銷毀式本機集群驗收。PostgreSQL 17.12 實測八個並行提交只建立一張單、兩級審批、隔離／統計／匯出及還原核對通過；本機 80 次讀取 p95 約 168 ms，**不作為容量認證**。
- 修正 test_v23 以假單 ID 而非可能被其他測試共用的文字判斷 CSV 篩選結果。

## [1.20.0] — 2026-11-10

**安全與正確性修復：共享附件的完整生命週期，以及 Email 異動後的驗證狀態與安全連結。**

### Fixed ｜修復

- **共享附件留存清理**：`purge_expired_attachments()` 改按檔名處理全部假單引用。若仍有未到期
  引用，只解除到期假單的附件欄位並保留實體檔案；全部引用均到期時才移動一次檔案。任一同組
  資料庫更新失敗都會回滾並嘗試把檔案移回原位。`dry_run` 以 `would_detach_shared`／
  `would_purge` 區分兩種結果，CLI 另回報「共享保留僅清欄」數量。
- **存量病毒掃描**：`flask av-scan` 隔離共享感染檔後，會清空所有引用假單的附件欄位，並逐張
  寫入 `av_block` 稽核，不再只處理第一張。資料庫更新失敗時命令明確失敗，並嘗試把隔離檔
  恢復到 `uploads/`；若補償也失敗，會提示人工處理，不靜默留下懸空引用。
- **Email 異動生命週期**：管理員真正修改或清空 Email 時，在同一交易內重設
  `email_verified=0`、作廢該帳號所有未使用的 `verify`／`reset` token 並寫稽核。新地址非空且
  SMTP 已配置時，交易提交後寄出新的驗證信；舊驗證及重設連結立即失效。僅調整大小寫或首尾
  空白不觸發重設，清空 Email 則不寄信。

### Changed ｜調整

- 建號與修改 Email 共用 `_queue_verification_email()`，避免兩條路徑的郵件內容與 token 簽發
  邏輯漂移。
- `APP_VERSION` 1.19.2 → 1.20.0；根 README、原型 README、缺口分析、痛點登錄與提案首頁
  同步現況。本版無資料庫結構、路由、依賴或權限範圍變更；D5／D-9／T-10 政策待決事項不變。

### Tests ｜測試

- 新增 `tests/test_v29.py` 9 案：共享附件保留／全到期／dry-run／失敗補償、共享感染檔全引用
  清理與恢復、Email 修改後舊 token 作廢及新地址驗證、僅大小寫調整、清空 Email。
- 相關回歸 **44 passed**；本機全量 **301 passed、1 skipped**（302 collected），
  smoke **263 全過**；`compileall` 與 `git diff --check` 通過。

## [1.19.2] — 2026-11-09

**安全修復：密碼重設的一次性 token 在併發兌換失敗時不再回報成功。**

### Fixed ｜修復

- `reset_password()` 現在檢查 `execute_guard()` 的影響列數。若另一請求已先兌換同一
  token，後到請求會收到「連結已失效」並導回重新申請頁；不再錯誤顯示「密碼已重設」。
  守衛失敗時不修改密碼、不更新 session 作廢時間或 Email 驗證狀態，也不寫成功稽核。
- 正常重設流程、密碼強度與舊密碼檢查、token 時效及重放防護均維持不變。

### Changed ｜調整

- `APP_VERSION` 1.19.1 → 1.19.2；根 README、原型 README、缺口分析、痛點登錄與
  提案首頁同步現況。本版無資料庫結構、路由、依賴或組態變更。

### Tests ｜測試

- 新增 `tests/test_v28.py` 1 案，模擬兌換守衛影響 0 列，驗證失敗回應及所有相關資料
  均不變；該測試在修復前可穩定重現錯誤成功訊息。
- 本機全量 **292 passed、1 skipped**（293 collected），smoke **263 全過**；
  `compileall` 與 `git diff --check` 通過。

## [1.19.1] — 2026-11-09

**安全修復：安全郵件的令牌連結不再信任請求 Host。**

### Security ｜安全

- **Host header poisoning**：舊版 `_external_base_url()` 在請求週期內優先採用
  `request.url_root`。攻擊者可用偽造 `Host` 發起忘記密碼請求，或影響管理端建號流程，
  讓重設密碼／Email 驗證信包含指向攻擊者網域的一次性令牌連結。現在兩類郵件都只使用
  固定的 `LEAVE_BASE_URL`，完全不讀取請求 `Host`。
- `LEAVE_BASE_URL` 在啟動時校驗並正規化：只接受 HTTP(S) origin，可含埠號；拒絕其他
  scheme、缺主機、帳密、路徑、查詢、片段、空白與無效埠號。正式部署必須設定為使用者
  實際存取系統的固定對外網址，例如 `https://leave.school.example`。

### Changed ｜調整

- `APP_VERSION` 1.19.0 → 1.19.1；根 README、原型 README、缺口分析、痛點登錄與
  提案首頁同步現況。歷史版本段落與測試快照不改寫。
- 本版無資料庫結構、路由、依賴或通知偏好行為變更。

### Tests ｜測試

- 新增 `tests/test_v27.py` 14 案：合法 origin 正規化、十類無效／歧義組態、
  惡意 Host 下的重設密碼信與建號驗證信仍使用固定網域。
- 本機全量 **291 passed、1 skipped**（292 collected），smoke **263 全過**；
  `compileall` 與 `git diff --check` 通過。

## [1.19.0] — 2026-11-08

**程式碼型改版：完成 D4 通知偏好與每日摘要，並補上交易郵件及附件落盤的兩個可靠性缺口。**

### Added ｜新增

- **本人通知偏好**：通知中心可選即時 Email、每日摘要或關閉一般通知 Email；
  `POST /notifications/preferences` 只接受 `instant`／`daily`／`off` 白名單，並由全站 CSRF 防護。
  未建立偏好記錄的既有帳號維持即時 Email，站內通知永遠保留；密碼重設、Email 驗證等
  安全郵件不受一般通知退訂影響。
- **可重試的每日摘要**：新增 `user_prefs` 及通知的 `digest_pending`、`digest_sent_at`、
  `digest_claim`、`digest_claimed_at` 欄位；新庫由 `schema.sql` 直接建立，舊庫走冪等遷移。
  `send_daily_digests()` 以隨機 token 認領各使用者的待送通知，在資料庫交易外合併寄信；
  失敗會釋放認領並保留待送狀態，逾期認領可由下一輪回收，寄送期間新到達的通知不會被舊批次誤標完成。
- **摘要排程入口**：`flask send-digests [--claim-ttl 30]` 回報成功、失敗與逾期回收數量；
  部分失敗時回傳失敗狀態供排程監控。SMTP 未配置時不清除待送通知。
  投遞語意為 **at-least-once**：若 SMTP 已接受郵件、但程序在資料庫標記完成前被強制終止，
  極端情況仍可能重複寄送，不得宣稱 exactly-once。

### Fixed ｜修復

- **巢狀交易提前寄信**：`atomic()` 內層退出不再 flush 郵件；只有最外層交易成功提交後才寄送，
  外層回滾時一併丟棄交易內排入的郵件。
- **寫庫失敗留下敏感附件**：附件進入正式目錄後，若受影響課程計算或假單資料庫交易失敗，
  會補償刪除本次請求的唯一落盤檔案；不誤刪其他請求的附件，刪除失敗會留下人工清理警告。
- **退訂後舊摘要仍可能寄出**：切換為即時或關閉時，立即取消本人尚未寄出的摘要；
  worker 也會再次檢查目前偏好並清理直接改庫或舊程序留下的待送列。站內通知與寄送歷史保留，
  已進入 SMTP 投遞的單封郵件無法撤回。

### Changed ｜調整

- `APP_VERSION` 1.18.0 → 1.19.0；根 README、原型 README、缺口分析、痛點登錄、
  商業化就緒度與提案首頁同步版本、測試數及 D4 狀態。
- **EW-5 治理校準**：PRD 與提案首頁移除「個人綜合風險評分」、隱性權重及 GPA 趨勢輸入，
  改為可枚舉的固定條件與支持性人工跟進；EW-1～EW-5 明確屬提案設計，原型尚未交付，
  不作為懲戒、獎助、簽證或紀律處分依據。

### Governance ｜治理邊界

- D4 在**原型功能層**關閉；正式環境仍須配置 SMTP、每日排程、失敗告警與交付監控，
  也不能以此取代 DPIA／資料分級文件或關閉整個生產就緒門檻。
- D5／D-9／T-10 代理人統計與匯出範圍仍待教務處／DPO 政策決定，本版不擅自擴大個資存取。

### Tests ｜測試

- 新增 `tests/test_v26.py` 14 案：偏好預設與 upsert、CSRF／白名單、站內通知保留、
  摘要合併與冪等、退訂立即生效與 worker 複核、失敗重試、認領回收、SMTP 停用、CLI、
  安全郵件例外、巢狀交易及附件補償。
- `smoke_test.py` 新增 v1.19.0 段 7 項：256 → **263**。
- 本機全量 **277 passed、1 skipped**（278 collected），smoke **263 全過**；
  `compileall` 與 `git diff --check` 通過。

## [1.18.0] — 2026-11-06

**程式碼型改版：把殘留的「假防護」補成真的，並關閉 D3 細粒度稽核。**
前一版（v1.17.0）把文件漂移整理成登錄表，但盤點時也暴露出一類共通問題：
有些防護在程式碼裡「寫了」，卻因為漏掉一道檢查而從未真正生效。本版逐一補上，
同時把 `GAP-ANALYSIS.md` D3 自己登錄、一直沒做的「單張詳情頁逐筆 PII 稽核」關閉。

> **刻意不做的一件事**：`role_scope()`（統計／匯出／全部假單）與 `todo_scope()`
> （待辦／審批／詳情）對代理人的口徑不一致——被委託的審批人能審、能看詳情，
> 卻在 `/stats`、`/export` 看不到同一批單。看起來是 bug，但「讓代理人能匯出
> 委託人全系學生的個資」是**個資範圍擴張**，不是純技術修正，需校方先訂政策。
> 已登錄為 `SAAS-PAIN-POINTS.md` 的 D-9／T-10，本版不擅自放寬。

### Fixed ｜修復

- **課表預覽 API 沒有日期上限（DoS）**：`GET /api/affected_courses` 只驗角色就
  把 `start_date`／`end_date` 直送 `affected_courses_for()`，後者逐日迴圈沒有上界；
  任何學生用 `2000-01-01`～`2099-12-31` 單一 GET 就能跑 3.6 萬次迴圈並建數十萬
  個 dict，吃滿一個 worker，而且 GET 不受 CSRF 保護。`MAX_SINGLE_DAYS`／
  `MAX_BACKDATE_DAYS` 原本只擋 `/new` 提交，擋不到預覽。現在於函式層加
  `MAX_AFFECTED_DAYS = 360`（仍可預覽整學年），並補 `start_period`／`end_period`
  白名單與反向區間對調後才計天數——所有呼叫點一體適用。
- **校曆匯入宣稱「資料庫未變更」卻已寫入一半**：`admin_import_calendar()` 呼叫
  `apply_calendar()` 逐句 `execute()`，在非交易下每句各自 commit；一旦中途失敗，
  學期／假日可能已部分落庫，`is_current` 卻沒設，畫面還告訴管理員「資料庫未變更」，
  讓人以為不必重匯。現在整批寫入＋稽核包進 `atomic()`（與 `admin_import_timetable`
  一致）；`admin_import_holidays()` 也比照辦理，格式錯誤的行仍照舊「略過」，
  但寫入失敗不再留下半批假日。
- **Email 驗證的一次性 token 守衛是裝飾**：`verify_email()` 丟棄了
  `execute_guard()` 的影響列數，無條件接著改 `users` 並寫稽核。`consume_token()`
  只查詢不標記，併發雙開同一連結時兩邊都通過查詢，會留下第二筆「完成驗證」軌跡。
  現在守衛回 0 即視為已失效，且 `log_action` 一併移進交易，失敗不留痕
  （與 v1.12.0 的 `reset_password()` 對齊）。
- **額度設定接受 NaN，導致限額永久靜默失效**：`admin_set_quota()` 的
  `max_days < 0 or > 365` 對 `float('nan')` 兩邊皆 False，NaN 會寫入 `leave_quotas`；
  而 `quota_exceeded()` 的 `used + days > limit` 對 NaN 也恆 False，該假別從此不再攔截。
  現在以 `math.isfinite()` 擋掉 NaN／±Inf，並補上五種輸入的參數化回歸測試。

### Added ｜新增

- **D3 細粒度 PII 稽核（逐張）**：`/request/<rid>` 詳情頁會露出事由、聯絡電話、
  附件與各級審批意見，比 `/stats` 的彙總數字更敏感，卻是最後一個沒有留痕的讀取
  路徑。現在非當事人（導師／院系／管理員）每次檢視寫一筆 `view_pii`
  （帶 `request_id`，後台稽核頁可直接篩）；學生看自己的單不算跨範圍讀取，不記。
  稽核明細只記「誰、何時、看了哪一張」，**不抄學號／事由／電話**——沿用
  v1.13.0 對匯出稽核立的同一條紀律。`GAP-ANALYSIS.md` D3「仍待補」與
  `SAAS-PAIN-POINTS.md` D-3／P2 現況隨之更新。

### Changed ｜調整

- `APP_VERSION` 1.17.0 → 1.18.0；根 README、leave-system/README、GAP-ANALYSIS、
  SAAS-PAIN-POINTS、`saas/index.html` 與 `COMMERCIAL.md` §4 的版本、測試數與 D 組狀態同步
  （統一為「D1／D2／D3 已關閉，D 組僅剩 D4 通知偏好」）。
- **登錄表編號去重**：代理人範圍痛點改編 `D-9`（`D-8` 已被「同意萬用授權」佔用），
  v1.18.0 的文件矛盾條目改編 `M-11`（`M-10` 已被「原型說明書自身前後說法不一致」佔用）；
  所有交叉引用一併校正，歷史處置原文仍保留不改。
- **版本斷言不再寫死**：既有測試的 healthz／版本檢查維持動態比對 `APP_VERSION`
  （v1.8.1 起的慣例），本版發版不必改測試。

### Tests ｜測試

- 新增 `tests/test_v25.py` 23 案：區間上限（含反向、邊界、不查庫證明）、
  時段白名單、API 路由、兩條匯入交易的回滾、驗證 token 守衛失敗與正常流程、
  五種非有限額度輸入、詳情頁逐筆稽核（非當事人／當事人／不抄個資／後台可見）。
- `smoke_test.py` 新增 `[+15]` 段 9 項（真實 CSRF／session 環境）：247 → **256**。
- 本機全量 **263 passed、1 skipped**（原 240／1），smoke **256 全過**，
  `compileall` 與 `git diff --check` 通過。

## [1.17.0] — 2026-11-06

**文件型改版：把整個 SaaS 的痛點整理成可查核登錄表，並校準長期文件漂移。**
前一版補齊了 AI 倫理，但專案仍缺一份「現況到底還差什麼」的總帳：提案首頁、
月報、商業化文件、缺口分析與原型說明對版本、測試數、D 組狀態、風險分邊界、
成本口徑各說各話。本版把這件事變成可逐項回查、可逐項關閉的登錄表，並就地修正矛盾。

> **仍然不是功能上線。** 原型沒有 AI／LLM 執行路徑、模型 API 呼叫、新依賴、
> 資料庫遷移或個資外送；所有請假結果仍由人依確定性規則決定。
> 本版**不修改歷史報告的數字**，只加註記——改動具日期的紀錄等於竄改歷史。

### Added ｜新增

- **[`SAAS-PAIN-POINTS.md`](SAAS-PAIN-POINTS.md)**：痛點與就緒度登錄，內容包含
  - **三層判讀框架**：提案主張（claim）／原型現況（prototype）／生產就緒（production），
    並明定 `已解` 只代表「原型內關閉」，不等於可簽生產合約；
  - **七類痛點逐條標註來源檔案與章節**：現況痛點（P1–P7，源自 `saas/index.html` §1）、
    角色痛點（學生／審批人／管理員／教務處／DPO／校方 IT）、資料與合規（D-1～D-8）、
    技術與架構（T-1～T-9）、商業化與交付（B-1～B-8）、AI 治理與倫理（G-1～G-7）、
    文件矛盾（M-1～M-9）；
  - 每條皆附**現況標籤**（已解／部分／未解／漂移）、影響與既有解法或下一步；
  - **§7 文件矛盾校準登錄**：版本過時、D 組狀態衝突、舊測試數、月報 Phase 3 與 AI 紅線衝突、
    `¥0.45M/yr` vs `≈ ¥0.5M/yr`、`GAP-ANALYSIS.md` 歷史註記堆疊等，逐條給出衝突兩端與處置；
  - **§8 接下來最該處理的五件事**（C1 真實課表源、A1 PostgreSQL 對映、A2 SSO、
    E1／E2／D4 工程前置、商業化總閘）與**明確不建議現在做的四件事**；
  - **§9 防止再次漂移的維護規則**：版本、測試數、缺口狀態、治理邊界各自的唯一來源；
  - **§10 依據索引**：把本文引用的每一份檔案與章節列表，便於逐項複核。
  - 特別登錄 **T-8**：`saas/prd.html` §10 的 EW-5「Composite risk score」名稱與 GPA 走勢輸入，
    易與 `AI-ROADMAP.md` 紅線及 `AI-ETHICS.md` §4 代理變數衝突；建議改名為可列舉門檻規則、
    公開權重與申訴路徑，或排除 GPA 趨勢輸入。

### Changed ｜調整

- `COMMERCIAL.md` §4：不再寫死「原型已達 v1.7.0」，改指向 `CHANGELOG.md`；
  D 組由「P1 · 未做」改為「部分（D1／D2／D3 已關閉，殘留 D4 與細粒度 PII 稽核、DPIA／資料分級文件）」；
  SLA 與運維補上 v1.14.0 備份還原已落地、仍缺監控告警／還原演練／事故 runbook。
- 根 `README.md`：版本 v1.17.0、檔案表加入 `SAAS-PAIN-POINTS.md`、新增開頭導讀
  （區分版本編年史／現況／提案／原型／缺口）、Readiness gate 的 D 組用語統一、
  Changelog 摘要補 v1.17.0。
- `GAP-ANALYSIS.md`：標題 v1.17.0、頂部導讀（本文件為工程缺口權威來源、
  較早版本註記不代表現況）、D4 段落補狀態對照、建議實施順序表改為
  「D 組主體已關閉；殘留 D4 與細粒度 PII 稽核」。
- `saas/index.html` §6.4：`v1.4.0, 115 unit tests + 183 smoke checks` 更新為
  `v1.17.0, 241 collected (240 passed, 1 skipped) + 247 smoke checks`，
  並加註「數字為快照，現況以 CHANGELOG.md 與 CI 為準」；頁腳 v1.0 → v1.1。
- `saas/monthly-report.html`：頁首加 **Historical snapshot** 註記（保留 v1.3.0／105／183
  歷史數字不改，標明僅代表報告區間）；§5 Phase 3 加 **Superseded** 註記，
  明確綜合風險評分、退學風險預測、跨校對標在現行 AI 治理下不得作為實作項目；
  頁腳 v1.0 → v1.1。
- `saas/plan.html` §3.2：加 **Cost-precision note**，說明 `¥0.45M/yr` 與
  `≈ ¥0.5M per year` 是同一 ¥5.0M 三年 TCO 模型的不同精度、同帶 ±20% 估算免責；
  頁腳 v1.2 → v1.3。
- `leave-system/README.md`：標題 v1.17.0、頂部導讀串連 `GAP-ANALYSIS.md`／
  `SAAS-PAIN-POINTS.md`／`AI-ROADMAP.md`／`AI-ETHICS.md`／`CHANGELOG.md`；
  第 2 點安全項目改為「v1.11.0 掃毒通道已落地、引擎本體仍須部署環境安裝」；
  第 5 點「D 組三項全部關閉」改為「D1／D2／D3 已關閉，D4 與細粒度 PII 稽核仍開放」；
  第 6 點補 v1.17.0 痛點登錄。
- `leave-system/utils.py`：`APP_VERSION` 1.16.0 → 1.17.0。

### Governance ｜治理邊界

- **歷史報告只加註、不改數**：月報是具日期的快照，改數字會讓可追溯性失效；
  現況文件（README、COMMERCIAL、提案首頁）才更新數字。
- **衝突時以治理文件為準**：未來功能清單與 `AI-ROADMAP.md` 紅線、
  `AI-ETHICS.md` 權利／代理變數衝突時，保留歷史原文並標 `Superseded`，
  不逕行刪除，也不當作交付承諾。
- **缺口狀態唯一來源為 `GAP-ANALYSIS.md`**：`COMMERCIAL.md` §4 與根 README 的
  Readiness gate 只做摘要並回連；避免再次出現「未做」與「全數關閉」並存。
- 本版不新增估算數字、不把規劃估算改寫成實測、不把 Phase 2／3 提案功能寫成已交付。

### Tests ｜測試

- 本版為純文件改版，**未新增、未修改任何測試案例、CLI、路由或資料庫結構**；
  `APP_VERSION` 變更後重跑全量回歸以確認頁腳與 `/healthz` 版本斷言仍然一致。
- pytest 全量 **240 passed、1 skipped**；`smoke_test.py` **247 項全過**；
  `compileall`、`git diff --check`、HTML 標籤平衡、相對連結、繁簡與版本一致性檢查皆通過。

## [1.16.0] — 2026-11-05

**文件型改版：補上 v1.15.0 缺少的 AI 倫理層。**
上一版把「未來 AI 功能」升級為治理路線，但那套文件主要回答「**能不能上線**」——
紅線、能力閘門、評估與熔斷。它沒有正面回答「**該不該這樣做**」：學生能不能不說理由地拒絕、
建議會不會在實務上變成決定、誰必須為結果負責、出事後學生能不能回到原狀。本版補齊。

> **合規不等於倫理。** DPIA 簽核、去識別化與稽核軌跡齊備，只代表「可以合法地做」；
> 不代表學生覺得被公平對待。**同意也不是萬用授權**——學生勾選同意，不能正當化原本就該禁止的用途。

> **仍然不是 AI 功能上線。** 原型依舊沒有 AI／LLM 執行路徑、模型 API 呼叫、第三方依賴、
> 資料表遷移或個資外送；所有請假結果仍由人依確定性規則決定。

### Added ｜新增

- **[`AI-ETHICS.md`](AI-ETHICS.md)**：獨立的倫理框架與驗收標準，內容包含
  - **與路線圖的分工**（能不能上線 vs. 該不該做），以及「合規 ≠ 倫理」的三個教育場景特殊性：
    權力不對等、資料不可逆、程序即受教權；承接 `assignment/content.md` 既有的
    surveillance／automation bias／assisted route 判斷；
  - **七項正面義務**：人的能動性、比例性、不傷害、公平與包容、透明與可解釋、
    私隱與目的限制、問責與可補救；
  - **四種即使在模型準確時仍會發生的傷害**（分配／代表性／尊嚴／程序）與
    **標籤回饋迴路**（標記 → 導師預期 → 更嚴 → 更多標記，流程自己製造證據）；
  - **當事人與審批人權利清單**：知情、無痕免理由拒絕、不受自動決定、查閱、更正／刪除、
    解釋、獨立申訴、不受差別對待；並明令不得以「建議採納率」考核審批人；
  - **公平性**：代理變數盤點（假別、院系、課表密度、語言、提交時間、協助通道等）、
    「拿掉敏感屬性不等於公平」、分群審查不得以平均掩蓋惡化、小群組再識別抑制；
  - **五類對象的分層解釋**（學生／審批人／稽核者／倫理審查／工程），引用失效即 `abstain=true`；
  - **人因與介面倫理**：建議不得長得像決定、避免錨定、不得用積壓換曝光、
    不得施壓學生補寫敏感事由、抽審取代 KPI；
  - **資料生命週期**：目的綑綁、原始輸入只存雜湊、TTL、分表刪除、供應商退出刪除證明、
    不得訓練；並勾稽 `backup.py`——未來新增 AI 資料表必須同步納入備份、驗證與還原演練；
  - **問責矩陣**（R／A／C／I）：「模型說的」不是免責理由、供應商不得參與驗收、
    含學生代表與獨立成員的倫理審查小組有**否決權**，可無須技術替代方案即否決升級；
  - **H0–H3 倫理審查關卡**、事故分級（輕／中／重）與**復權**定義
    （放回「若無此事件應有」的狀態，舉證責任在系統方，不得要求學生自行舉證）；
  - **§11 上線前倫理驗收檢核表**：18 條可勾選項目，每條都要有可查證據與勾選者／日期，
    任一項未勾選即 No-Go。

### Changed ｜調整

- `AI-ROADMAP.md`：狀態改為 v1.16.0 並說明兩份文件分工；§1 新增「從紅線到倫理義務」；
  §5.1 必備文件表加入 `AI-ETHICS.md`；新增 **§5.4 倫理審查是獨立的一道閘門**，
  並把「學生拒絕 AI 被記錄／差別對待，或申訴與復權管道失效」補為熔斷情境；
  §6 銜接順序插入與 H0 並行的倫理審查關卡；§7 交付邊界更新。
- `saas/plan.html`：§5 導言與頁腳加入倫理專章連結；Go / No-Go 表新增 **Ethics & rights** 一列；
  新增 **§5.2 AI ethics, rights & accountability**（權力不對等／資料不可逆／程序即受教權三卡、
  權利承諾表、倫理否決與復權說明）；頁腳 v1.1 → v1.2。
- 根 `README.md`：版本、Future intelligence 章節新增倫理段落、檔案表加入 `AI-ETHICS.md`、
  Changelog 摘要；`leave-system/README.md`：標題、智能化章節補倫理與維運勾稽、
  上生產前第 6 點改為須通過倫理檢核表；`GAP-ANALYSIS.md`：標題、頂部 v1.16.0 倫理更新與盤點版本。
- `leave-system/utils.py`：`APP_VERSION` 1.15.0 → 1.16.0。

### Governance ｜治理邊界

- **DPIA 不能取代倫理審查**：前者回答「是否合法」，後者回答「是否該做」，兩道都是獨立閘門。
- **拒絕必須無痕**：免理由、不降速、不影響結果，且拒絕事件本身不得進入分析。
- **同意不是萬用授權**：個資外送、自動決定、個人風險分、拿學生資料訓練模型仍屬禁止。
- **復權是可驗收的義務**，不是善意：撤銷不利紀錄、重開期限、必要時提供書面說明；
  本版不杜撰通報時限、錯誤率或最小群組規模等數值，一律留待 DPO 與相關單位核定。

### Tests ｜測試

- 本版為純文件改版，**未新增、未修改任何測試案例、CLI、路由或資料庫結構**；
  `APP_VERSION` 變更後重跑全量回歸以確認頁腳與 `/healthz` 版本斷言仍然一致。
- pytest 全量 **240 passed、1 skipped**；`smoke_test.py` **247 項全過**；
  `compileall`、`git diff --check`、HTML 標籤平衡、相對連結與繁簡檢查皆通過。

## [1.15.0] — 2026-11-05

**文件型改版：把「未來 AI 功能」從許願清單，改成有前置條件、離場條件與熔斷機制的治理路線。**
先前 `saas/plan.html` 只列了幾個 Phase 3／P4 的 AI 功能名稱，`assignment/` 雖有「MVP 刻意不做 AI triage」
的判斷，卻沒有一份能讓工程、教務與資料保護負責人共同審查的藍圖。本版補上這份藍圖，並把原本容易被誤讀為
「自動決策」的表述一併修正。

> **這不是 AI 功能上線。** 原型依舊沒有 AI／LLM 執行路徑、沒有模型 API 呼叫、沒有新增第三方依賴，
> 沒有新增資料表或遷移，也沒有把學生個資傳出本機。所有審批、額度、權限、受影響課程與稽核仍由確定性規則處理。

### Added ｜新增

- **[`AI-ROADMAP.md`](AI-ROADMAP.md)**：獨立的智能化治理路線，內容包含
  - 核心判斷「**規則決定事實，AI 只提出建議，人作最終決定，稽核記錄全部過程**」與決策／建議／覆核三層架構；
  - 七條紅線（不自動核准駁回、不放寬 `role_scope()`、不外送原始事由與附件、不自由生成政策、
    不拿學生資料訓練、不做隱性個人評分、治理未完成不上生產）；
  - 盤點既有結構化帳本（`leave_requests`／`approvals`／`audit_logs`／`timetable`／`terms` 等）與
    高敏感欄位，並列出仍缺的工程前置（政策版本、去識別化唯讀視圖、golden set、唯讀副本、事件契約等）；
  - **`AI adapter` 技術契約**：無狀態、唯讀、可降級，建議物件須記錄 `policy_version`／`model_version`／
    `prompt_version`／`input_hash`／`output_schema_version`／`abstain`／`expires_at`，輸出只能是 allowlist 列舉值；
  - **H0–H3 能力成熟度**：H0 可信地基 → H1 不需 LLM 的規則式智慧 → H2 shadow mode／審批人試點／學生選用 →
    H3 唯讀副本上的匯總洞察，每階段都有明確離場條件，未過閘門就停留在前一階段；
  - 上線前必備文件（ADR、model card、data card、DPIA、evaluation report、runbook）、監控維度、六項熔斷條件，
    以及與 A1／E1／E2／D4 的銜接順序；
  - 明確不做的項目（全自動審批、隱性學生風險分、以健康資料排序學生、跨校聯合訓練等）。

### Changed ｜調整

- `saas/plan.html`：Phase 3 改標「逐項通過上線閘門」；`Composite risk scoring`／`Predictive risk scoring`／
  `AI reason triage & auto-routing` 改為匯總洞察與**僅建議、路由仍由人決定**；對話式助理只給核定政策、
  受影響課程與送件指引；異常偵測明確「永不改寫既有結果」。治理原則加入 prompt／policy 版本、拒答狀態與
  「不重部署即可回到確定性規則」的特徵開關。
- `saas/plan.html` 新增 **§5.1 From feature list to delivery gates**：H0–H3 卡片、Go / No-Go 閘門表與熔斷說明；
  另加一段釐清與 PRD §10 既有 **EW-1～EW-5 確定性預警規則**的邊界。頁腳版本 v1.0 → v1.1。
- 根 `README.md`：新增 **Future intelligence** 章節與 `AI-ROADMAP.md` 檔案列，Changelog 摘要與原型版本同步；
  表格標頭由 `Folder` 改為 `Path`（現在列的是檔案，不只是資料夾）。
- `leave-system/README.md`：新增「未來智能化（v1.15.0 規劃，非本版功能）」章節，
  「上生產前還要補」增加第 6 點，列出模型功能上線前必備的 A1／E1／E2／D4／H0 前置。
- `GAP-ANALYSIS.md`：標題與盤點版本改為 v1.15.0，頂部加路線更新說明；**E 組仍剩 E1／E2**，
  A1／E1／E2／D4 屬 H0 之前的工程前置，不是 AI 功能本身。
- `leave-system/utils.py`：`APP_VERSION` 1.14.0 → 1.15.0（頁腳與 `/healthz` 由此帶入）。

### Governance ｜治理邊界

- **AI 只能輔助、不得決定請假結果**：任何自動決策、未授權個資流、無法查證的引用、未登錄模型版本、
  顯著分群傷害或降級失效，立即停用 AI 功能並回到確定性規則，稽核軌跡保留。
- **EW-1～EW-5 不是 AI 評分**：既有 PRD 預警規則是透明、門檻式、人工開案跟進的確定性規則；
  本路線不新增模型推導的個人風險分，匯總洞察亦不得轉為懲戒／獎助／簽證／紀律名單。
- 數值門檻（錯誤率、SLA、偏差容忍）由教務處、學生事務處、資訊科技處與資料保護負責人在試點前共同核定，
  **本版不預設、也不杜撰任何效能數字**。
- `backup.py`（v1.14.0）的可驗證快照是可重現評估資料集的地基，但不是資料治理的替代品。

### Tests ｜測試

- 本版為純文件改版，**未新增、未修改任何測試案例、CLI、路由或資料庫結構**；
  `APP_VERSION` 變更後重跑全量回歸以確認頁腳與 `/healthz` 版本斷言仍然一致。
- pytest 全量 **240 passed、1 skipped**（Windows 無符號連結權限時略過該案）；
  `smoke_test.py` **247 項全過**；`compileall` 與 `git diff --check` 通過。

## [1.14.0] — 2026-11-05

維運保命一刀：把 `GAP-ANALYSIS.md` 的 **E3（沒有備份／還原工具）** 從「未做」
推進到「已就緒」。這不是直接複製一個正在寫入的 SQLite 檔，而是完整的
「線上快照 → 雜湊驗證 → 停止服務 → 可回退還原」流程；資料庫與附件可一起備份，
也可只備份資料庫而不動現有附件。

> 還原只提供 CLI，且必須明確加 `--yes`。每次還原都保留
> `restore-rollbacks/pre-restore-*` 還原前副本；安裝後檢查或檔案作業失敗時，
> 會嘗試把原資料庫與附件補償回去。環境變數、SMTP 密碼、Flask secret 不進備份包。

### Added ｜新增

- **SQLite 在線備份**（`backup.py`）：以 Python SQLite `Connection.backup()` 建立一致快照，
  複製可選的 `uploads/` 附件，產生 `manifest.json`（格式版本、應用版本、UTC 時間、
  每個檔案的大小與 SHA-256）。預設輸出到資料庫同級的 `backups/leave-backup-*`。
- **三個維運命令**：
  - `flask backup [--output-dir DIR] [--no-uploads]`：建立完整或資料庫專用備份；
  - `flask verify-backup <bundle>`：驗證 manifest、檔案清單、大小、SHA-256、
    SQLite `integrity_check` 與核心資料表；
  - `flask restore-backup <bundle> --yes [--db-only]`：停止應用後還原，並保留還原前副本。
- **還原前副本與失敗補償**：保留原資料庫、`-wal`／`-shm` sidecar 與將被替換的附件；
  安裝後再次檢查資料庫。還原失敗時嘗試回復原狀，且保留 pre-restore 目錄供人工介入。
- **維運文件**：README 補上備份、驗證、還原、回退與定期還原演練流程，明確標示備份包含個資、
  不得提交 Git，也不包含部署密鑰與環境設定。

### Security & Safety ｜安全與防呆

- 完整備份拒絕把輸出目錄設在附件目錄內，避免暫存備份被再次納入而遞迴複製。
- manifest 只接受安全的 POSIX 相對路徑；拒絕絕對路徑、`..` 路徑穿越、反斜線、
  重複項目、未列出或多餘的檔案，以及備份包中的符號連結。
- 附件備份拒絕符號連結，避免把目錄外檔案捲入含個資的備份包。
- 還原資料庫時清除舊 `-wal`／`-shm`，避免舊 sidecar 污染新快照。
- **資料庫專用備份或 `--db-only` 還原不清空、不替換現有附件目錄**。
- 高風險還原沒有 Web 路由；CLI 未加 `--yes` 會在修改任何資料前拒絕執行。
- `.gitignore` 納入預設備份與還原前副本目錄，降低個資誤入版本控制的機會。

### Tests ｜測試

- 新增 `tests/test_v24.py`（16 案）：在線快照與附件清單、資料庫專用備份、輸出目錄遞迴防護、資料庫與附件篡改、
  非 SQLite、缺少核心資料表、路徑穿越、未列出檔案、符號連結、完整 round-trip、
  pre-restore 副本、sidecar 清理、DB-only 附件保留、安裝後故障的資料庫＋附件回退，
  以及 CLI backup／verify／restore `--yes` 防呆。
- pytest 全量 **240 passed、1 skipped**（Windows 無符號連結權限時略過該案）；
  `smoke_test.py` **247 項全過**；`compileall` 通過。

## [1.13.0] — 2026-11-04

可用性與正確性一刀。把 `GAP-ANALYSIS.md` 的 **E4（清單不能搜尋、不能按日期區間
篩選）** 從「未做」推進到「已就緒」，並順手關掉 **C4** 剩下的那一半：核准意見
過去只存在資料庫與詳情頁，學生收到的通知一句話都沒有。另外修掉三個實際會咬人
的正確性缺口——同檔名附件的授權只看第一筆、`?term=` 亂填會靜默變成「全部歷史」、
附件銷毀交易失敗會留下指向空檔案的懸空連結。

> 搜尋的設計邊界：關鍵字一律參數化（`LIKE ? ESCAPE '!'`），`%`／`_` 當字面值，
> 不讓「搜 `%`」退化成全表列舉；可搜欄名由程式碼寫死，使用者無法控制 SQL 片段。
> 搜尋只會**收窄** `role_scope()`，不會把導師變成全系統管理員。

### Added ｜新增

- **清單搜尋與日期區間**（E4）：`/my`、`/approvals`（待我審批／全部假單）、
  `/stats`、`/export` 共用一組篩選參數 `q`／`date_from`／`date_to`。
  - 新模組層函式（`utils.py`）：`parse_list_filters()`（去空白、長度上限
    `MAX_SEARCH_Q_LEN=80`、只收 `YYYY-MM-DD`、起訖顛倒自動對調）、
    `like_keyword()`（跳脫 `%`／`_`／`!`）、`search_conditions()`（產生條件與參數）。
  - 日期語意採「請假區間與查詢區間有交集」，跨月長假不會被區間查詢漏掉。
  - 模板：三張列表頁加搜尋列（關鍵字＋起訖＋清除），切換狀態／分頁／匯出
    都會帶著現有條件走，不會一按就 reset。
- **統計頁與 CSV 也吃同一組篩選**：`/stats` 依學生彙總只搜學生身分欄位
  （姓名／學號／班級／院系），避免「用事由搜到學生、卻顯示該生全部假單」
  的誤導性結果；`/export` 接受 `q`／日期／`status`／`term`。
- **匯出稽核記錄篩選維度**：`audit_logs` 只記「用了哪些篩選」
  （`篩選：q,date_from`），不把關鍵字本身抄進日誌——關鍵字很可能就是姓名。

### Fixed ｜修正

- **C4 核准意見與中繼進度沒通知學生**：第一級核准只通知下一級審批人，
  學生要自己點進詳情頁才知道進度；終態核准通知也不含審批意見。現在
  第一級核准會通知「已通過第 N 級審批，現轉院系複核」，終態通知附上
  「審批意見：…」；中繼通知刻意不用「已核准」字樣，避免與終態混淆。
- **同檔名附件授權只看第一筆**：`/uploads/<filename>` 原本 `one=True` 取一筆
  就判權限。若同一檔名被多張假單引用（舊庫回填、匯入資料），第一筆不屬於
  目前使用者時，合法使用者反而被擋。改為逐筆套用 `can_view_request()`
  （含代理人與曾審批過的人），任一筆可見即放行——檔案內容本來就是同一份。
- **`?term=` 亂填靜默顯示全部歷史**：`term=999` 這種不存在的學期 id 原本
  落到 `term=None`，看起來選了學期、數字卻混進跨學期資料。新增
  `resolve_term_filter()`：`0` 才是全部歷史，其餘無效值一律回落目前學期。
- **附件銷毀交易失敗留下懸空連結**：檔案已搬到備份區、DB 交易卻失敗時，
  `attachment` 仍指向一個不在 `uploads/` 的檔名。現在補償搬回原處並標記
  `update_failed`，且單筆失敗不再中斷整批清理。

### Changed ｜變更

- **待辦清單計數與列表共用條件**：抽出 `todo_filter()`，`count_todo()` 與
  `todo_requests()` 用同一份 WHERE——否則搜尋後會出現「列表 3 筆、共 42 筆」
  的對不上。
- 空狀態文案由「沒有需要處理的假單」改為「沒有符合篩選條件的假單」，
  避免使用者以為真的沒事要審。

### Tests ｜測試

- 新增 `tests/test_v23.py`（12 案）：篩選參數正規化與日期對調、`LIKE` 萬用字元
  跳脫、`/my` 關鍵字與區間、`/approvals` 範圍隔離不被搜尋放寬、計數與列表一致、
  `term` 回落、`/stats` 與 `/export` 篩選與稽核標記、兩級核准通知內容、
  同檔名附件逐筆授權、銷毀交易失敗的檔案回滾。
- `tests/test_v21.py`、`tests/test_v22.py` 版本斷言 → 1.13.0。
- pytest 全量 **225 綠**；`smoke_test.py` **247 項全過**。

## [1.12.0] — 2026-11-04

營運自助第一刀：把 `GAP-ANALYSIS.md` 的 **B1（忘記密碼只能找管理員）** 與
**B2（帳號建立時不驗證 Email）** 從「未做」推進到「已就緒」。使用者忘記密碼時
可自助透過 Email 一次性連結重設，管理員不再被密碼救援淹沒；同時建立 Email
驗證基礎（`email_verified` 標記），確保重設信不會發進死信箱。郵件通道採組態
門控（與 v1.8.0 SSO、v1.11.0 掃毒同款模式）：未配置 SMTP 時通道關閉、系統
照常運行，行為與 v1.11.0 完全一致。

> 安全設計：DB 只存 token 的 SHA-256 雜湊（洩庫不可重放）；`/forgot` 對已登記
> 與未登記的 Email 一律回同一句泛用訊息（帳號枚舉防護）；兌換守衛
> `used_at IS NULL` 與寫入新密碼同交易（併發雙開連結只有一方成功）；同一帳號
> 一小時內的重設申請有頻率上限（防郵件轟炸）；重設成功即視為 Email 已驗證，
> 並刷新 `pwd_changed_at` 使所有舊 session 立即失效。

### Added ｜新增

- **忘記密碼自助重設**（`/forgot` → `/reset/<token>`）：`forgot_password`、
  `reset_password` 路由與模板；token 時效 `LEAVE_RESET_TOKEN_MINUTES`
  （預設 30 分鐘）、連結僅能使用一次；重設成功導回登入頁。
- **頻率限制**：同一帳號一小時內的重設信申請上限 `LEAVE_RESET_MAX_PER_HOUR`
  （預設 5 次），超額靜默壓下（對外仍是同一句泛用訊息）。
- **Email 驗證**（B2）：`users.email_verified` 欄位（舊庫自動遷移，預設 0）；
  管理端新增含 Email 的帳號且 SMTP 已配置時自動寄驗證信；`/verify/<token>`
  一次性連結兌換後轉 1 並留稽核。
- **`password_resets` 表**：`token_hash`（UNIQUE）、`purpose`（`reset`／
  `verify`）、`expires_at`、`used_at`；舊庫由 `apply_migrations()` 冪等補表。
- **稽核動作標籤**：`AUDIT_ACTION_LABEL` 補 `forgot_password`（申請重設密碼）、
  `verify_email`（驗證 Email）。

### Changed ｜變更

- **登入頁補上 flash 訊息區**：`login.html` 為獨立頁面、未繼承 `base.html`，
  過去登入失敗、限流、SSO 未啟用、重設連結失效等導向登入頁的提示全都顯示
  不出來——本版補上與 `base.html` 同款樣式的訊息區塊（既有 UX 缺陷，隨本輪
  測試發現一併修正）。
- **郵件佇列支援自訂主旨**：`_queue_email()` 改為三元素 `(to, subject, body)`，
  重設信、驗證信分別使用「重設密碼」「驗證 Email」主旨，不再一律「系統通知」。
- 登入頁新增「忘記密碼？」連結。

### Env ｜環境變數

- `LEAVE_RESET_TOKEN_MINUTES`：重設連結時效（分鐘，預設 30）。
- `LEAVE_RESET_MAX_PER_HOUR`：同一帳號每小時重設申請上限（預設 5）。
- `LEAVE_BASE_URL`：郵件連結的對外基底網址（預設 `http://localhost:5000`；
  請求週期內自動取自 `request.url_root`，此變數供非請求場景使用）。

### Tests ｜測試

- 新增 `tests/test_v22.py`（11 案）：帳號枚舉防護、SMTP 未配置通道關閉、
  完整重設流程（舊密碼失效／`email_verified` 轉 1／token 重放被擋／稽核留痕）、
  弱密碼與同密碼拒絕、token 過期、頻率限制、驗證信流程、稽核標籤。
- `smoke_test.py` 補 11 條 B1/B2 冒煙檢查（236 → 247），含 CSRF 關閉路徑下的
  完整鏈路。
- `tests/test_v21.py` 版本斷言 1.11.0 → 1.12.0。pytest 全量 213 綠。

## [1.11.0] — 2026-11-03

個資治理第三刀：把 `GAP-ANALYSIS.md` 的 **D2（附件只驗格式、不驗惡意內容）**
從「未做」推進到「已就緒」——上傳附件先落臨時檔過掃毒引擎，乾淨才移入 `uploads/`；
感染檔自始不進入附件區、不寫假單、並留 `av_block` 稽核軌跡。掃毒通道採組態門控
（與 v1.8.0 SSO 同款模式）：未配置 `LEAVE_AV_CMD` 時通道關閉、系統照常運行，
配置 ClamAV（`clamdscan --no-summary {file}`）或任何退出碼合約為 0=乾淨／1=感染
的掃描命令後即啟用。

> ⚠️ 界限說明：本版補的是「上傳時掃毒＋存量重掃」通道與攔截機制；隨附的掃毒引擎
> （ClamAV 等）須由部署環境安裝，本地原型不捆綁。掃描器故障時的放行策略由
> `LEAVE_AV_FAIL_POLICY` 控制（預設 `reject` fail-closed，可設 `allow` fail-open）。
> 路線圖 P0 **A1（資料庫升級 SQLite→PostgreSQL）** 仍因需外部基礎設施暫緩。

### Added ｜新增

- **上傳時掃毒**（`app.py` 的 `scan_file_for_malware()` + 上傳路由接線）：上傳檔先存
  系統臨時檔，掃毒乾淨才 `shutil.move` 進 `uploads/`——感染檔不落盤、不寫假單，
  並寫一筆 `av_block` 稽核（`AUDIT_ACTION_LABEL` 同步補標籤）。命令模板
  `LEAVE_AV_CMD`（`{file}` 佔位符）、逾時 `LEAVE_AV_TIMEOUT`（預設 30 秒）、
  故障策略 `LEAVE_AV_FAIL_POLICY`（`reject`／`allow`）。
- **存量重掃**：`flask av-scan [--no-quarantine]` CLI 遍歷 `uploads/` 既有附件，
  感染檔隔離到 `uploads/quarantine/`、清空對應假單 `attachment` 欄並留稽核；
  供病毒庫更新後定期補掃。
- **稽核動作標籤**：`AUDIT_ACTION_LABEL` 補 `av_block`（附件掃毒攔截），
  後台稽核頁動作篩選下拉自動收錄。

### Tests ｜測試

- 新增 `tests/test_v21.py`（8 項）：版本號、通道關閉時行為不變、感染檔拒收
  （不落盤＋不寫假單＋留稽核）、乾淨檔正常收件、掃描器故障策略 reject／allow
  兩態、稽核標籤註冊、`flask av-scan` 隔離感染檔並清空欄位。
- 單元測試 196 → 203；冒煙測試維持 236。

## [1.10.0] — 2026-11-03

個資治理第二刀：把 `GAP-ANALYSIS.md` 的 **D1（附件永遠留著，沒有保留期與銷毀）**
從「未做」推進到「已就緒」——終態假單的證明附件（病假證明等健康個資）超過留存期後，
會先備份再銷毀、清空 `attachment` 欄並留 `purge_attachment` 稽核軌跡。這是 PIPL 留存最小化
的具體落地：假單結案後證明檔不該無限期躺在活動上傳區。

> ⚠️ 界限說明：本版補的是「留存期＋自動銷毀」機制，並保留可恢復副本（先備份再銷毀）。
> D 組剩 **D2（附件掃毒）** 待補；路線圖上的 P0 **A1（資料庫升級 SQLite→PostgreSQL／MySQL）**
> 仍因需 Postgres／Redis 等外部基礎設施而暫緩，本地原型環境無法完整演練，故維持 SQLite。

### Added ｜新增

- **附件留存期與銷毀**（`app.py` 的 `purge_expired_attachments()` + `/admin/cron/purge-attachments`
  + `flask purge-attachments` CLI）：掃描「有附件、狀態為終態（approved／rejected／withdrawn）、
  且 `updated_at` 超過留存期」的假單；先將檔案從 `uploads/` 搬至備份區 `attachments_purged/`
  （先備份再銷毀），清空 `attachment` 欄切斷連結，並寫一筆 `purge_attachment` 稽核。
  留存天數由 `LEAVE_ATTACHMENT_RETENTION_DAYS`（預設 365）控制，備份區可由
  `LEAVE_ATTACHMENT_BACKUP_DIR` 指定；cron 路由與 escalate 同源：設 `LEAVE_CRON_TOKEN` 時以
  token 鑑權（外部定時器），否則需管理員 session；支援 `dry_run` 預覽。
- **稽核動作標籤**：`AUDIT_ACTION_LABEL` 補 `purge_attachment`（銷毀逾期附件），
  後台稽核頁動作篩選下拉自動收錄。

### Tests ｜測試

- 新增 `tests/test_v20.py`（6 項）：版本號、終態逾期附件被銷毀（搬離＋清空欄＋留稽核）、
  pending 附件不動、留存期邊界（未超期不銷毀）、`dry_run` 不寫庫不留稽核、稽核標籤正確。
- 單元測試 191 → 196；冒煙測試維持 236。

## [1.9.0] — 2026-11-03

個資治理（PIPL／個人資料保護法）第一刀：把 `GAP-ANALYSIS.md` 的 **D3（匯出與敏感檢視沒有被稽核）**
從「未做」推進到「已就緒」——跨範圍讀取個資的動作現在都會留稽核軌跡。這是大學採購合規審查
必然會翻的一頁：誰在什麼時候匯出了全系資料，必須追得到。

> ⚠️ 界限說明：本版補的是「稽核留痕」這一層。D 組其餘項目（D1 附件留存期與銷毀、D2 附件掃毒）
> 仍待補；其中 D1 的留存最小化直接影響 PIPL 合規，是下一個應優先關閉的缺口。
> 另：路線圖上的下一個 P0 **A1（資料庫升級 SQLite→PostgreSQL／MySQL）** 因需要外部基礎設施
> （Postgres、Redis），本地原型環境無法完整演練，故本版不貿然全量遷移；先從無外部依賴、對採購
> 合規價值最高的 D3 著手。

### Added ｜新增

- **PII 讀取稽核**（`app.py` 的 `stats()` / `export_csv()` / `admin_users()` 三處）：
  統計頁、CSV 匯出、帳號清單這類跨範圍讀取學生姓名／學號／院系／email 等個資的動作，
  每次都寫入 `audit_logs`（動作分別為 `view_pii` 與 `export`），誰在何時看過／匯出了
  全範圍個資可追溯到（沿用既有 `log_action` 基礎設施，無新依賴）。
- **稽核動作標籤**：`AUDIT_ACTION_LABEL` 補 `export`（匯出資料）、`view_pii`（檢視個資），
  後台稽核頁的動作篩選下拉自動收錄，標籤顯示為中文。

### Tests ｜測試

- 新增 `tests/test_v19.py`（5 項）：版本號、`/stats` 與 `/admin/users` 觸發 `view_pii` 稽核、
  `/export` 觸發 `export` 稽核、稽核頁篩選標籤正確。
- 單元測試 187 → 191；冒煙測試維持 236。

## [1.8.0] — 2026-11-03

單一登入（SSO / OIDC，A2）版：把 `GAP-ANALYSIS.md` 的 P0 **A2（沒有 SSO / 外部身分整合）**
從「未做」推進到「通道已就緒」——標準 OIDC 授權碼流程已接好，本地帳密登入保留為災難備援。
這是大學採購前必然會問的第一題，本版讓 SAAS 具備「可對接貴校身分系統」的基本盤。

> ⚠️ 界限說明：本版交付的是**接線通道**，不是「已完成 SSO 對接」。真實 IdP 的連線參數
> （issuer、client_id、重定向 URI、scope）與**使用者／角色對映規則**屬於各校部署設定，
> 本倉不內含任何一家學校的憑證或假設，留給校方在部署時填入（見 `leave-system/README.md`
> 「單一登入（SSO）」一節）。生產環境還應補：ID-token 簽章驗證、nonce 重放防護、
> 群組／角色聲明到本地角色的正式對映。這些標註在程式碼與 README 裡，待校方對接時一併補齊。

### Added ｜新增

- **`leave-system/sso.py`**（新模組）：標準 OIDC 授權碼流程（authorize → code → token →
  userinfo），**全部由組態驅動，不引入任何第三方依賴**（網路呼叫只用標準函式庫 `urllib`）。
  - `sso_configured()`：四個必要端點／參數齊全才算啟用；未啟用時登入頁不顯示 SSO 按鈕、
    `/login/sso` 直接導回登入並閃錯。
  - `authorize_url(state)`：組出跳轉到 IdP 的授權網址。
  - `resolve_user(claims)`：claims → 本地使用者，優先序為
    ① `external_id` → ② username claim → ③ email 自動連結（可關） → ④ 自動開通
    （僅 `SSO_PROVISION=1` 時建立新帳號，且給隨機強雜湊使其只能走 SSO）。
  - 網路呼叫隔成 `_http_post_json` / `_http_get_json` 兩個 seam，便於單測以 monkeypatch 替換，
    不需真實 IdP 即可完整覆蓋。
- **登入頁 SSO 入口**（`templates/login.html` + `static/css/style.css`）：啟用後出現
  「使用學校帳號登入」按鈕（分隔線樣式）。
- **路由**：`/login/sso`（生成 state 存入 session 後跳轉 IdP）與 `/callback`（state 校驗 →
  code 兌換 → userinfo → `resolve_user` → 建立 session → 導向儀表板；任一環節失敗退回本地登入）。
- **`users.external_id` 欄位**（`schema.sql` + `db.py` 遷移）：SSO 外部身分對映，本地帳號為 NULL；
  舊庫透過冪等 `ALTER TABLE ADD COLUMN` 自動補齄。
- **測試**：`tests/test_v18.py`（19 項），覆蓋組態門控、授權碼流程、身分對映優先序、
  自動開通與災難備援；`smoke_test.py` 新增 5 項 SSO 全鏈路檢查（離線 stub）。

### Changed ｜變更

- `APP_VERSION` 1.7.0 → 1.8.0；根 README、`leave-system/README.md`、`COMMERCIAL.md`、
  `GAP-ANALYSIS.md` 同步。
- **本地帳密登入保留為災難備援**：SSO 掛掉時管理員仍能以帳密進系統；`_establish_session()`
  抽出為登入與 SSO 回呼共用，登入成功路徑改用它（防 session fixation + 記錄 `auth_at`）。

### Security ｜安全

- `/callback` 做 state 校驗防 CSRF／授權碼注入；網路錯誤與身分對應失敗一律退回本地登入並閃錯，
  不暴露任何錯誤細節。

---

## [1.7.0] — 2026-11-02

課表真實化版：把 `GAP-ANALYSIS.md` 裡**最大也最致命的那個 P0 —— C1（課表真實化）**
關掉。在此之前，`DEMO_TIMETABLE` 被複製給每一位學生，「依課表算出受影響課程」這個
賣點功能其實是空殼：任何人請假看到的都是同一份課。本版讓課表變成**逐生、可匯入、
可編輯、可統計覆蓋率**的真實資料入口，並把「還有幾個人的課表是假的」變成管理頁上看
得見的數字。

> ⚠️ 界限說明：本版交付的是**匯入通道**，不是校方資料源對接。真實課表仍須由學校
> 從 SIS／LMS 匯出 CSV 後匯入，或後續另行對接 API。在匯入真實課表之前，系統仍以
> `source='demo'` 的示範課表運作，並在頁面上明確警示。

### Added ｜新增

- **`leave-system/timetable_import.py`**（新模組，對標既有的 `calendar_import.py`）：
  - `parse_timetable_csv(text)`——純函式，寬鬆解析：接受中英／簡繁列名別名
    （`student_id`／`學號`／`学号`、`course_code`／`課程代碼`／`课程代码` …）、
    `#` 註解行、可省略表頭（退回位置對應）、含逗號的教室名（`"Rm 102, A棟"`）、
    多餘空白行。單列錯誤**不中止整批**，逐列回報行號與原因。上限
    `MAX_IMPORT_ROWS = 5000`，避免誤丟整個教務處資料庫。
  - `apply_timetable(parsed, mode=…)`——寫庫：
    - `replace`（整份匯出適用）：**只清空檔案中出現過的學生**的舊課表再寫入，
      不會動到其他學生。
    - `merge`（增量補課適用）：依唯一鍵冪等 UPSERT，同一份檔案重複匯入不會長出重複課。
    - 學號查無此人只略過並回報，不讓整批失敗。
  - `timetable_coverage()`——回傳學生總數、有真實課表人數、仍是示範資料
    （`demo_only`）人數、覆蓋率百分比。
  - `pad_time()`——`9:00` → `09:00`。
- **課表來源標記**：`timetable.source` 新增欄位（`demo` / `import` / `manual`）。
  種子資料一律寫 `demo`；匯入寫 `import`；管理後台單筆新增寫 `manual`。
  「這份課表是不是假的」從此是資料可判定的，不用靠記憶。
- **管理後台課表管理**（`templates/admin_timetable.html`）：
  - `/admin/timetable`：覆蓋率四格（學生數／有真實課表／仍是示範／覆蓋率）＋
    選擇學生查看週課表（含來源標籤）＋單筆新增表單＋CSV 貼上或上傳＋
    `replace`／`merge` 模式單選＋格式說明。
  - `/admin/timetable/add`、`/admin/timetable/<id>/delete`：單筆維護，含 `HH:MM`
    驗證與稽核軌跡。
  - `/admin/timetable/import`：匯入結果逐條回報——成功幾位學生幾節課、清除幾節舊課、
    哪些學號查無此人、哪些列有錯（含行號）。
- **課表檢視頁**（`templates/timetable.html`）：
  - `/timetable`（學生看自己的）與 `/timetable/<uid>`（導師／院系／管理員看轄下學生）。
  - 課表仍是 `demo` 時，**頁面上直接紅字警示**：「這份課表仍是示範資料（所有學生共用
    同一份）……依它算出來的受影響課程僅供展示」。
  - 權限沿用假單既有的範圍隔離（`approvable_advisor_ids()` ／
    `approvable_departments()`，含職務代理人／委託視角）：學生只能看自己，導師只能看
    自己的學生，院系只能看本院系。
- **CLI**：`flask import-timetable data/timetable-sample.csv`（加 `--merge` 走增量）。
  與既有的 `init-db`、`import-calendar` 並列，正式環境可用 systemd timer／cron 排程。
- **範例檔**：`leave-system/data/timetable-sample.csv`，刻意讓 `2024001` 與 `2024002`
  課表不同（才能一眼看出課表真的逐生分開），並示範含逗號的教室名。
- **稽核**：`AUDIT_ACTION_LABEL` 新增 `add_timetable`、`del_timetable`、
  `import_timetable`。

### Changed ｜變更

- `APP_VERSION` 1.6.0 → 1.7.0；根 README、`leave-system/README.md`、`COMMERCIAL.md`、
  `GAP-ANALYSIS.md` 同步。
- **`affected_courses_for()` 的語義真正生效**：同一天請假，不同學生現在會算出不同的
  受影響課程（此前必然相同，因為課表是共用的一份）。這是 C1 之所以是 P0 的原因。
- **測試**：單元測試 **140 → 168**（新增 `tests/test_v17.py` 28 項）；冒煙檢查
  **200 → 231**（新增 `[+16]` 區塊 31 項）。

### Fixed ｜修正

- **時間格式陷阱**：`'9:00' < '12:00'` 在字串比較下是 `False`，會把早上 9 點的課誤判成
  下午課，AM／PM 半天因此算反。現在所有課表起訖時間寫庫前一律 `pad_time()` 補零成
  `HH:MM`，並以 `utils.is_hhmm()` 驗證（接受 Excel 常見的 `9:00` 寫法，不強迫補零輸入）。
- **唯一索引相容**：新增 `uq_tt_slot` 支撐 `merge` 冪等；舊庫若已存在重複資料導致索引
  建不起來，啟動時**只警告不阻擋**，匯入自動退化為「先 DELETE 同鍵列再 INSERT」。
- 週末列（`sat`／`週六`／`6`）先前被報成「無法辨識的星期」，訊息誤導；現在明確回報
  「是週末，課表只接受週一到週五」。

## [1.6.0] — 2026-11-02

批次審批版：把 `GAP-ANALYSIS.md` 的 **B6（沒有批次審批 ★）** 關掉。班級集體公假
（校外教學、院週會）不必再一張張點；更重要的是把審批的寫庫邏輯收斂成一份，
單張與批次從此不可能各自漂移。**本版同時收攏上一版未發版的 `COMMERCIAL.md` §8 決策建議。**

### Added ｜新增

- **批次審批（B6）**：新增 `POST /approvals/bulk`（`bulk_decide`）：
  - 表單收 `ids[]`（可多值）＋ 單一 `action` ＋ `comment`，整批包在**同一個 `atomic()`**
    內逐張處理——要嘛全部生效，要嘛整批回滾，不會出現「核准一半」。
  - **不信任前端傳來的 id**：每張都重新查庫，並重跑 `status=='pending'` 與
    `can_approve_request()`（含職務代理人／委託）。越權、已結案的單只計 `skipped`，
    不會被審批；該層已被他人處理的單靠 `execute_guard()` 的 rowcount 守衛擋下，
    不覆寫他人結果。
  - 部分成功語義：回報「已核准 N 張（略過 M 張）」；全部不可處理時回報
    「沒有可處理的假單」並說明略過原因（非待審／無權限／已被他人處理）。
  - 單次上限 `MAX_BULK_DECIDE = 50`（`utils.py`，經 `inject_globals()` 注入模板）：
    一筆交易別鎖太久，也防誤勾整頁。
- **待審清單的批次操作 UI**（`templates/approvals.html`）：表頭全選框＋逐列勾選框、
  批次「核准／駁回」下拉、共用審批意見輸入（駁回必填，與單張同一條規則）。
  僅「待我審批」（`scope=todo`）視圖提供勾選；**「全部假單」視圖刻意不輸出勾選框**，
  避免誤勾已結案單。
- **`_apply_decision()`**：把 `decide()` 的寫庫主體（並發守衛、駁回分支、核准轉下一級、
  通知對象、稽核文案）抽成共用函式，回傳 `(ok, message)`。單張與批次共用同一份邏輯，
  核准轉級、通知、稽核文案不會因為入口不同而分叉。

### Changed ｜變更

- `decide()` 改為「前置校驗 → `atomic()` 內呼叫 `_apply_decision()`」；並發衝突
  （假單剛被他人處理）現在統一導回 `/approvals` 並提示重新整理，行為更可預期。
- `APP_VERSION` 1.5.1 → 1.6.0；根 README、`leave-system/README.md` 同步。
- **測試**：單元測試 **128 → 140**（新增 `tests/test_v16.py` 12 項，覆蓋批次核准／駁回、
  與單張共用邏輯、一級轉二級、越權略過、已結案略過、並發守衛、空選與上限、
  駁回必填理由、角色下限、模板勾選）；冒煙檢查 **183 → 200**（新增 `[+15]` 區塊 17 項）。
- **`COMMERCIAL.md` §8.6 落地**：`saas/index.html` 的 §8 Investment Summary 增列
  **Basis of estimate｜數字性質** 注記——¥1.0M MVP、¥1.0M 第二期、¥0.45M/yr 運維、
  ¥5.0M 三年 TCO、¥280 生/年，以及沿用自 §6.1 的 ¥2.0M/yr 可避免成本，一律標明為
  「依既定假設推算的規劃估算、非實測結果」；成本輸入須先與資訊科技處採購複核，
  取得試點數據前不得引用於對外報價、合約或第三方商業論證。

### Fixed ｜修正

- 無。

## [1.5.1] — 2026-11-02

商業化版：把「要怎麼賣」從口號寫成文件。原型功能不變，新增
`COMMERCIAL.md` 商業化方案，並在根 README 補上授權分層與就緒門檻。
**本版不含定價**——價格、折扣與合約範本仍待作者決定（另立私有文件）。

### Added ｜新增

- **`COMMERCIAL.md`（商業化方案）**：
  - **定位**：賣的不是表單流程，而是「可舉證」——監管方問「這個學生缺了多少課、
    誰批的、依據什麼」時能在幾秒內回答；並列 consistency（跨院系一致）與
    continuity（缺課自動生成學業便利方案）兩項附帶價值。
  - **目標客群**：灘頭為中外合作大學與有國際生／贊助生的院校（合規義務最剛性），
    擴張至任何需向監管方證明出勤管理的院校，長尾為國際學校與海外校區。
    合規論述引用 UKVI 學生擔保人責任（2024）、澳洲 ESOS/ELICOS 80% 出勤
    義務（2018）、美國 FERPA（20 U.S.C. §1232g）——出處標註為
    `assignment/content.md`，成本數字標註為提案 `saas/index.html` 估算。
  - **授權分層**：Evaluation／Personal（免費，`LICENSE` §2(a)）、
    Institutional Site License（單一院校自託管）、Managed Service（作者方托管含
    SLA）。三層皆列範圍，價格一律 **TBD**，並給定價原則（錨定可避免成本與
    學生規模、隨合規強度遞增、試點單列回退條款）。
  - **就緒門檻（Readiness gate）**：明列簽署生產合約前必須關閉的四項
    `GAP-ANALYSIS.md` 缺口——SSO（A2）、PostgreSQL（A1）、課表由 SIS／LMS
    同步（C1）、個資治理（D 組）；並註明「原型是資產，不是產品」。
  - **上市路徑**：Pilot（2 項目、約 600 學生、第 14 週回退閘門）→ Proof pack
    （把試點數據做成合規證據包）→ Institutional rollout → Replication。
  - **指標**：試點採用率、審批 SLA 達成率、缺課檢出／預警數、監管查詢響應時間。
  - **風險與待決事項**：定價、智慧財產歸屬（作者任職於 HKUST(GZ)，商用前須釐清
    學校是否主張權利）、數據駐留與個保法、責任上限與 SLA、開源邊界、
    提案數字的可引用性（須標註為估算）。
- 根 README 新增 **Commercial ｜商業化** 區段：授權分層表、合規驅動的買家論述、
  就緒門檻警示，並在檔頭與「更新日誌」段連回 `COMMERCIAL.md`。

### Changed ｜變更

- `APP_VERSION` 1.5.0 → 1.5.1；根 README、`leave-system/README.md` 版本號同步。
- 測試未異動：單元測試 128、冒煙檢查 183（版本斷言為動態比對 `APP_VERSION`，
  不需為發版改測試）。

## [1.5.0] — 2026-11-02

校曆落地版：把**港科大（廣州）2026–27 學年官方校曆**匯入系統，並補上
v1.4.0 校曆假日缺的「區間」與「補課／調課日」兩塊。主軸是
`GAP-ANALYSIS.md` 的 C3（校曆感知）從「單日假日」推進到「可維護的真實校曆」。

### Added ｜新增

- **校曆檔匯入（學期 ＋ 假日 ＋ 補課日）**：新增 `calendar_import.py`，定義純
  文字校曆檔格式，三種行 `term`（學期起訖）／`holiday`（放假區間，含端點
  自動展開）／`makeup`（補課日，標註被補的星期幾）。解析與寫庫分層：
  `parse_calendar_text()` 為可脫離 DB 單獨測試的純函式（單行錯誤不中止、
  錯行進 `errors`、對的照常匯入），`apply_calendar()` 用 `ON CONFLICT DO
  UPDATE` 冪等 UPSERT，重複匯入不長出重複資料；無目前學期時自動把涵蓋
  今天的學期設為目前，已有則不擅改。
- **補課／調課日（C3）**：`makeup_days` 表（`day` UNIQUE、`cover_weekday`、
  `label`）。`is_school_off()` 對補課日開例外（即使落週六／假日也照常上課），
  `affected_courses_for()` 補課日改按「被補的星期幾」取課表，而非當天星期
  ——例：10/10（六）補星期五的課，請假要算缺課，且算的是星期五的課。
- **內建校曆預設 ＋ 自動比對**：`data/hkustgz-2026-27.txt` 收錄官方
  2026–27 學年四學期（秋／冬／春／夏）、六段公眾假期與國慶調課日，檔頭
  記錄來源 URL、擷取方式與原文「2027 假期為 TBC」警告。`preset_for_today()`
  自動挑出涵蓋今天的內建校曆；白名單 `PRESETS` 擋路徑穿越。
  `seed_calendar()` 在 `terms` 表為空且內建檔涵蓋今天時直接匯入真實校曆，
  否則才回退佔位學期。
- **管理後台 ＋ CLI**：`/admin/calendar/import`（POST，管理員）可一鍵帶入
  預設或貼上校曆檔，`/admin/makeup/<id>/delete` 移除補課日；
  `flask import-calendar [path]` CLI 便於政府公告假期後重跑更新。兩者皆
  寫入稽核日誌（動作 `import_calendar`／`del_makeup`）。
- `tests/test_v15.py`：13 項新回歸測試（解析 term/holiday/makeup、星期幾
  別名、壞行不致命、內建檔內容、自動比對、路由匯入與冪等、補課日對
  `is_school_off`／`affected_courses_for` 的實際效果含國慶對照、刪除補課日）。
  單元測試 115 → 128；冒煙檢查 183 項不變。

### Changed ｜變更

- `APP_VERSION` 1.4.0 → 1.5.0；根 README、`leave-system/README.md` 版本號、
  功能表與測試計數同步。
- `tests/test_v14.py` 健康檢查測試不再寫死版本號，改為斷言「與
  `APP_VERSION` 一致且 ≥ 1.4.0」，避免每次發版都要改測試。
- `GAP-ANALYSIS.md` C3 標注升級為「真實校曆 ＋ 補課日」。

## [1.4.0] — 2026-11-02

功能強化版：主軸是**收斂 GAP-ANALYSIS.md 盤點出的五項部署前功能缺口**
（B3 額度、B4 委託審批＋改派、B5 SLA 催辦、C2 學期、C3 校曆）。
程式碼、資料庫結構（4 張新表）與管理後台 UI 均有變更。

### Added ｜新增

- **委託審批（B4）**：`delegations` 表（委託人 → 代理人＋層級＋生效期間）。
  導師／院系教師出差時可把該級審批權暫交代理人：`todo_scope()` /
  `can_approve_request()` / `can_view_request()` / 附件下載授權全部納入代理人
  視角（代理了就看得到、審得動、打得開病假證明），`notify_approvers()`
  讓代理人與原審批人同步收到通知；過期自動失效，無須清理任務。
  管理後台 `/admin/delegations` 新增／刪除委託（角色、層級、期間、重複
  委託均有校驗）。
- **管理員改派導師（B4）**：`/admin/request/<id>/reassign` 把學生的導師歸屬
  改成另一位導師（改 `users.advisor_id` 而非單張假單——待辦、通知、範圍
  隔離全部按此匹配，才不會出現「這單看得到、下單看不到」的分裂）。
  改派後通知新導師與學生，並寫入稽核日誌。
- **學期與請假額度（C2 + B3）**：`terms` ＋ `leave_quotas` 表。學期可設定
  目前旗標（互斥）；每學期、每假別可設天數上限，`new_request()` 提交前校驗
  ——**待審＋已核准都計入用量**，連續提交多張待審單繞不過上限。學生儀表板
  顯示本學期額度用量板；清空上限即取消限制。
- **校曆假日（C3）**：`holidays` 表＋管理後台單日新增／批次匯入（每行
  `YYYY-MM-DD` 或 `YYYY-MM-DD,標籤`，格式錯誤行略過）。`is_school_off()`
  統一判斷非上課日；`affected_courses_for()` 跳過週末與校曆假日——假日請假
  本來就不會缺課，列出受影響課程只會讓審批人誤判。
- **催辦升級 cron（B5）**：`/admin/cron/escalate`（`GET/POST`）掃描提交超過
  N 天（預設 3，`LEAVE_ESCALATE_DAYS` 可調）仍是 pending 的假單：提醒當前
  審批人（含代理人）、升級通知其上級（第 1 級 → 院系教師；第 2 級 →
  管理員）、寫入 `audit_logs`（action='escalate'）。同一張單 24 小時內只催
  一次。鑑權：設定 `LEAVE_CRON_TOKEN` 時以 token 為準（外部 cron／容器
  定時器），否則要求管理員 session。
- `tests/test_v14.py`：10 項新回歸測試（委託校驗／代理人待辦與審批權限
  收回／跨院系院系委託／改派導師／學期旗標互斥／額度擋單與儀表板用量板／
  校曆新增批次匯入刪除／催辦 token 鑑權與冷卻／撤回院系級假單迴歸保護）。
  單元測試 105 → 115；冒煙檢查 183 項不變。
- `GAP-ANALYSIS.md`：對照 v1.3.0 的部署前功能缺口盤點（A 架構、B 自助、
  C 學術深度、D 合規、E 整合五構面，附難度與實施順序建議）；本版實作
  B3／B4／B5／C2／C3 五項，其餘項目標記為待辦。
- 稽核日誌動作標籤新增：`reassign`、`add_delegation`、`del_delegation`、
  `add_term`、`set_current_term`、`set_quota`、`add_holiday`、`del_holiday`、
  `escalate`。
- 管理後台導覽新增「委託審批」「學期／額度／校曆」入口；儀表板與統計頁
  依學期呈現資訊。

### Changed ｜變更

- `APP_VERSION` 1.3.0 → 1.4.0；根 README 版本號與功能表同步。
- `notify` 類函式（提交／核准／駁回／撤回通知）統一改走
  `notify_approvers()`，通知對象涵蓋代理人。
- `withdraw()` 撤回通知改走 `notify_approvers()`（代理人待辦數字同步回收）。

### Changed ｜變更（授權）

- **授權從 MIT 升級為商業授權 (Commercial License)**：保留所有權利。個人／評估用途免費，
  商業用途須另購授權。詳見 [`LICENSE`](LICENSE) 與 README〈License〉。
  License upgraded from MIT to a proprietary **Commercial License** (all rights reserved):
  free for personal/evaluation use, paid license required for commercial use. See
  [`LICENSE`](LICENSE) and the README "License" section.

## [1.3.0] — 2026-10-28

文件強化版：主軸是**強化商業價值論述與競品對比，並製作月報**。程式碼與
資料庫結構不變。

### Added ｜新增

- **saas/index.html §7「競品對比 — 為什麼不用釘釘或飛書？」**：13 維度逐項
  對比 DingTalk／Feishu／SAAS——課表感知受影響課程、考評衝突偵測、5 種
  學業便利方案、官方活動名單自動核實、角色範圍資料隔離、PIPL 合規對齊、
  防竄改審計鏈、預警風險評分、兩級學術審批、SLA 計時與自動升級、CSV 注入
  防護、附件內容嗅探、資料所有權與可攜性。結論：通用辦公工具能做「填表→
  核准」，做不了「課表解析→衝突偵測→多級學術路由→便利方案→行事曆邀請→
  審計鏈→趨勢看板」的多步驟領域流程。章節編號順延（7→8 投資摘要、8→9
  提請審批）。
- **saas/monthly-report.html 月報頁**：①專案概覽與版本時間線（v0.1→v1.3.0，
  12 版迭代）；②MVP 成果（105 單元測試 + 183 冒煙檢查、原型目前能力清單、
  測試覆蓋成長表）；③亮眼功能介紹（8 張卡片：課表感知受影響課程、交易安全
  郵件、併發守衛、院系範圍隔離、附件嗅探、稽核日誌、孤兒附件預檢、CSV 串流）；
  ④競品對比摘要（9 維度精簡表）；⑤三階段路線圖；⑥結語。
- 所有 saas 頁面的導覽列加上「Monthly Report／月報」連結。

### Changed ｜變更

- `APP_VERSION` 1.2.1 → 1.3.0；根 README 版本號同步。

---

## [1.2.1] — 2026-10-27

文件強化版：主軸是**強化對採購方（大學）的採用動機論述**，程式碼與資料庫
結構不變。在企業級設計提案包（`saas/`）的執行摘要新增「為什麼是現在」專章，
把痛點表的「目前影響」擴充為「不做代價」欄，並在投資摘要補上 ROI 與回收期。

### Added ｜新增
- **saas/index.html §6「為什麼是現在 — 本學年即須行動的理由」**：四股力量——
  ①財務（穩態後每年可避免約 ¥2.0M 成本、MVP 投資約 9 個月回本）；
  ②法規（PIPL／個人資料保護法：請假資料散落私人信箱是活生生的合規缺口）；
  ③戰略（同業院校已在推進、招生競爭力、評鑑佐證、AI 資料基礎）；
  ④降低決策風險（可執行原型而非簡報、試點可回退、無沉沒基礎設施成本）。
- **痛點表「不做代價」欄**：量化每條痛點不處理的後果（如教師機會成本
  ¥1.4M/yr、約 1,500 次重複文件上傳、評鑑機構標記學生支持缺口）。
- **投資摘要補 ROI 句**：對應 §6.1 的 ¥2.0M/yr 可避免成本，¥1.0M MVP
  回收期不到一個學年。
- **根 README「為什麼採用」段**：採購方視角的四點價值主張，呼應執行摘要。

### Changed ｜變更
- `APP_VERSION` 1.2.0 → 1.2.1；根 README 與 leave-system/README.md 版本號同步。

---

## [1.2.0] — 2026-10-26

持續精進：主軸是**把「請求內」最後一處會拖垮併發的同步 I/O 移出交易，並補上
列表視圖的規模化缺口**。v1.1.0 把多表寫入包進交易，但通知郵件仍在交易內同步
寄出——SMTP 連線最長可達 `LEAVE_SMTP_TIMEOUT`（10 秒），等於讓 SQLite 寫入鎖
整個寄信過程都被持有，任何併發的審批／提交都會被阻塞。另有三處規模化缺口：
「全部假單」沒有狀態篩選、帳號管理一次載入全部帳號、CSV 匯出把整個範圍的
假單讀進記憶體。資料庫結構不變。

### Fixed ｜修正

- **交易內同步寄信，寫入鎖被 SMTP I/O 長期持有**：`notify()` 在
  `transaction()` 內直接呼叫 `send_email()`。郵件伺服器緩慢或不可達時，
  SQLite 寫入鎖在整個 SMTP 連線期間都被占有——併發的審批／提交全部阻塞，
  甚至撞上 `database is locked`。現改為佇列化：交易期間只把收件人與內容
  放進 `g._pending_emails`，由新的 `atomic()` 包裝在最外層交易成功提交後
  才寄出；交易回滾則整批作廢（站內信的寫入隨交易消失，郵件不該單獨寄到）。
  交易外的 notify（CLI、seed）維持立即寄出。原有 `with transaction():`
  呼叫點（提交假單／審批／撤回）改為 `with atomic():`。
- **病假漏附證明時上傳檔案成孤兒**：`new_request` 先把檔案存進 `uploads/`，
  才檢查「本假別必須上傳證明文件」。被擋下的檔案沒有資料庫紀錄與它對應，
  成了永遠沒人認領的孤兒（還帶著個資）。現將檢查提到落盤之前。

### Added ｜新增

- **`/approvals?scope=all` 狀態篩選**：全部假單預設混雜四種狀態，審批人想追
  「已核准」或「已駁回」只能一頁頁翻。現支援
  `?status=pending|approved|rejected|withdrawn`（白名單，非法值視為不篩選），
  分頁連結保留篩選條件。
- **帳號管理分頁**：`/admin/users` 此前一次載入全部帳號——與 v1.1.0 修待辦
  清單時同類的問題。現每頁 20 筆、越界收斂，角色篩選與分頁可組合。
- **CSV 匯出串流**：`/export` 原本一次 `fetchall()` 把整個範圍的假單讀進
  記憶體，導師帶幾屆學生時匯出能吃到數百 MB。現改
  `stream_with_context` ＋ 逐批 `fetchmany(200)` 邊讀邊寫，記憶體用量與
  資料量脫鉤；內容（BOM、表頭、列序、公式注入前綴）與舊版完全一致。
- **`/healthz` 回傳版本號**：健康檢查回應加 `version` 欄位，巡檢時可直接
  對照部署版本。

### Changed ｜調整

- `db.transaction()` 不變；新的 `app.atomic()` 為其加上通知郵件佇列語義
  （提交後寄出、回滾作廢），並以 `after_request` 作為交易外路徑的安全網。

---

## [1.1.0] — 2026-10-23

v1.0.0 之後的持續精進：主軸是**把「單次請求內」的假防護補成真的，並收拾併發與
通知可靠性**。待辦清單是唯一沒有分頁的列表視圖（審批人學生一多頁面就無限變長）；
多表寫入逐句 commit，中途失敗會留下「有假單沒有審批記錄」的孤兒；兩位審批人
同時點擊會互相覆寫結果、讓學生重複收到通知；400／413 的導回目標直接用
`request.referrer`——而 referrer 是攻擊者可控的完整 URL；SMTP 連線沒有逾時，
郵件伺服器不可達時請求會無限期掛起。另補一處真實死角：空院系的學生遞交
需院系複核的假單後，沒有任何院系審批人看得見它。資料庫結構不變。

### Fixed ｜修正

- **開放重定向（open redirect）**：400／413 errorhandler 原本
  `redirect(request.referrer or ...)`。referrer 是攻擊者可控的完整 URL——
  構造一個帶外部 Referer 的失敗 POST，就能把使用者導向長得一模一樣的
  釣魚站。新增 `_safe_referrer()`：只有 Host 與本站相同的 referrer 才沿用，
  其餘一律回 dashboard。
- **審批／撤回併發競態（TOCTOU）**：`decide` 與 `withdraw` 都是「先讀狀態、
  後寫結果」，兩位審批人同時點擊（或使用者雙擊）時，後寫者會覆寫先寫者的
  結果，學生重複收到「已核准」通知。現將 `action='pending'`／
  `status='pending'` 寫進 UPDATE 的 WHERE 條件（`db.execute_guard` 回傳影響
  列數），影響 0 列時明確提示「該假單剛被其他人處理」，不再覆寫。
- **多表寫入不原子**：`execute()` 逐句 commit，提交假單（leave_requests＋
  approvals＋audit＋notify 四寫）、審批、撤回中途失敗會留下半套狀態。
  新增 `db.transaction()` 交易上下文，上述流程全部包入；巢狀區塊沿用外層
  交易。
- **SMTP 連線無逾時**：`smtplib.SMTP(host, port)` 未設 timeout，郵件伺服器
  不可達（防火牆丟包）時請求無限期阻塞，把 worker 拖死——每個會觸發
  notify 的請求都跟著掛。現預設 10 秒逾時（`LEAVE_SMTP_TIMEOUT` 可調）。
- **空院系學生掉進審批死角**：待辦清單、核准通知、範圍隔離全都按
  `department` 匹配。管理後台新增學生／院系帳號時不強制院系，空院系的學生
  提交需院系複核的假單後，沒有任何院系審批人看得見它——整張單卡在第二級
  沒人處理。新增與編輯兩路均加上必填校驗（導師／管理員不強制，他們不依
  院系匹配）。
- **撤回院系級假單不通知院系**：學生撤回已審到第 2 級的假單時，只有導師
  收到通知，院系審批人的待辦數字與實際對不上。現在同級通知。

### Added ｜新增

- **待辦清單分頁**：`/approvals` 預設的 todo 視圖此前一次載入全部待審假單
  （`scope=all` 早有分頁，唯獨它沒有）。現同樣每頁 20 筆、越界收斂，
  頁腳顯示「共 N 筆」。
- **單則通知標為已讀**：`POST /notifications/<id>/read`。此前只有「全部
  標為已讀」，想保留其餘未讀狀態逐則處理時沒有辦法。他人的通知一律回應
  「找不到該通知」，不透存在性（避免枚舉通知 id 探測他人資料）。
- **登入限流 429 帶 `Retry-After`**：被鎖定時除頁面提示外，另回標準的
  `Retry-After` 標頭，客戶端與代理知道該等多久。
- **聯絡電話格式校驗**（`valid_phone`）：僅能包含數字與 `+ ( ) -` 空格；
  非必填，填了就必須像支電話。
- **debug 模式環境變數閘門**：`app.run(debug=True)` 原本寫死。Werkzeug
  除錯器可執行任意程式碼，不該誰 `python app.py` 都自帶一個。現改由
  `LEAVE_DEBUG=1` 開啟（`start.bat` 已預設，本機開發體驗不變）。
- 單元測試 82 → **96**（新增 `tests/test_v11.py`：交易原子化與巢狀、
  `execute_guard` 列數語義、待辦分頁、referrer 防護、SMTP 逾時、
  重複審批守衛、撤回院系通知、單則已讀、電話格式、院系必填）；
  冒煙測試 139 → **165**（新增 `[+13]` 段）。本機與 CI 全綠。

### Changed ｜變更

- `todo_requests(u, limit=None, offset=0)` 簽名新增 offset（分頁用）；
  儀表板的「最近待辦」仍為 `limit=5`，行為不變。
- `admin_edit_user` 現在會一併防止把學生／院系帳號的院系清空。

---

## [1.0.0] — 2026-10-22

**v1.0 里程碑**：v0.7.0–v0.9.1 先後補了統計／匯出／審批清單／假單詳情的範圍隔離，
本版複審發現兩個漏網的越權缺口與一批邊界問題，一次收清；同時把後台觀測性補上——
稽核日誌此前只能在假單詳情頁逐張翻，帳號與假別管理的操作更是無處可查。

### Fixed ｜修正

- **`/approvals` 學生越權（真實漏洞）**：路由只有 `login_required`，沒有角色下限。
  任何登入的學生打開「待我審批」，`todo_requests` 的 else 分支會回傳**全系統**
  所有待審假單——學生姓名、班級、院系、假別一覽無遺。v0.9.1 修了
  `?scope=all`，卻漏了預設的 todo 分支。現已加上 `role_required`。
- **儀表板彙總數字越權**：導師／院系的儀表板一律顯示全系統的
  total／pending／approved／rejected，與 `/stats`、`/export`、`/approvals`
  剛建立的範圍隔離原則矛盾——聚合數字雖不含事由，仍能推測他人請假規模。
  現已依 `role_scope` 收斂（導師看自己的學生、院系看本院系、管理員看全部），
  統計標籤同步改為範圍感知（「我的學生審批中」等）。
- **同日「下午→上午」矛盾時段**：`new_request` 只白名單了 AM／PM，沒管順序。
  同日起始 PM、結束 AM 時，`calc_days` 算 0.5 天、受影響課程卻按全天計，
  兩個口徑對不起來。現已在入口阻擋（跨日期的 PM→AM 仍是合法的 4.0 天）。
- **請求體過大沒有友善處理**：附件超過 8MB 時 Werkzeug 預設回一篇白底 413
  錯誤頁。新增 413 errorhandler：flash 提示上限並導回原頁面。
- **超長附件檔名可能 500**：`secure_filename` 不限制長度，原始檔名 300 字元時，
  加上帳號／時間戳記／隨機字首的組合檔名超過檔案系統 255 位元組上限，
  `file.save()` 直接 OSError。現已將主檔名截斷至 80 字元（副檔名保留）。

### Added ｜新增

- **後台稽核日誌頁 `/admin/logs`**：`audit_logs` 表從 v0.2.0 起就在寫，
  但只能靠在假單詳情頁逐張翻。新頁面依動作篩選（提交／核准／駁回／撤回／
  帳號與假別管理／密碼變更）、每頁 30 筆分頁，操作者可跳轉對應假單；
  導覽列補上入口。僅管理員可看。
- **撤回假單通知導師**：學生撤回後導師不再「點開假單才發現已被撤回」，
  待辦數字與實際一致。
- **密碼長度上限 128 字元**（`MAX_PASSWORD_LEN`）：超長密碼沒有安全增益，
  只會拖慢雜湊運算。
- **管理員重設密碼不可與舊密碼相同**：重設成同一組是無效操作，
  還給人「已經重設過」的錯覺。

### Changed ｜變更

- `current_user()` 一度改為在 `flask.g` 上做請求內快取（省掉重複的 users 查詢），
  實測發現 **g 的生命週期是 app context 而非 request**——測試或 CLI 中同一
  app context 服務多個請求時，上一個請求的使用者身份會被帶進下一個請求
  （登入 A 後的操作全變成 B）。已回退，並在 docstring 記下此坑。

### Tests ｜測試

- 單元測試 71 → **82**（新增 `tests/test_v1.py`：儀表板範圍隔離、
  `/approvals` 角色下限、同日時段矛盾、413 友善處理、超長檔名截斷、
  稽核日誌頁權限與篩選、撤回通知、密碼長度邊界、重設密碼防重複）。
- 冒煙測試 127 → **139**（新增 `[+12]` 段）。本機與 CI 全綠。

---

## [0.9.1] — 2026-10-22

v0.9.0 發佈後的複審：把「範圍隔離」這條線補完整，並收拾假別管理的幾個坑。
v0.7.0 修正了 `/stats`、`/export` 的資料範圍，但**唯一漏了 `/approvals?scope=all`**
——任何導師都能翻遍全系統的請假事由；假單詳情頁更只擋了學生，導師與院系
皆可旁觀他人單據。假別管理側，重複代號會撞 UNIQUE 約束直接 500，
狀態欄顯示「停用」卻沒有任何操作入口。本版一次收清，資料庫結構不變。

### Fixed ｜修正

- **`/approvals?scope=all` 越權**：套用 `role_scope(u)` 範圍隔離——
  導師只看自己的學生、院系只看本院系、管理員看全部（與 `/stats`、`/export` 一致）。
- **假單詳情頁越權**：`/request/<rid>` 新增導師與院系的範圍校驗。查看權限
  不應寬於審批權限——`decide` 本就限定範圍，詳情頁卻能翻開別人的病假事由、
  聯絡電話與附件。
- **重複假別代號變 500**：`admin_add_type` 先預檢代號是否已存在，
  不再直 INSERT 撞 `leave_types.code` 的 UNIQUE 約束。
- **停用假別仍可提交**：`new_request` 改查 `active=1`，後台停用的假別
  不只從表單隱藏，直 POST 也提交不進來。
- **上午／下午時段無白名單**：`start_period`／`end_period` 限定 `AM`／`PM`，
  任意字串不再流入天數計算。

### Added ｜新增

- **假別停用／啟用**：`/admin/types/<id>/toggle`，管理介面補上操作按鈕
  （帶確認對話框），動作寫入 audit log。既有假單不受影響（查詢依 id JOIN，
  與 `active` 旗標無關）。
- 假別代號格式校驗（`valid_type_code`：1–20 字元，僅字母、數字與 `- _`）
  與名稱長度上限（`MAX_TYPE_NAME_LEN=30`），新增假別寫入 audit log。
- 單元測試 +7 項（64 → 71）、冒煙測試 +14 項（113 → **127**）：
  範圍隔離（審批清單、假單詳情、跨院系）、重複代號拒絕、
  假別停用後不出現於表單且直 POST 被擋、時段白名單。

---

## [0.9.0] — 2026-10-22

主軸是**把密碼與通知這條體驗鏈補齊，並收拾最後幾處裝飾性防護**。
v0.7.0／v0.8.0 先後落地了密碼強度策略與限流持久化，但複審時發現三個缺口：
組成策略擋不住 `Password1` 這類「合格卻爛大街」的密碼；管理員設定的明文密碼
被寫進 flash，而 flash 存放在 session cookie 裡（cookie 只簽名不加密）；
通知頁硬編碼 `LIMIT 50`，沒有分頁也沒有未讀篩選。本版一次收清，資料庫結構不變。

### Added ｜新增

- **常見弱密碼擋鎖**：`COMMON_PASSWORDS` 清單（約 40 組外洩檔高頻密碼，
  比對忽略大小寫）。通過組成策略（長度＋大小寫＋數字）仍須過這一關——
  `Password1`、`Pass@123` 這類「合格卻人人都在用」的組合同樣拒絕。
  舊版示範預設密碼 `Pass@123` 正在鎖內，因此示範密碼改為 `Demo@2026`。
- **通知分頁與未讀篩選**：`/notifications?page=N&filter=unread`，每頁 20 筆，
  越界頁碼自動收斂；未讀篩選與「全部標為已讀」並列。
- **附件內容嗅探**：上傳時讀取檔案頭魔術位元組（`%PDF`／`\x89PNG`／JFIF／
  OLE2／ZIP），副檔名說謊（打著 `.pdf` 檔名的可執行檔）直接拒絕。
- **單元測試 +22 項（42 → 64）**：新增 `tests/test_robustness.py`（通知分頁、
  未讀篩選、附件嗅探、快取標頭、狀態白名單、Email／導師校驗），並為
  `tests/test_auth_hardening.py`、`tests/test_password_policy.py` 補上
  按帳號限流鍵、明文密碼不進 cookie、弱密碼擋鎖的測試。

### Changed ｜變更

- **管理端密碼改為「一次性呈現」**：新增帳號／重設密碼成功後，密碼只在
  本次回應本文中顯示一次，不再經 flash——flash 存放在 session cookie，
  而 Flask 的 cookie 只簽名不加密，任何拿到 cookie 的人都能讀出明文密碼，
  且它會一直存活到下次請求被消費。錯誤路徑仍沿用 flash＋重導向。
- **登入限流增加「按帳號」維度**：在原有 `IP+帳號` 之外新增 `僅帳號` 鍵，
  攻擊者換 IP／漫遊 Proxy 時，同一帳號的失敗次數依然累計（舊版每換一個
  IP 就能再試滿 8 次）。登入成功時兩把鎖一併清除。
- 管理員新增帳號未填密碼時，自動產生符合策略的隨機臨時密碼（舊版是寫死的
  弱預設值 `Pass@123`，且正好撞上新擋鎖）。
- 冒煙測試由 93 項擴充至 **113 項**（弱密碼擋鎖、通知分頁、附件嗅探、
  快取標頭、一次性密碼呈現，見 [+8]–[+10]）。
- 頁腳版本號改由 `utils.APP_VERSION` 注入（原本硬編碼 v0.6.0，早已失真）。

### Fixed ｜修正

- **明文密碼落進 session cookie**（見上）：簽名 cookie 的 payload 是可讀的，
  「已重設 XXX 的密碼為：xxxx」這種 flash 等於把密碼廣播給任何持有 cookie 的人。
- **後台欄位零校驗**：`advisor_id` 亂填不存在／非導師的 id 會撞外鍵約束直接
  500；`email` 可寫入任意字串。現在兩者都有校驗與明確錯誤訊息。
- 限流提示文案寫死「5 分鐘」，與 `LOGIN_WINDOW_SEC` 常數脫節 → 改為帶入常數。
- 「我的假單」`?status=` 未加白名單（目前靠參數化 SQL 無注入風險，
  但非法值應回落為不篩選而非原樣帶入查詢）。

### Security ｜安全性

- 動態頁面（含個人請假資料、附件）回應加 `Cache-Control: no-store`：
  登出後按「後退」不應復現資料，公共電腦不留殘影；靜態資源不受影響。
- 密碼策略鏈條補上最後一環：強度（v0.7.0）→ 不重複（v0.8.0）→
  常見弱密碼擋鎖（本版），示範預設密碼同步換成不被自家策略擋下的值。
- 附件防護從「副檔名白名單」升級為「副檔名＋內容頭」雙重檢查。

### Notes ｜備註

- 弱密碼擋鎖是靜態清單，攔得住高頻組合，攔不住針對本校的定向字典；
  正式環境建議改為 Have I Been Pwned 的 k-anonymity API 離線前綴比對。
- 「按帳號」限流可被用來定向鎖死已知帳號（拒絕服務），校園原型可接受；
  若需兼顧可用性，可對帳號鍵設定更高門檻或加「鎖定時郵件通知本人」。
- 通知分頁每頁 20 筆，與「我的假單」一致；量大後可改游標分頁。

---

## [0.8.0] — 2026-10-21

主軸是**認證與帳號管理的加固**：v0.7.0 複審時發現，幾道「以為有」的防護其實是裝飾——
登入限流只記在進程記憶體、密碼重設不會踢掉舊 session、管理員能停用自己。
本版把這些補成真的，並為管理後台加上防呆。資料庫新增一張表與一個欄位
（`login_attempts`、`users.pwd_changed_at`），舊庫啟動時經由通用 migrate 框架自動升級，
既有資料不受影響。

### Added ｜新增

- **閒置 session 逾時**：超過 `LEAVE_SESSION_IDLE_MINUTES`（預設 480 分鐘）無操作，
  下次請求即需重新登入。session 是簽名 cookie、服務端無法主動逐出，
  因此以 `last_seen` 時間戳記在每次請求時檢驗並刷新。
- **帳號與角色白名單校驗**：`valid_username()`（1–50 字元，僅字母數字與 `._-@`）與
  `valid_role()`（student / advisor / faculty / admin），新增帳號時強制；
  避免表單直塞非法角色或超長帳號。
- **單元測試 +16 項（26 → 42）**：新增 `tests/test_auth_hardening.py`（限流持久化與視窗過期、
  帳號枚舉時序均化、密碼重設後 session 失效、閒置逾時、管理員停用保護、白名單），
  並新增 `tests/conftest.py`（獨立臨時資料庫＋種子資料，供路由層測試使用）。

### Changed ｜變更

- **登入限流改為資料庫持久化**：`login_attempts` 表取代進程內 dict——重啟不再清零，
  多 worker 部署時每個進程看的是同一份紀錄（舊版每進程各記一份，限流形同虛設）。
- 冒煙測試由 85 項擴充至 **93 項**（session 失效、限流持久化、管理員停用保護、帳號校驗）。
- `/healthz` 除 `SELECT 1` 外追加核心表查詢，可順手偵測 schema 不完整。

### Fixed ｜修正

- **管理員重設密碼後，目標帳號的舊 session 仍然有效**：session 是簽名 cookie，
  舊版沒有任何作廢機制——密碼都換了，流露出去的舊 cookie 還能繼續用。
  現在 `users.pwd_changed_at` 搭配 session 的 `auth_at` 比對，登入早於最後一次密碼
  變更的 session 一律登出（自行改密碼同樣生效）。
- **管理員可停用自己／最後一位管理員**：`/admin/users/<id>/toggle` 沒有任何防呆，
  誤操作即鎖死整個後台（無人可管理）。現在不可停用目前登入中的自己，
  也不可停用最後一位在職管理員，並補存在性檢查與操作日誌。
- **帳號枚舉時序攻擊**：帳號不存在時不跑雜湊比對，回應明顯較快，
  可藉時間差枚舉有效帳號。現在一律對固定 dummy hash 跑一次比對，拉平時間差。
- 修改密碼允許新舊密碼相同（等於沒改）→ 已攔阻。

### Security ｜安全性

- 新密碼策略鏈條完整閉環：強度（v0.7.0）→ 不可與舊密碼相同 → 重設後全域 session 作廢 →
  閒置逾時 → 限流持久化，五環環相扣。
- 管理後台所有涉及帳號狀態的操作（停用／啟用）現在都有 `audit_logs` 紀錄。

### Notes ｜備註

- 舊庫升級：啟動時 `init_db()` 自動補上 `login_attempts` 表與 `users.pwd_changed_at`
  欄位（走 v0.7.0 的 MIGRATIONS 框架），無需手動遷移。
- `login_attempts` 僅在登入嘗試時清理過期鍵；正式環境若量級大，
  可改為排程任務清理或換 Redis（介面已隔離，替換成本低）。
- 「最後一位管理員」保護正常流程下不可達（登入者必為在職管理員），
  屬於深度防禦，防止腳本或未來角色改動造成鎖死。

---

## [0.7.0] — 2026-10-21

主軸是把 v0.4.0 聲稱的模組拆分**真正落地**，外加一輪安全與正確性加固。資料庫結構未變動，
既有資料可直接沿用；舊庫補欄位改走新的通用 migrate 框架，升級更穩。

### Added ｜新增

- **健康檢查 `GET /healthz`**：無需登入，回傳 JSON 健康狀態（含資料庫探測），
  供負載均衡／容器探測／CI 使用；資料庫異常時回 503。
- **通用 migrate 框架**：`db.py` 以 `MIGRATIONS` 清單驅動「舊庫缺欄位自動補上」，
  `affected_courses` 遷移改走此框架；日後新增欄位只需在清單加一行。
- **單元測試 +10 項（16 → 26）**：`tests/test_password_policy.py`（強度策略、不可與帳號相同、
  臨時密碼產生器）、`tests/test_csv_safe.py`（公式注入防護）。

### Changed ｜變更

- **`app.py` 真正模組化**：常數與純函式一律 `from utils import ...`，SQLite 連線／查詢
  `from db import ...`，刪除 `app.py` 內所有重複定義——v0.4.0 的文件聲稱已拆分，但實際上
  `app.py` 仍留著第二份實作（改一邊不會同步到另一邊，是潛在的漂移來源）。順帶刪除從未使用的
  `paginate()`。
- 冒煙測試由 73 項擴充至 **85 項**（密碼策略補齊、CSV 公式注入、統計範圍隔離、`/healthz`）。
- 「修改密碼」頁與「新增帳號」的密碼提示同步更新為新策略。

### Fixed ｜修正

- **統計頁假別彙總越權**：`/stats` 的「依假別統計」查詢原本沒有套用導師／院系範圍，
  導師會看到全系統的假別天數彙總；現在與逐學生統計共用同一範圍條件（`role_scope`）。
- **學生儀表板白查全系統統計**：學生身份也會執行 4 個全系統 COUNT 查詢——頁面雖不顯示，
  但既浪費也擴大資訊暴露面；現在只有審批者／管理員才查。
- 提交假單時 `overlapping_requests` 被呼叫兩次（一次判斷、一次取衝突單號）→ 只查一次。
- **企業版 DDL 補齊課表模型**：`saas/schema.sql` 新增 `timetable` 表與
  `absence_requests.affected_courses JSONB`——v0.6.0 只在原型加了課表功能，企業版
  PostgreSQL DDL 一直沒同步，正式環境據此落地會缺欄位。

### Security ｜安全性

- **CSV 公式注入防護**：CSV 匯出對 `= + - @` 開頭的自由文字（事由等）加 `'` 前綴，
  避免匯出檔在 Excel／Google Sheets 開啟時被當公式執行。
- **密碼強度策略補齊**（兌現 v0.5.0 的 Notes）：`validate_password(pw, username)` 新增
  「不得與帳號相同」「須同時含大寫、小寫字母與數字」。管理員重設密碼的自動產生器改用
  `temp_password()`——舊的 `secrets.token_urlsafe()` 有機率產生不符合新政式的密碼，
  導致重設被自己的校驗擋下。

### Notes ｜備註

- 密碼策略暫不要求特殊符號（可用性優先）；上生產前可再收緊（常見弱密碼擋鎖、強度評分）。
- `/healthz` 只探測程序與資料庫可達性，不含業務層語義。

---

## [0.6.1] — 2026-10-21

v0.6.0 的小幅修正：受影響課程清單不再顯示教室欄位。資料庫結構未變動，既有資料可直接沿用。

### Changed ｜變更
- **受影響課程隱藏教室**：提交頁即時預覽與假單詳情頁的「受影響課程（依課表推算）」清單，
  改為只列課程代碼、類型與起訖時間，不再顯示教室；`timetable.room` 資料欄位保留不變，
  正式環境仍可完整留存教室資訊。
- 同步更新根目錄 `README.md` 與 `leave-system/README.md` 的版本號與功能描述。

---

## [0.6.0] — 2026-10-15

在 v0.4.0／v0.5.0 之上，於請假流程加入「課表 × 請假」連動：學生填寫起訖日期與上午／下午時段時，
即時推算並顯示會錯過的課程；假單送出時也把受影響課程一併存檔，讓導師審批時一眼看到課程衝突。

### Added ｜新增
- **課表（timetable）**：新資料表 `timetable`（學生、星期 0–4、起訖時間、課程代碼、類型、教室、備註）。
  正式環境應由 SIS / LMS 同步；此版本內建示範課表（demo 學生共用，週一至週五）。
- **提交頁即時預覽**：選定起訖日期與時段後，前端呼叫 `GET /api/affected_courses`（需登入），
  即時列出該區間受影響的課程（日期／星期／時段／課程＋教室）。
- **假單存檔受影響課程**：`leave_requests.affected_courses`（JSON）寫入推算結果；
  假單詳情頁新增「受影響課程（依課表推算）」區塊。
- 按半天粒度推算：同日 AM→PM = 全天；單一時段只列對應上午或下午的課；中間日一律全天。

### Database ｜資料庫結構
- `leave_requests` 新增 `affected_courses TEXT NOT NULL DEFAULT ''`。
  既有資料庫於啟動時自動 migrate 補欄位（`ALTER TABLE`，不影響既有資料）。
- 新增 `timetable` 資料表與 `idx_tt_student` 索引。
- 冒煙測試由 66 項擴至 **73 項**（課表寫入、整天/半天受影響課程、API、提交後存檔）。
---

## [0.5.0] — 2026-10-13

在 v0.4.0（模組拆分、待辦分頁、單元測試）之上，補齊兩項安全強化。資料庫結構未變動，既有資料可直接沿用。

### Added ｜新增

- **防點擊劫持**：所有回應加上 `X-Frame-Options: DENY`，並於 `Content-Security-Policy` 加入
  `frame-ancestors 'none'`，防止系統被嵌入惡意 iframe 進行點擊劫持。
- **密碼強度策略（落地）**：新增常數 `MIN_PASSWORD_LEN = 8` 與 `validate_password()`，於「修改密碼」
  （`/password`）、「管理員重置密碼」（`/admin/users/<uid>/reset-password`）、「新增用戶」
  （`/admin/users/add`）三處強制最小長度。此前 v0.4.0 文件已聲稱「長度至少 8 碼」，本版正式在後端實作。

### Changed ｜變更

- 冒煙測試由 60 項擴充至 **66 項**（新增防點擊劫持標頭、密碼強度策略——含管理員新增短密碼被拒、
  學生改短密碼不生效等檢查）。

### Notes ｜備註

- 密碼策略目前僅檢查最小長度；上生產前建議再補「不得與帳號相同、須含大小寫與數字」等規則。

---

## [0.4.0] — 2026-10-07

原型系統模組化重構與測試補強。資料庫結構未變動，既有資料可直接沿用。

### Added ｜新增

- **`utils.py`**：抽出純函式（`calc_days`、`required_level_for`、`academic_year_start`、`allowed_file`）與常數，不依賴 Flask。
- **`db.py`**：抽出 SQLite 連線與查詢輔助（`get_db` / `q` / `execute` / `init_db`）。
- **單元測試**：`tests/` 共 16 項（天數計算、審批層級、學年起算、副檔名白名單）；CI 新增 `unit-test` job。
- **待審分頁**：`/approvals?scope=todo` 改為 SQL `LIMIT/OFFSET`，與「全部假單」一致。

### Changed ｜變更

- `app.py` 精簡為路由與業務流程；常數與純函式改由 `utils` / `db` 匯入。
- 刪除未使用的記憶體分頁函式 `paginate()`。
- `requirements.txt` 加入 `pytest>=8.0`。

### Security ｜安全性

- 無變更（沿用 v0.3.0 的 CSRF、附件權限、安全標頭、登入限流）。

---

## [0.3.0] — 2026-09-29

原型系統（`leave-system/`）的第二輪安全性與健壯性強化。資料庫結構未變動，既有資料可直接沿用。

### Added ｜新增

- **安全回應標頭**：所有回應加上 `X-Content-Type-Options: nosniff`、`Referrer-Policy` 與基本
  `Content-Security-Policy`（允許本專案所需的 inline style / script）。
- **可選 Email 通知通道**：設定 `LEAVE_SMTP_*` 環境變數後，`notify()` 在寫入站內通知的同時額外寄信；
  發送失敗靜默處理，絕不影響請假主流程（預設關閉）。
- **通知「全部標為已讀」**（`/notifications/read`，POST + CSRF）：可一次清空未讀，未讀項在清單中以左側色條標示。
- 環境變數 `LEAVE_SMTP_HOST` / `LEAVE_SMTP_USER` / `LEAVE_SMTP_FROM` / `LEAVE_SMTP_PASS` /
  `LEAVE_SMTP_PORT` / `LEAVE_SMTP_TLS`：啟用可選 Email 通道。

### Changed ｜變更

- 冒煙測試由 49 項擴充至 **60 項**（新增安全標頭、文字長度上限、通知標為已讀、Email 通道預設關閉等檢查）。
- 開啟通知頁不再自動清除未讀，改由明確的「全部標為已讀」按鈕處理。
- 預設 `secret_key` 未以 `LEAVE_SECRET` 覆寫時，啟動即印出安全警告。

### Fixed ｜修正

- **自由文字缺少長度上限**：事由、審批意見、聯絡電話過長可能撐爆版面／儲存。現在分別設上限
  500 / 300 / 30 字（前端 `maxlength` 先擋一層，後端再校驗）。

### Security ｜安全性

- 回應層補齊 `X-Content-Type-Options`、`Referrer-Policy` 與 `Content-Security-Policy`，
  降低 MIME 嗅探、referrer 洩漏與 XSS 風險。

---

## [0.2.0] — 2026-09-29

原型系統（`leave-system/`）的安全性與完整性強化。資料庫結構未變動，既有資料可直接沿用。

### Added ｜新增

- **CSRF 防護**：所有 POST 表單（`登入`/`提交假單`/`審批`/`撤回`/`後台`/`修改密碼`）皆需帶 session 內的
  CSRF token，缺少或不符者請求直接拒絕且不寫入資料庫。
- **修改密碼**（`/password`）：所有角色可自行修改密碼；密碼至少 8 碼、需二次確認，
  更新後自動登出。
- **管理員重設密碼**（`/admin/users/<id>/reset-password`）：未填寫時自動產生隨機臨時密碼。
- **管理員編輯帳號**（`/admin/users/<id>/edit`）：可改姓名、院系、班級、Email 與導師歸屬
  （導師異動時最常需要）。
- **分頁**：`我的假單` 與 `全部假單` 每頁 20 筆，附上下頁導覽與總筆數。
- **表單試算**：提交頁即時預覽請假天數，並提示是否會送院系複核。
- **學年統計**：學生儀表板改顯示「本學年已核准天數」（學年自 9/1 起算）。
- **GitHub Actions CI**：每次 push / PR 自動執行冒煙測試。
- `LEAVE_DB`、`LEAVE_UPLOAD_DIR` 環境變數：可指向其他資料庫／上傳目錄，便於測試隔離。

### Changed ｜變更

- 冒煙測試改為**每次使用全新暫存資料庫**，不再污染 `leave_system.db`；
  檢查項目由 10 項擴充至 **49 項**。
- Session cookie 加上 `HttpOnly` 與 `SameSite=Lax`，登入成功時重設 session（防 session fixation）。
- 附件檔名加入隨機字串，避免 URL 被猜測枚舉。
- 提交頁的日期輸入加上 `min` / `max` 限制，瀏覽器端先擋一層。

### Fixed ｜修正

- **附件權限漏洞**：`/uploads/<file>` 原本只驗證「已登入」，任何學生都能下載他人的病假證明
  （屬個人敏感資料）。現在僅限本人、該生導師、同院系審批人與管理員。
- **可重複請假**：原本同一學生可在重疊區間提交多張假單。現在會阻擋並提示衝突的假單編號
  （已駁回／已撤回的假單不佔用區間）。
- **缺少日期合理性校驗**：新增單張假單 90 天上限，以及最多回溯補請 30 天。
- 通知已讀標記處重複 commit。

### Security ｜安全性

- 登入限流：同一 IP + 帳號 5 分鐘內連續失敗 8 次即暫時鎖定（進程內計數；
  多進程部署請改用 Redis）。

---

## [0.1.0] — 2026-09-28

- 初始版本：`leave-system/` Flask + SQLite 可執行原型（學生請假、兩級審批、通知、統計、CSV 匯出）。
- `saas/` 企業級設計提案包（PRD、架構與 API、資料與安全、UI 設計、路線圖與成本、PostgreSQL DDL）。
- `assignment/` 個人創意作業（約 1,030 字正文、10 頁簡報、3 張圖）。
- 加入 MIT License，並於 README 聲明 `assignment/` 僅供參考引用、不得作為他人作業提交。
