# IP&物販授權統計儀表板

以 HTML + ECharts 製作的靜態儀表板，可直接部署在 GitHub Pages。

## 檔案結構

```
index.html       儀表板頁面
data.csv         儀表板讀取的資料（由 clean_data.py 產生，不需手動編輯）
clean_data.py    從 Excel 整理出 data.csv
.gitignore       避免把原始 Excel 上傳到 GitHub
```

## 更新資料

1. 把最新的「2026年競業全亞活動案例.xlsx」放在和 clean_data.py 同一個資料夾。
2. 執行整理腳本（需要 pandas、openpyxl）：
   ```bash
   python clean_data.py                         # 預設整理 2026/01/01–2026/09/30
   python clean_data.py 2026-01-01 2026-12-31   # 改整理其他期間
   ```
3. 把新產生的 data.csv 上傳到 GitHub。Excel 已被 .gitignore 排除，不會被上傳。

## 整理規則

- **資料來源**：合併 11 張地區工作表（Taiwan、China、HK&Macau、Indonesia、Thailand、Vietnam、Singapore、Malaysia、Philippines、India、South Korea）。新增國家時，加到 `REGION_SHEETS`。
- **期間**：以「開始日期」為準，只保留指定區間內的活動；月份與季別也依開始日期計算。沒有開始日期的活動不會納入，腳本會列出來。
- **地區**：使用「地區 / Area」欄；空白時依工作表補上，未分組的國家（例如韓國）歸「其他」。
- **IP**：使用 IP_std，空白時改用 IP 欄。
- **代理商**：使用 Licensor_std，空白時用授權單位查「授權商對照」，仍空白則顯示「(空白)」。
- **類型／類型細項**：使用「類型」與「活動類別」欄；期間限定店併入快閃店，類型欄誤填為「商品/Merchandise」的歸 IP授權。

## 篩選器

- 地區、代理商：單選。
- 季別、月別：可多選；月別只會列出目前勾選季別內的月份。

## 本機預覽

直接雙擊 index.html 會讀不到 CSV（瀏覽器安全限制），請在資料夾內執行：

```bash
python -m http.server 8000
```

再開啟 http://localhost:8000

## 部署到 GitHub Pages

1. 在 GitHub 建立新的 repository，上傳 `index.html`、`data.csv`（clean_data.py、README.md、.gitignore 可一併上傳）。
2. 進入 Settings → Pages。
3. Source 選 `Deploy from a branch`，Branch 選 `main`、資料夾選 `/ (root)`，按 Save。
4. 約一兩分鐘後，網址會是 `https://<你的帳號>.github.io/<repo名稱>/`。

之後每次更新資料並 push，網站就會自動更新。

## 調整顏色

在 index.html 的 `<script>` 開頭可修改：
- `CATEGORY_COLORS`：授權類型的顏色
- `REGION_COLORS`：各地區長條的顏色
