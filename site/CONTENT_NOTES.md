# 內容更新說明

| 要改的內容 | 位置 |
|---|---|
| 頁面標題、瀏覽器分頁標題 | `site/index.html` 的 `<h1 id="title">` 與 `<title>`；標題前的季別／月別由 `assets/dashboard.js` 的 `render()` 依篩選自動加上 |
| 各圖表標題、KPI 名稱 | `site/index.html` 各 `<section>` 內的 `<h2>` |
| 篩選條件（地區、代理商、季別、月別） | `site/index.html` 的 `.filters`；選項由資料自動產生，邏輯在 `assets/dashboard.js` 的 `buildFilters()`、`multiSelect()` |
| 剛開啟頁面時預設的季別 | `assets/dashboard.js` 的 `DEFAULT_SEASONS`（目前為 `2026 Q3`） |
| 地區篩選選單的排列順序 | `assets/dashboard.js` 的 `REGION_ORDER` |
| 授權類型顏色 | `assets/dashboard.js` 的 `CATEGORY_COLORS` |
| 地區顏色 | `assets/dashboard.js` 的 `REGION_COLORS` |
| 頁面主色、卡片顏色 | `assets/dashboard.css` 開頭的 `:root` 變數 |
| 版面配置（各區塊寬度、圖表高度） | `assets/dashboard.css` 的 Layout 區段 |
| 資料 | `site/data/data.csv`，不要手動編輯；請把 Excel 放到 `data/private/` 後執行根目錄的 `python clean_data.py` 重新產生 |
| 地區分組、IP 判斷、代理商整理規則 | 根目錄 `clean_data.py` 的 `REGION_GROUP`、`IP_KEYWORDS`、`IP_ALIAS`、`LICENSORS`、`AGENT_ALIAS` |

## 資料欄位（data.csv）

`case_id, start, end, month, season, region, country, city, category, subtype, ip, agent, agent_raw, name, week, link`

- `month`、`season` 可能有多個值，以「|」分隔（跨月活動在每個進行中的月份各算一筆）。
- `data.csv` 只包含公開活動資訊（活動名稱、代理商、公開連結），不含個人資料或帳密；通過 Cloudflare Access 驗證的訪客都能下載此檔。

## 外部套件（固定版本，cdnjs）

- ECharts 5.4.3
- PapaParse 5.4.1
- 字型：Google Fonts Noto Sans TC
