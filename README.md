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

步驟摘要：checkout → 若 `site/{今日}.html` 已存在、NIV 也有，且未 `force` 則**提早成功結束**（後面的 cron 省分鐘）→ 否則 Python 3.12 → `pip install -e .` → `daily-texts fetch` → commit／push `site/` → **再 `workflow_dispatch` 觸發 Pages 部署**（因為 `GITHUB_TOKEN` 的 push 不會自動觸發其他 workflow）。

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
