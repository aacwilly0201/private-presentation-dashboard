"""
把「2026年競業全亞活動案例.xlsx」的 11 張地區工作表合併，整理成儀表板用的 data.csv

用法：
    python clean_data.py                               # 預設：2026/01/01–2026/09/30
    python clean_data.py 2026-01-01 2026-12-31         # 指定活動開始日期區間
    python clean_data.py 2026-01-01 2026-12-31 其他檔名.xlsx

資料來源：REGION_SHEETS 列出的工作表（欄位格式相同：類型、活動類別、開始日期、IP_std、Licensor_std…）
輸出欄位與數值寫法沿用網站目前的 data.csv，因此不需要修改 index.html。
月份與季別一律以「開始日期」為準，只保留落在指定區間內的活動。
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
DEFAULT_FILE = "2026年競業全亞活動案例.xlsx"
DEFAULT_START, DEFAULT_END = "2026-01-01", "2026-09-30"

# 要合併的地區工作表；之後新增國家時加在這裡
REGION_SHEETS = ["Taiwan", "China", "HK&Macau", "Indonesia", "Thailand", "Vietnam",
                 "Singapore", "Malaysia", "Philippines", "India", "South Korea"]

# 地區：依工作表分組（寫法沿用網站目前的格式）；沒列出的工作表（例如 South Korea）歸「其他」
REGION_BY_SHEET = {
    "Taiwan": "台港澳 / TW", "HK&Macau": "台港澳 / TW", "China": "大陸 / China",
    "Indonesia": "東南亞 / SEA", "Thailand": "東南亞 / SEA", "Vietnam": "東南亞 / SEA",
    "Singapore": "東南亞 / SEA", "Malaysia": "東南亞 / SEA", "Philippines": "東南亞 / SEA",
    "India": "南亞 / India",
}
REGION_OTHER = "其他 / Others"

# 國家：工作表名稱 → 網站目前的國家寫法
COUNTRY_BY_SHEET = {
    "Taiwan": "台灣(TW)", "China": "大陸(CN)", "HK&Macau": "香港(HK)", "Indonesia": "印尼(ID)",
    "Thailand": "泰國(TH)", "Vietnam": "越南(VN)", "Singapore": "新加坡(SG)", "Malaysia": "馬來西亞(MY)",
    "Philippines": "菲律賓(PH)", "India": "印度(IN)", "South Korea": "韓國(KR)",
}

# 類型：Excel 寫法 → 網站目前的寫法
CATEGORY_ALIAS = {
    "物販/Goods": "物販/Goods",
    "IP授權/IP Licensing": "IP授權/IP License",
    "商品/Merchandise": "IP授權/IP License",   # 類型欄誤填為活動類別的情況
}
# 類型細項：取「/」前的中文（例：快閃店/Pop Up Store → 快閃店），再套用下列合併
SUBTYPE_ALIAS = {"期間限定店": "快閃店"}

COL = {
    "area": "地區 / Area", "category": "類型 / Category", "subtype": "活動類別 / Activity Category",
    "start": "開始日期 / Start Date", "end": "結束日期 / End Date", "ip": "IP",
    "name": "活動名稱 / Activity Name", "location": "地點 / Location", "organizer": "主辦方 / Organizer",
    "licensor": "授權單位 / Authorized unit (Licensor)", "link": "活動連結 / Activity link",
    "ip_std": "IP_std", "licensor_std": "Licensor_std", "city": "縣市", "ip_type": "ip類型",
}


def text(v):
    return "" if pd.isna(v) else str(v).strip()


def load_map(xls, sheet):
    if sheet not in xls.sheet_names:
        return {}
    m = pd.read_excel(xls, sheet).dropna()
    return {str(a).strip().lower(): str(b).strip() for a, b in zip(m.iloc[:, 0], m.iloc[:, 1])}


def main():
    args = sys.argv[1:]
    start = pd.Timestamp(args[0] if len(args) > 0 else DEFAULT_START)
    end = pd.Timestamp(args[1] if len(args) > 1 else DEFAULT_END)
    xls = pd.ExcelFile(HERE / (args[2] if len(args) > 2 else DEFAULT_FILE))
    licensor_map = load_map(xls, "授權商對照")   # Licensor_std 空白時，用原始授權單位查這張表

    frames = []
    for s in REGION_SHEETS:
        if s not in xls.sheet_names:
            print(f"找不到工作表「{s}」，略過")
            continue
        frames.append(pd.read_excel(xls, s).assign(_sheet=s))
    raw = pd.concat(frames, ignore_index=True)

    raw["_start"] = pd.to_datetime(raw[COL["start"]], errors="coerce")
    raw["_end"] = pd.to_datetime(raw[COL["end"]], errors="coerce")
    no_date = raw[raw["_start"].isna() & raw[COL["name"]].notna()]
    df = raw[(raw["_start"] >= start) & (raw["_start"] <= end)]

    out = []
    for _, r in df.iterrows():
        sheet = r["_sheet"]
        category = text(r[COL["category"]])
        subtype = text(r[COL["subtype"]]).split("/")[0].strip()
        raw_lic = text(r[COL["licensor"]])
        licensor = text(r[COL["licensor_std"]]) or licensor_map.get(raw_lic.lower(), raw_lic)
        out.append({
            "start": r["_start"].strftime("%Y/%m/%d"),
            "end": "" if pd.isna(r["_end"]) else r["_end"].strftime("%Y/%m/%d"),
            "month": r["_start"].strftime("%Y/%m"),
            "season": f"{r['_start'].year} Q{r['_start'].quarter}",
            "region": REGION_BY_SHEET.get(sheet, REGION_OTHER),
            "country": COUNTRY_BY_SHEET.get(sheet, sheet),
            "city": text(r.get(COL["city"])),
            "category": CATEGORY_ALIAS.get(category, category) or "(空白)",
            "subtype": SUBTYPE_ALIAS.get(subtype, subtype) or "(空白)",
            "ip": text(r[COL["ip_std"]]) or text(r[COL["ip"]]) or "(空白)",
            "agent": licensor or "(空白)",
            "agent_raw": raw_lic,
            "name": text(r[COL["name"]]),
            "week": "",
            "link": text(r[COL["link"]]),
        })

    out.sort(key=lambda x: (x["start"], x["country"]))
    fields = ["start", "end", "month", "season", "region", "country", "city", "category",
              "subtype", "ip", "agent", "agent_raw", "name", "week", "link"]   # 與網站目前的 data.csv 相同
    result = pd.DataFrame(out, columns=fields)
    result.insert(0, "case_id", [f"C{i:04d}" for i in range(1, len(result) + 1)])
    result.to_csv(HERE / "data.csv", index=False, encoding="utf-8-sig")

    print(f"完成：{start:%Y/%m/%d}–{end:%Y/%m/%d} 共 {len(result)} 筆 → data.csv")
    print(result["region"].value_counts().to_string())
    blank = result[result["agent"] == "(空白)"]
    if len(blank):
        print(f"\n授權單位空白：{len(blank)} 筆（可在 Excel 補上 Licensor_std）")
    if len(no_date):
        print("\n以下活動沒有開始日期，未納入：")
        for _, r in no_date.iterrows():
            print(f"  - [{r['_sheet']}] {text(r[COL['name']])}")


if __name__ == "__main__":
    main()
