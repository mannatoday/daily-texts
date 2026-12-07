# 摩拉維亞每日箴言（daily-texts）

**Moravian Daily Texts • 中文版**  
以神的話開始每一天


從本地資料集產生 [Moravian Daily Texts](https://www.moravian.org/the-daily-texts/) 的每日頁：經文來自 `verse_cache_2026.json`，中文禱文來自 `sources.csv` 的 `text_zh_excerpt`，並輸出 Markdown、HTML、純文字、JSON；可選擇產生靜態網站並部署到 GitHub Pages。

> 本專案為個人靈修整理用途，**非官方出版物**。

## 功能摘要

- 每日舊約／新約守望經文、禱文與讀經進度（經文選讀）來自資料集（`PROVIDER=dataset`）
- 經文：`verse_cache_2026.json`（每日發布設 `BIBLE_OFFLINE=true`，不打 Bible API）
- 中文禱文：`sources.csv` 的 `text_zh_excerpt`。沒有中文的日子保留原文，不連網翻譯
- 輸出：`output/{YYYY-MM-DD}/daily-text.{md,html,txt,json}`
- 靜態站：`site/`（每日頁、首頁、歷日檔案、關於頁）→ GitHub Pages。中文在既有網址，英文在 `en/`。
- 靜態站譯本切換（頁面右上，中文預設 RCUV、英文預設 NIV）：同一語言內以 `?version=` 切換經文，並以 localStorage 記住偏好

## 系統需求

- Python **3.11+**
- 可選：OpenAI 或 Anthropic API 金鑰，只給 `daily-texts draft-en-prayers` 起草英文禱文。每日發布不用。

## 安裝

```bash
git clone https://github.com/mannatoday/daily-texts.git
cd daily-texts

python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

pip install -e ".[dev]"
cp .env.example .env
```

編輯 `.env`。預設 `PROVIDER=dataset`。每日發布另設 `BIBLE_OFFLINE=true`，經文只讀快取。

## 使用方式

```bash
# 依資料集產生「今日」每日經文
daily-texts fetch

# 指定日期（須存在於 days CSV）
daily-texts fetch --date 2026-10-14

# 覆蓋既有 output
daily-texts fetch --force

# 同時寫入 GitHub Pages 用的 site/
PUBLISHERS=static_site daily-texts fetch --force

# 本機定時執行（可選；正式每日發布已改由 GitHub Actions）
daily-texts run-scheduler
```

### 輸出位置

| 路徑 | 說明 |
|------|------|
| `output/{YYYY-MM-DD}/daily-text.md` | Markdown |
| `output/{YYYY-MM-DD}/daily-text.html` | 可閱讀 HTML |
| `output/{YYYY-MM-DD}/daily-text.txt` | 純文字 |
| `output/{YYYY-MM-DD}/daily-text.json` | JSON API 風格資料 |
| `site/{YYYY-MM-DD}.html` | 靜態站每日頁（需 `static_site`） |
| `site/index.html` | 今日入口＋最近三天 |
| `site/today.html` | 最新一日經文的穩定網址（發布時複製最新 `{YYYY-MM-DD}.html`） |
| `site/archive.html` | 歷日檔案（全部日期） |
| `site/about.html` | 關於頁 |

## GitHub Actions：每日發布與 Pages

預設分支為 **`master`**。每日管線已移到 Actions，不再依賴本機 `run-scheduler`。

### 1. Daily Publish（抓取 → 產生站點 → push）

工作流程：[`.github/workflows/daily-publish.yml`](.github/workflows/daily-publish.yml)

| 觸發 | 說明 |
|------|------|
| `schedule`（cron） | 預設 `0 19 * * *`、`0 21 * * *`、`0 23 * * *`（UTC）＝台灣 03:00／05:00／07:00；可直接改 YAML 內 cron。GitHub 排程常會延遲（有時數小時） |
| `workflow_dispatch` | Actions 頁手動執行；可選 `force`、`expect_date` |

步驟摘要：checkout → 若 `site/{今日}.html` 已存在、NIV 也有，且未 `force` 則**提早成功結束**（後面的 cron 省分鐘）→ 否則 Python 3.12 → `pip install -e .` → `daily-texts fetch` → 用頁面上的 `share-card.js` 畫當日圖卡與 Open Graph 圖 → commit／push `site/` → **再 `workflow_dispatch` 觸發 Pages 部署**（因為 `GITHUB_TOKEN` 的 push 不會自動觸發其他 workflow）。

特性：

- **冪等**：今日頁已在 master 則 retry cron 跳過；內容未變則不 commit
- **禱文不翻譯**：中文來自資料集（`already_zh`）。沒有中文的日子保留原文，不連網。workflow 的「Prayer translation summary」只印狀態。
- **離線經文**：`BIBLE_OFFLINE=true`，正文來自 `verse_cache_2026.json`。補快取用一次 `daily-texts backfill`（那時才打 Bible API，依 `HTTP_MAX_RETRIES` 重試）
- 日期比對：`--expect-date`（台灣當日 `Asia/Taipei`）＋`--fail-on-skip`；資料集沒有該日則當次失敗、由後面的 cron 重試
- **排程標籤**：log／commit message 會標示 `schedule:0 19 * * *`、`schedule:0 21 * * *`、`schedule:0 23 * * *` 或 `manual`

### 2. Daily Watchdog（三次發布都失敗才告警）

工作流程：[`.github/workflows/daily-watchdog.yml`](.github/workflows/daily-watchdog.yml)

| 觸發 | 說明 |
|------|------|
| `schedule` | `0 5 * * *`（UTC）＝台灣 13:00，在 19:00／21:00／23:00 UTC 發布之後 |
| `workflow_dispatch` | 手動檢查；可選 `expect_date` |

檢查 `site/{今日}.html` 是否存在，且 `index.html` 有連到該日。失敗時 Actions 顯示紅燈；若已設定下方郵件 Secrets，會額外寄信。

### 3. Secrets（Settings → Secrets and variables → Actions）

| Secret | 用途 |
|--------|------|
| `MAIL_USERNAME` / `MAIL_PASSWORD` / `MAIL_TO` | Watchdog 失敗時寄信（三者都設才會寄） |
| `MAIL_FROM` / `MAIL_SERVER` / `MAIL_PORT` | 郵件可選；預設 from＝username、`smtp.gmail.com:465` |
| `ESV_API_KEY` / `API_BIBLE_API_KEY` | 只給 `daily-texts backfill` 補經文快取。每日發布設 `BIBLE_OFFLINE=true`，不使用 |
| `FB_PAGE_TOKEN` | 長期 Page access token，權限要有 `pages_manage_posts` 與 `pages_read_engagement`（若 App 還要求 `pages_show_list`，一併勾）。Secret。不要提交到 git。過期時 workflow 會失敗並在 log 寫明要換這一個 secret，GitHub 會寄失敗信 |
| `FB_PAGE_ID` | 粉專 id，可放 Secret 或 Variable。不設時用 `61597144709713`（`profile.php?id=61597144709713`）。乾跑會用 `GET /me?fields=id,name` 核對 token 是不是這個粉專 |

Repository variable（Settings → Secrets and variables → Actions → Variables，不是 Secret）：

| Variable | 用途 |
|----------|------|
| `FB_AUTOPOST_ENABLED` | 只有值剛好是 `true` 才會發文。未設定時排程不發文。乾跑仍用 `GET /me` 檢查 token，不發文 |

`OPENAI_API_KEY` 與 `ANTHROPIC_API_KEY` 不再給每日發布使用。本機 `draft-en-prayers` 仍會讀這兩個環境變數。未設定郵件 Secrets 時，Watchdog 只讓 workflow 失敗（可搭配 GitHub 失敗通知）。

### 4. GitHub Pages 部署（不變）

1. Repo **Settings → Pages → Source: GitHub Actions**
2. Daily Publish push `site/` 後，由 [`.github/workflows/pages.yml`](.github/workflows/pages.yml) 自動部署
3. 亦可本機產生後手動推送：

```bash
PUBLISHERS=static_site daily-texts fetch --force
git add site/
git commit -m "Update daily texts site"
git push origin master
```

站點說明：[`site/README.md`](site/README.md)  
公開網址範例：`https://mannatoday.github.io/daily-texts/`

### 5. Facebook 自動發文（預設關閉）

工作流程：[`.github/workflows/facebook-autopost.yml`](.github/workflows/facebook-autopost.yml)

圖卡與瀏覽器「分享圖片」同一支 `share-card.js`：淺色、舊約＋新約、1080×1350，中文用和合本（圖卡預設的公有領域譯本，不是頁面上預設的和合本修訂版）。Open Graph 圖是 1200×630，給 Facebook 連結預覽與 LINE；直式圖卡裁成橫圖會切到經文，所以預覽圖另外排版，仍用同一套斷行。

發文打官方 Graph API：`POST /{page-id}/photos`，`published=false` 加上 `scheduled_publish_time`，排在台灣時間 06:00。每次涵蓋接下來還趕得上的三個早晨（至少還有 15 分鐘），所以 GitHub cron 晚到也不會錯過已經排好的那幾天。同一天不發第二次：`data/fb_schedule.json` 記下 post id，也會對一下粉專上已排程與已發出的文案網址。

Caption 是中文：日期、兩節出處、一句「今天的舊約與新約箴言。」、當日頁面（`?utm_source=facebook&utm_medium=social&utm_campaign=daily_post`）、和合本與 © Evangelische Brüder-Unität – Herrnhuter Brüdergemeine，以及一個 hashtag `#摩拉維亞每日箴言`。經文在圖上，不重複進文案。

乾跑：Actions → Facebook Auto-post → Run workflow，`dry_run` 維持預設 true。它會打唯讀的 `GET /me?fields=id,name`，確認 token 屬於這個粉專、還沒過期；若 Facebook 允許，再打 `debug_token` 印出到期時間（`expires_at` 為 0 表示長期 token 不過期）。不會發文。產物裡有 PNG、caption，以及 token 檢查結果。Token 沒設、過期、或不是這個粉專，workflow 會失敗。

打開自動發文：確認 master 已包含 2026 年 12 月經課修正（pull request #29，`cursor/december-2026-lectionary-1312`）之後，把 variable `FB_AUTOPOST_ENABLED` 設成 `true`，再手動跑一次並把 `dry_run` 改成 false。在那之前不要打開。這條分支不改經課資料。

Token 無效或過期時，這支 workflow 會失敗，log 以 `::error::` 寫明要更新 `FB_PAGE_TOKEN`。

### 自己的裝置不計入統計

公開站以 Google Analytics（`G-KK8K4PQW21`）計算匿名使用次數：頁面瀏覽，以及完成當天、存下默想、匯出備份、打開日曆、切換語言或譯本、分享。默想內容不會送出。

在自己的手機或電腦上，打開任一頁並在網址加上 `?notrack=1`，例如 `https://mannatoday.github.io/daily-texts/?notrack=1`。這台瀏覽器會記住，之後不再載入統計，頁面上會短暫顯示已停止。要恢復，打開任一頁加上 `?notrack=0`。

## 設定重點

完整變數見 [`.env.example`](.env.example)。

| 變數 | 說明 |
|------|------|
| `PROVIDER` | 預設 `dataset`。可改 `moravian_html` 從 Moravian 網頁抓當日（不走每日發布）。 |
| `FORMATS` | 預設 `markdown,html,text,json` |
| `PUBLISHERS` | `null` 或 `static_site` |
| `SITE_DIR` | 靜態站目錄，預設 `./site` |
| `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` | 只給 `draft-en-prayers`。每日發布不讀。 |
| `SCHEDULE_TIMEZONE` / `SCHEDULE_HOUR` / `SCHEDULE_RETRY_HOURS` | 本機 `run-scheduler` 排程（可選） |
| `HTTP_MAX_RETRIES` / `HTTP_RETRY_BACKOFF_SECONDS` | HTTP 重試（預設 3 次、1s 指數退避） |

## 架構（簡述）

Clean Architecture（ports & adapters）：

```text
Provider (dataset) → BibleService (verse cache) → Formatters → output/
                                                      └→ StaticSitePublisher → site/
```

沒有中文禱文時，管線保留原文，不連網。`draft-en-prayers` 是另一條指令，用 OpenAI 或 Anthropic 起草英文禱文，不在每日發布裡。

## 測試

```bash
pytest
```

## 版本紀錄

見 [CHANGELOG.md](CHANGELOG.md)。

## 授權與出處（請注意）

對外公開前請自行確認：

1. Moravian / IBOC 內容使用條款（必要時聯繫 [moravianiboc@mcnp.org](mailto:moravianiboc@mcnp.org)）
2. 聖經譯本／FHL 授權：[信望愛版權說明](https://www.fhl.net/main/fhl/fhl8.html)
3. 站內已標示非官方整理；正式轉載或商業用途請洽原文出版單位

**資料來源**

- 官方德文《Die Losungen》：[Evangelische Brüder-Unität – Herrnhuter Brüdergemeine](https://www.herrnhuter.de/) · [www.losungen.de](https://www.losungen.de/)
- 英文版每日內容：[Moravian Daily Texts](https://www.moravian.org/the-daily-texts/)
- 中文經文：FHL Bible API（`version=rcuv` 等）
- 讀經連結：Bible Gateway（和合本 `CUV`）
