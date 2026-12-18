# Changelog

本專案遵循 [Keep a Changelog](https://keepachangelog.com/zh-TW/1.1.0/) 精神，版本號採 [Semantic Versioning](https://semver.org/lang/zh-TW/)。

## [Unreleased]

### Changed

- 2027 年 2 月的今日禱文（2/1–2/7、2/9–2/28，共 27 天）改用使用者提供的公版詩歌：中文為使用者提供的代譯，原文照錄；英文為同一節的公版詩歌原文，並註明作者（譯本註明譯者）。原本 2 月多用自編禱文，2/16（趙紫宸禱文，與 2026-10-01 重複）與 2/24（耶穌恩友，與 2026-11-29 重複）也一併換掉。2/8 暫不更動：候選詩歌 Saviour, Like a Shepherd Lead Us 已用於 2026-11-05。舊的自編禱文資料仍保留在 sources.csv，只是不再排入日期。2 月日期頁尚未建置，會由 Daily Publish 預建，因此 site/ 不變。
- 2026-12-17 的中文今日禱文（tx-wordofgod-lantern，〈神聖之道〉O Word of God Incarnate）與 2026-12-20 的中文今日禱文（tx-foundation-rest，〈教會唯一的根基〉The Church's One Foundation）換成使用者提供的新譯文，並保留分行（12/17 五行、12/20 四行）。中文頁的禱文原本不會保留換行，現在和英文頁一樣保留（`p.prayer` 使用 `white-space: pre-line`）。英文禱文、出處與經文不變；這兩個禱文編號分別只用在 12/17 與 12/20。重新產生 12/17 與 12/20 的中英文頁，og:image 維持 .png，首頁與 today.html 不動，並更新 `site/` 與 `sw.js` 快取名稱。
- 首頁（中英文）和 today.html 改成在開啟時依**讀者裝置的當地日期**顯示當天內容，不再等 Daily Publish 把靜態頁換到新的一天。日期頁已預建在前面，所以任何時區都不需要等：`local-date.js` 取「不晚於裝置日期的最新已建置日」；首頁若靜態內容不是那一天，就換成當天的日期、兩節經文和「最近三天」，「開始今日靈修」直接連到當天日期頁；today.html 若不是那一天，就轉到當天日期頁。靜態內容仍停在台灣當天，作為沒有 JavaScript 的讀者和搜尋引擎的備援。這樣阿們、連續天數、熱圖、降臨節星星（都用裝置日期）和首頁顯示的是同一天，美洲與歐洲的讀者不會在台灣午夜之後提早看到隔天的內容。`local-date.js` 的首頁文字只保留建置日前 5 天到最後建置日，不會隨網站變大。已安裝或離線的 App 跨過**讀者自己的午夜**後，回到畫面時（或開啟中每分鐘檢查）會重新載入；只在首頁和 today.html 啟用，輸入框有焦點時不重新載入。日曆仍隱藏讀者當天之後的日子。
- Daily Publish 每次執行都會補建未來 21 天內尚未建置的日期頁（`scripts/build_ahead.py`，遇到尚未選定禱文的日子就停止，不提前發布「待補」的日子），並為新頁產生分享圖與 OG 圖；已存在的日子不重建，重跑不會改變內容。即使當天已發布，也會補齊預建頁並把靜態首頁／today 更新到台灣當天。另加 04:00、10:00 UTC 兩次排程。預先建置 2027-01-01 至 01-07 的中英文日期頁與圖片。

- 2027-01-09 的禱文原本與 12/15 重複（以弗冷禱文），改用詩歌庫的 hh-faber-mercy〈廣大慈悲歌〉：「救主歡迎悔罪人們…」。英文用 Faber 原詞第 6 節（對照 1861 年 Hymns 掃描頁），並加上詩行分行。
- 英文禱文（2026-12-15 至 2027-01-31）依校對結果修正：原本標為「Adapted prayer」的 12/15、12/16、12/21、12/23、12/26、12/28、12/30、01/07、01/09，英文改為貼合同頁中文的翻譯或公版英譯，並註明出處（已審定的出處會取代固定的「Adapted prayer」標籤）。詩歌用字對照公版來源：12/20「for evermore」、01/04「Doth seek」、01/06「Evermore」、01/10「ye」、01/11「Heav'n,」、01/15「doth tend」。12/17 英文只保留中文所譯的八行。一月的英文詩歌加上詩行分行，英文頁的禱文保留換行。重新產生 12/15–12/31 已建置的頁面，同步 `site/` 與 `sw.js` 快取名稱，並新增測試。中文禱文與經文不變。
- 日期頁「默想」下方的「如何把這個網站變成手機 App」連結，原本只有 iPhone／iPad 看得到，現在 Android 手機（包括 Facebook、Instagram 內建瀏覽器）也會顯示；已經從主畫面開啟時不顯示，桌機仍然不顯示。安裝說明頁的 Android 段落加上一句：從 Facebook 或 Instagram 開啟時，先用選單「在 Chrome 中開啟」。同步更新 `site/` 的副本與 `sw.js` 快取名稱，並新增測試。
- Facebook 每日貼文的說明文字：在當天日期頁的連結下方，加一行「📲 加到手機主畫面，每天早上一點就打開：」，下一行是安裝說明頁 install.html 的連結（utm_campaign=daily_post_install）。連結本來就指向當天的日期頁（含 UTM），其餘內容不變。已經排程的貼文不會跟著改。
- 新增「降臨節星星」說明頁 `advent-star.html`（中文）與 `en/advent-star.html`（英文）：星星（赫恩胡特星、摩拉維亞之星）的由來、本站星星怎麼玩、為什麼是示意設計。已加入 sitemap 與離線快取，並從關於頁和星星下方的「這顆星星的由來 →」連過去。
- 關於頁開頭加上兩三句摘要，直接回答「這是什麼」。修正起源：1728 年 5 月 3 日的第一句 Losung 是聖詩詩節，不是聖經經文；1731 年版是「書名頁」引用耶利米哀歌 3:22–23；「每天的聖經章節仍在赫恩胡特選定」改為「每年的每日經文仍在德國赫恩胡特預先選定」，並補上守望經文提前數年抽籤的說明；語言數改為「五十多種」。更新 `site/` 與 `sw.js` 快取名稱，新增測試。
- 「更多」頁（中文與英文）新增「追蹤 Facebook 粉絲專頁」一列，連到 Facebook 粉絲專頁「摩拉維亞每日箴言｜中文整理」，在新分頁開啟。圖示是頁內的 SVG，沒有載入 Facebook 的外掛或追蹤碼。同步更新 `site/more.html`、`site/en/more.html` 與 `sw.js` 的快取名稱，並新增測試確認連結存在。
- 修正新版網站圖示：十字架下方的兩條書頁弧線原本上下顛倒，現在改回和舊圖示相同的方向（從中間書脊往兩側往上揚），線條粗細、大小和顏色不變。重新產生所有尺寸的圖示，`?v=` 從 6 升到 7，`site/` 與 `sw.js` 快取名稱一併更新。
- 網站圖示（favicon）改畫得更粗、更大，小尺寸也看得清楚，並新增 `favicon.svg`、`favicon.ico`（內含 16／32／48）和 `icon-48.png`、`icon-96.png`。每一頁的 `<head>` 都宣告 SVG、ICO、48／96／192 PNG 和 apple-touch-icon，`?v=` 從 5 升到 6；`site.webmanifest` 也加入新尺寸。Google 搜尋結果的圖示是以主機名稱為單位，還需要在 `mannatoday.github.io` 根目錄放同一組圖示。
- Aa 閱讀設定裡的外觀切換：原本是一顆循環按鈕（自動 → 深色 → 淺色），而且那一列被拉寬、按鈕只有 36px 高。現在改成「自動｜淺色｜深色」三顆並排的按鈕，一按就選到；每顆至少 44×44px，目前選的那顆有金色底和框，並以 `aria-pressed` 標示。文字大小 A−／A+ 放在上一列，面板寬度改成貼合內容。
- 讓年度紀錄熱圖真正上線：把 `site/practice.js`、`site/styles.css` 更新成目前的原始檔，並更新 `site/sw.js` 的快取名稱。另外修正發布流程：年底前的每日頁都已預先產生，每日發布多半只會把首頁往前推（`roll-front`），而這一步以前不會更新共用檔案；現在 `roll-front` 也會重新寫入 `practice.js`、樣式表等共用檔案。新增測試確認 `roll-front` 會更新共用檔案，以及 `site/` 的共用檔案和原始檔一致。
- 中文主畫面與 PWA 名稱統一為「摩拉維亞每日箴言」：`site.webmanifest` 的 `name` 與 `short_name`、繁體中文頁的 `apple-mobile-web-app-title` 與 `application-name`，以及安裝說明裡的圖示名稱。英文頁維持 Daily Texts。
- 關於、隱私與版權來源、加到手機主頁的返回連到「更多」。隱私與版權來源不再說明使用次數。

### Added

- 降臨節星星也放在首頁今日卡、默想本和每日頁（精簡版，不顯示說明文字）；每頁最多一顆，日曆頁仍是完整版。
- 日曆頁的降臨節星星（只在 12 月 1 日到 25 日顯示）：24 道光對應 12 月 1 日到 24 日，讀過的那天就亮起來；12 月 25 日讀過則中心亮起。會補亮過去的日子，未到的日子即使有紀錄也不亮。樣式是示意的 24 射線加中心，並非赫恩胡特星的精確幾何，正式使用前請對照官方圖片。純邏輯在 `practice.js` 的 `advent:begin`／`advent:end` 之間，`tests/unit/test_advent.py` 測試。
- 日曆頁的年度紀錄熱圖：日曆頁上方有「月｜年」切換，預設仍是月曆；切到「年」會看到最近 365 天（或從第一個有頁面的日子起）的方格圖，每天一格，週日起算，分「未讀」「已讀」「有默想」三種金色深淺，深色模式用另一組色。上方有一行摘要（今年讀了幾天、本月幾天、默想幾則），沒讀的日子只是淡色格，不顯示連續中斷。點一格回到那天，沒有頁面的日子不能點。只用瀏覽器裡已有的讀經與筆記紀錄，不新增儲存、不新增分析事件，備份格式與隱私說明不變。純邏輯在 `practice.js` 的 `heatmap:begin`／`heatmap:end` 之間，`tests/unit/test_heatmap.py` 用 node 測試。
- 每日圖卡與 Open Graph 圖：發布時用瀏覽器同一支 `share-card.js` 畫 1080×1350 圖卡，以及 1200×630 的當日預覽圖。日期頁與 `today.html` 的 `og:image`／`twitter:image` 指向該日的圖。首頁等其餘頁面仍用 `og.png`。
- Facebook 粉專排程（預設關閉）：`facebook-autopost.yml` 以 Graph API `POST /{page-id}/photos` 排到台灣時間 06:00。Secret `FB_PAGE_TOKEN` 是長期 Page token。`FB_PAGE_ID` 可放 secret 或 variable，不設時用 `61597144709713`。Variable `FB_AUTOPOST_ENABLED=true` 才發文。乾跑仍打 `GET /me` 與可用的 `debug_token` 檢查 token，但不發文。2026 年 12 月經課修正（#29）已在 master；確認 dry run 之前不要打開自動發文。
- 分享圖卡：分享鈕開一個面板，可分享連結、複製文字，或在瀏覽器裡畫一張圖。圖卡預設 1080×1350（另有 9:16），淺色或深色，內容可選舊約、舊約加新約，或再加上短禱文。預設用公有領域譯本（和合本、KJV）；改用目前的譯本時，有版權的譯本只放節錄並附版權行。手機可把圖片交給系統分享，桌機則下載 PNG。
- 靜態站使用次數：完成當天、存下默想、匯出備份、打開日曆會送出不含內容的計數。網址加上 `?notrack=1` 後，這台裝置不再載入 Google Analytics；`?notrack=0` 恢復。
- 靜態站中英分頁：中文留在既有網址，英文在 `/en/`。每頁有該語言的 `<html lang>`、標題、描述與經文正文，以及 canonical 與 hreflang（`zh-Hant`、`en`、`x-default`）。`today.html` 的 canonical 指向當日日期頁，不進 sitemap。

### Removed

- 每日發布不再翻譯中文禱文。OpenAI、Anthropic、本機 Ollama 翻譯器與 `TRANSLATORS` 鏈已移除；沒有中文的日子保留原文。`draft-en-prayers` 仍用 OpenAI／Anthropic 起草英文禱文。
- 未實作的 email provider，以及 email／line／telegram／website publisher stub。

### Planned

- 授權合規閘道（`REQUIRE_LICENSE_ACK`）與正式 attribution

---

## [0.2.0] — 2026-10-22

### Added

- 每日頁分享舊約、新約與今日禱文：手機用系統分享，電腦則複製到剪貼簿。三節放在同一塊，分享鈕是這塊的頁腳。
- GitHub Actions 每日發布工作流程（`.github/workflows/daily-publish.yml`）：cron + 手動觸發，產生 `site/` 後 commit／push 至 `master`；run／commit 標示 schedule 來源
- Daily Watchdog（`.github/workflows/daily-watchdog.yml`）：兩次 publish 之後檢查當日頁；失敗可選 SMTP 寄信
- HTTP 請求重試（`HTTP_MAX_RETRIES`／`HTTP_RETRY_BACKOFF_SECONDS`）用於 Moravian、FHL、Google Translate
- CLI：`--expect-date`、`--fail-on-skip`（供 CI 使用）
- 靜態站多譯本守望經文：fetch 時向 FHL 查 CUV／RCUV／CNVT／CSBT，嵌入 `day-data`；頁面以 `?version=`＋picker＋localStorage 切換內文（預設 RCUV）
- 首頁「最近三天」＋獨立 `archive.html` 歷日檔案；每日頁導覽改為「首頁」
- 主日「本週守望經文」（Watchword for the week）：解析、多譯本中文化並顯示於 HTML／Markdown／純文字／JSON 輸出

### Changed

- 「今日禱告」改稱「今日禱文」
- Daily Publish 新增 14:00 UTC（太平洋 07:00 PDT／06:00 PST）排程，讓當日頁在清晨自動產生；09:00／11:00 PDT 改為重試

### Fixed

- Moravian 解析：主日版面（教會年／Watchword for the week）不再誤把非經文段當 OT／NT；改以 BibleGateway 連結定位守望經文
- 經文參考中文化支援逗號分段（如 `Psalm 145:8-9,14-21` → `詩篇 145:8–9,14–21`）

---

## [0.1.0] — 2026-08-01

首個可用的中文每日經文管線與靜態站。

### Added

- Moravian HTML sidebar Provider：抓取當日日期、舊約／新約、禱告、詩篇與讀經進度
- FHL RCUV 經文查詢；支援經節範圍與逗號經節（如 `Galatians 5:16,17`）
- 經文參考中文化（含跨章範圍）；經文選讀連結 Bible Gateway 和合本（`CUV`）
- 禱告翻譯複合鏈：Local（Ollama）→ OpenAI → Anthropic → Google → Fallback
- 輸出格式：Markdown、HTML、純文字、JSON（`output/{date}/`）
- 純文字／各格式中文日期標題（如 `2026 年 8 月 1 日（星期六）`）與【經文選讀】區塊
- `StaticSitePublisher`：`site/{YYYY-MM-DD}.html`、`index.html`、`about.html`、`styles.css`
- 靜態站閱讀體驗：前後日導覽、歷日檔案、關於頁、深色模式與列印樣式、無障礙 skip link
- GitHub Actions Pages 部署（`.github/workflows/pages.yml`，分支 `master`）
- CLI：`daily-texts fetch`、`daily-texts run-scheduler`（含日期重試時段）
- Publisher stub：`line`、`email`、`telegram`、`website`；預設 `null`

### Notes

- 品牌名稱：**摩拉維亞每日箴言**（Moravian Daily Texts • 中文版）
- 本版本以個人靈修／開發用途為主；對外發布前請確認內容與譯本授權

[Unreleased]: https://github.com/mannatoday/daily-texts/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/mannatoday/daily-texts/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/mannatoday/daily-texts/releases/tag/v0.1.0
