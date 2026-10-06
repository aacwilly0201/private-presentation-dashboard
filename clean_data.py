"""
把 data/private/「2026年競業全亞活動案例.xlsx」整理成儀表板用的 site/data/data.csv

用法：
    python clean_data.py                                   # 預設：2026/01/01–2026/09/30（Q1–Q3）
    python clean_data.py 2026-10-01 2026-12-31             # 指定整理區間
    python clean_data.py 2026-07-01 2026-09-30 其他路徑.xlsx

讀取的工作表：
    每周追蹤-物販   記錄週次、區域、城市、活動名稱、活動種類、主辦方&授權商、活動開始日期、活動結束日期、連結
    每周追蹤-IP     週次、區域、IP、商品、授權商、活動開始日期、活動結束日期、連結
    授權商對照      原始名稱 → 統一名稱（代理商）
    IP對照表        原始名稱 → 統一名稱（IP）

收錄活動期間和指定區間有重疊的活動（例如區間前就開始、延續到區間內的活動也收）。
月份與季別依活動期間計算：活動橫跨幾個月就每個月各算一筆（例如 7/20–8/10 在 7 月、8 月都算），
多個月份以「|」分隔，例如 month=2026/07|2026/08；只算落在區間內的月份，沒有結束日期的只算開始月。
"""
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
DEFAULT_FILE = HERE / "data/private/2026年競業全亞活動案例.xlsx"   # data/private/ 不會上傳到 GitHub
OUTPUT = HERE / "site/data/data.csv"
DEFAULT_START, DEFAULT_END = "2026-01-01", "2026-09-30"

# ---------------------------------------------------------------
# 1. 地區分組：國家 → 儀表板上的地區
# ---------------------------------------------------------------
REGION_GROUP = {
    "台灣": "台港澳 / TW", "香港": "台港澳 / TW", "澳門": "台港澳 / TW",
    "大陸": "大陸 / China",
    "印尼": "東南亞 / SEA", "馬來西亞": "東南亞 / SEA", "泰國": "東南亞 / SEA",
    "新加坡": "東南亞 / SEA", "菲律賓": "東南亞 / SEA", "越南": "東南亞 / SEA",
    "印度": "南亞 / India",
}
REGION_OTHER = "其他 / Others"          # 不在上表的國家（韓國、美國、法國、跨區…）

# ---------------------------------------------------------------
# 2. 物販表沒有 IP 欄位，用活動名稱裡的關鍵字判斷
#    由上往下比對，先符合的優先；比較特定的關鍵字要放前面
# ---------------------------------------------------------------
IP_KEYWORDS = [
    ("繽紛舞台", "世界計畫"),
    ("布丁狗", "布丁狗"),
    ("Sanrio", "三麗鷗"), ("三麗鷗", "三麗鷗"), ("Hello Kitty", "三麗鷗"), ("Cinnamoroll", "三麗鷗"),
    ("蠟筆小新", "蠟筆小新"),
    ("柯南", "名偵探柯南"),
    ("HUNTER×HUNTER", "獵人"),
    ("動物方程市", "動物方程市"),
    ("航海王", "航海王"),
    ("貓福珊迪", "貓福珊迪"),
    ("咒術迴戰", "咒術迴戰"), ("Jujutsu Kaisen", "咒術迴戰"),
    ("Ouran", "櫻蘭高校男公關部"), ("櫻蘭", "櫻蘭高校男公關部"),
    ("動物森友會", "集合啦！動物森友會"),
    ("SNOOPY", "史努比"), ("史努比", "史努比"),
    ("科學小飛俠", "科學小飛俠"), ("凡爾賽玫瑰", "凡爾賽玫瑰"), ("真珠美人魚", "真珠美人魚"),
    ("Sirotan", "Sirotan"),
    ("CookieRun", "CookieRun 薑餅人"),
    ("麵包超人", "麵包超人"),
    ("火影忍者", "火影忍者"),
    ("排球少年", "排球少年"),
    ("NIJISANJI", "NIJISANJI"),
    ("頭文字D", "頭文字D"),
    ("我的英雄學院", "我的英雄學院"),
    ("異環", "異環"),
    ("藥師少女", "藥師少女的獨語"),
    ("鳴潮", "鳴潮"),
    ("藍色監獄", "藍色監獄"),
    ("超人力霸王", "超人力霸王"),
    ("CHIIKAWA", "吉伊卡哇"), ("吉伊卡哇", "吉伊卡哇"),
    ("守護甜心", "守護甜心"),
    ("REBORN", "家庭教師"),
    ("Ave Mujica", "BanG Dream!"), ("BanG Dream", "BanG Dream!"),
    ("初音未來", "初音未來"),
    ("鏈鋸人", "鏈鋸人"),
    ("TOGENASHI", "少女樂隊的吶喊"), ("GIRLS BAND CRY", "少女樂隊的吶喊"), ("少女樂隊的吶喊", "少女樂隊的吶喊"),
    ("犬夜叉", "犬夜叉"),
    ("魔法少女小圓", "魔法少女小圓"),
    ("小小谷努咪", "小小谷努咪"),
    ("尋找滿月", "尋找滿月"),
    ("Love Live", "Love Live!"),
    ("網球王子", "網球王子"),
    ("夢色蛋糕師", "夢色蛋糕師"),
    ("怪盜聖少女", "怪盜聖少女"),
    ("EVANGELION", "新世紀福音戰士"), ("EVA ", "新世紀福音戰士"),
    ("最想被擁抱的男人", "我讓最想被擁抱的男人給威脅了"),
    ("我推的孩子", "我推的孩子"),
    ("WIND BREAKER", "WIND BREAKER"),
    ("神劍闖江湖", "神劍闖江湖"),
    ("天官賜福", "天官賜福"),
    ("mofusand", "貓福珊迪"),
    ("光逝去的夏天", "光逝去的夏天"),
    ("我在意的對象", "我在意的對象並不是男人"),
    ("怪獸8號", "怪獸8號"),
    ("我獨自升級", "我獨自升級"),
    ("二十世紀電氣目錄", "二十世紀電氣目錄"),
    ("小甜甜", "小甜甜"),
    ("東京卍", "東京卍復仇者"),
    ("哈利波特", "哈利波特"),
    ("孤獨搖滾", "孤獨搖滾！"),
    ("牡蠣寶寶", "牡蠣寶寶"),
    ("全知讀者", "全知讀者視角"),
    ("迷宮飯", "迷宮飯"),
    ("東京喰種", "東京喰種"),
    ("水邊之夜", "水邊之夜"),
    ("哆啦A夢", "哆啦A夢"),
    ("褲", "褲褲兔"),
    ("靈異教師神眉", "靈異教師神眉"),
    ("小林家的龍女僕", "小林家的龍女僕"),
    ("SPY×FAMILY", "SPY×FAMILY 間諜家家酒"),
    ("數碼寶貝", "數碼寶貝"),
    ("人魚漢頓", "人魚漢頓"),
    ("紫雲寺家", "紫雲寺家的兄弟姊妹"),
    ("貴族轉生", "貴族轉生"),
    ("Gchiakuta", "廢淵戰鬼"), ("Gachiakuta", "廢淵戰鬼"),
    ("魔嬰少女", "魔嬰少女"),
    ("寶可夢", "寶可夢"), ("Pokémon", "寶可夢"), ("Pokemon", "寶可夢"),
    ("Arknights", "明日方舟"),
    ("古書街的橋姬", "古書街的橋姬"),
    ("薰香花朵凜然綻放", "薰香花朵凜然綻放"),
    ("鳴鳥不飛", "鳴鳥不飛"),
    ("庫洛魔法使", "庫洛魔法使"),
    ("Makoto Shinkai", "新海誠作品"),
    ("One Piece", "航海王"), ("草帽海賊", "航海王"),
    ("我們這一家", "我們這一家"),
    ("超時空輝耀姬", "超時空輝耀姬"),
    ("入間同學入魔了", "入間同學入魔了"),
    ("多啦A夢", "哆啦A夢"),
    ("Apothecary Diaries", "藥師少女的獨語"),
    ("BLEACH", "BLEACH"),
    ("崩壞：星穹鐵道", "崩壞：星穹鐵道"),
    ("戀上換裝娃娃", "戀上換裝娃娃"),
    ("時光代理人", "時光代理人"),
    ("初音", "初音未來"),
    ("櫻桃小丸子", "櫻桃小丸子"),
    ("Milky☆Subway", "銀河特急 Milky☆Subway"),
    ("進擊的巨人", "進擊的巨人"), ("Attack On Titan", "進擊的巨人"),
    ("海綿寶寶", "海綿寶寶"),
    ("新世界狂歡", "新世界狂歡"),
    ("星期一的布魯斯", "星期一的布魯斯"),
    ("轉生成貓咪的大叔", "轉生成貓咪的大叔"),
    ("銀魂", "銀魂"),
    ("Haikyu", "排球少年"),
    ("San-X", "San-X"),
    ("塞爾號", "賽爾號"),
    ("隊長小翼", "隊長小翼"),
    ("哥吉拉", "哥吉拉"),
    # 多 IP 綜合型活動
    ("曼迪動漫", "綜合"),
    ("動漫祭", "綜合"), ("Ani-One", "綜合"), ("ANI-FEST", "綜合"), ("MEBUKU", "綜合"),
    ("墨丘里", "綜合"), ("Bushiroad", "綜合"), ("東映動畫", "綜合"),
    ("SUNRISEPOP", "綜合"), ("FUN暑假", "綜合"),
]

# IP 名稱統一：先套用 Excel 的「IP對照表」，再套用這裡的補充
IP_ALIAS = {
    "EVA": "新世紀福音戰士",
    "火影忍者疾風傳": "火影忍者",
    "七龍珠Z": "七龍珠",
    "航海王 × 海綿寶寶": "航海王",
}

# ---------------------------------------------------------------
# 3. 代理商／主辦方整理
#    物販表的主辦方欄位常是「A主辦 × B授權」，有已知授權方時以授權方為準，
#    再套用 Excel 的「授權商對照」；這裡的 AGENT_ALIAS 是對照表沒有的補充
# ---------------------------------------------------------------
LICENSORS = ["羚邦", "曼迪", "東映", "木棉花", "重星戰略", "回歸線"]
AGENT_ALIAS = {
    "Incubase": "INCUBASE", "INCUBASE Studio": "INCUBASE", "台灣東": "台灣東販",
    "animate cafe": "animate", "IPSTAR潮玩星球": "IPSTAR",
}

# ---------------------------------------------------------------
# 4. 類型細項
# ---------------------------------------------------------------
GOODS_TYPE_ALIAS = {"期間限定店": "快閃店", "主題餐廳/Café": "主題餐廳", "展覽 / 快閃店": "展覽"}

# 聯名表沒有類型欄位，用名稱關鍵字判斷（由上往下，先符合的優先，都不符合 → 商品）
LICENSE_TYPE_RULES = [
    ("餐飲", r"KFC|肯德基|麥當勞|McDonald|Burger|吉野家|海底撈|Starbucks|CoCo|Chatime|KOI|Pop Mie|"
             r"壽司|Sushi|Donut|甜甜圈|咖啡|COFFEE|Café|茶|月餅|冰淇淋|點心|特好喝|粥|涮|奶白|檸季|"
             r"享哆味|華御結|有飲|Happy Meal|套餐|義式屋|王座"),
    ("服飾", r"服飾|OXGN|DBTK|LOWRYS|CATALOG"),
    ("其他", r"宣傳|車廂|列車|警察"),
]

# ---------------------------------------------------------------
def country_name(raw):
    return re.sub(r"\(.*?\)|（.*?）", "", raw).strip()

def region_of(raw):
    if not raw.strip():
        return "(空白)"
    return REGION_GROUP.get(country_name(raw), REGION_OTHER)

def clean_agent(raw, table):
    raw = str(raw or "").strip()
    if not raw:
        return "(空白)"
    if raw in table:
        return table[raw]
    found = None
    for lic in LICENSORS:
        if lic in raw:
            found = lic
            break
    if not found and re.search(r"(?<![A-Za-z])AI(?![A-Za-z])", raw):
        found = "AI"
    if not found and "官方" in raw:
        found = "官方"
    if not found:
        first = re.split(r"\s+[xX×✕]\s+|\s*[×✕]\s*|/|\s&\s|\sX\s", raw)[0]
        found = re.sub(r"\s*(主辦|授權)$", "", first.strip())
    found = AGENT_ALIAS.get(found, found)
    return table.get(found, found)

def ip_from_name(name):
    for kw, ip in IP_KEYWORDS:
        if kw.lower() in name.lower():
            return ip
    return "未分類"

def std_ip(ip, table):
    ip = table.get(ip, ip)
    return IP_ALIAS.get(ip, ip)

def license_type(name):
    for t, pattern in LICENSE_TYPE_RULES:
        if re.search(pattern, name, re.I):
            return t
    return "商品"

def text(v):
    return "" if pd.isna(v) else str(v).strip()

def fmt(d):
    return "" if pd.isna(d) else d.strftime("%Y/%m/%d")

def load_map(xls, sheet):
    if sheet not in xls.sheet_names:
        return {}
    m = pd.read_excel(xls, sheet).dropna()
    return {str(a).strip(): str(b).strip() for a, b in zip(m.iloc[:, 0], m.iloc[:, 1])}

def load_sheet(xls, sheet, start, end):
    df = pd.read_excel(xls, sheet)
    df["_start"] = pd.to_datetime(df["活動開始日期"], errors="coerce")
    df["_end"] = pd.to_datetime(df["活動結束日期"], errors="coerce")
    last = df["_end"].where(df["_end"] >= df["_start"], df["_start"])   # 沒有結束日 → 只算開始日
    return df[(df["_start"] <= end) & (last >= start)]

def active_months(s, e, range_start, range_end):
    """活動進行中的每個月份（只算落在整理區間內的部分；沒有結束日只算開始月）"""
    last = s if pd.isna(e) or e < s else e
    first, last = max(s, range_start), min(last, range_end)
    return list(pd.period_range(first.to_period("M"), last.to_period("M"), freq="M"))

# ---------------------------------------------------------------
def main():
    args = sys.argv[1:]
    start = pd.Timestamp(args[0] if len(args) > 0 else DEFAULT_START)
    end = pd.Timestamp(args[1] if len(args) > 1 else DEFAULT_END)
    xls = pd.ExcelFile(args[2] if len(args) > 2 else DEFAULT_FILE)
    agent_map, ip_map = load_map(xls, "授權商對照"), load_map(xls, "IP對照表")

    out, unmatched = [], []
    def periods(r):
        ms = active_months(r["_start"], r["_end"], start, end)
        return dict(month="|".join(m.strftime("%Y/%m") for m in ms),
                    season="|".join(dict.fromkeys(f"{m.year} Q{m.quarter}" for m in ms)))

    base = lambda r: dict(
        **periods(r),
        region=region_of(text(r["區域"])), country=text(r["區域"]) or "(空白)",
        start=fmt(r["_start"]), end=fmt(r["_end"]), link=text(r["連結"]))

    for _, r in load_sheet(xls, "每周追蹤-物販", start, end).iterrows():
        name = text(r["活動名稱"])
        ip = std_ip(ip_from_name(name), ip_map)
        if ip == "未分類":
            unmatched.append(name)
        typ = text(r["活動種類"])
        out.append(dict(base(r), week=text(r["記錄週次"]), city=text(r["城市"]),
                        category="物販/Goods", subtype=GOODS_TYPE_ALIAS.get(typ, typ) or "(空白)",
                        ip=ip, agent=clean_agent(r["主辦方&授權商"], agent_map),
                        agent_raw=text(r["主辦方&授權商"]), name=name))

    for _, r in load_sheet(xls, "每周追蹤-IP", start, end).iterrows():
        name = text(r["商品"])
        out.append(dict(base(r), week=text(r["週次"]), city="",
                        category="IP授權/IP License", subtype=license_type(name),
                        ip=std_ip(text(r["IP"]), ip_map) or "(空白)",
                        agent=clean_agent(r["授權商"], agent_map),
                        agent_raw=text(r["授權商"]), name=name))

    out.sort(key=lambda r: r["start"])
    for i, r in enumerate(out, 1):
        r["case_id"] = f"C{i:04d}"

    fields = ["case_id", "start", "end", "month", "season", "region", "country", "city", "category",
              "subtype", "ip", "agent", "agent_raw", "name", "week", "link"]
    pd.DataFrame(out, columns=fields).to_csv(OUTPUT, index=False, encoding="utf-8-sig")

    print(f"完成：{start:%Y/%m/%d}–{end:%Y/%m/%d} 共 {len(out)} 筆 → site/data/data.csv")
    if unmatched:
        print("\n以下活動判斷不出 IP，請在 IP_KEYWORDS 加入關鍵字：")
        for n in unmatched:
            print("  -", n)

if __name__ == "__main__":
    main()
