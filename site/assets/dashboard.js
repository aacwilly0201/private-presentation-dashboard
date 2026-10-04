/* ================== 設定 ================== */
const DATA_URL = "data/data.csv";     // 資料檔路徑（相對於 site/index.html）
const C = {
  brown: "#8E6650", brownDark: "#5E4033", tan: "#D8B880",
  ink: "#2E2420", muted: "#7A6558", grid: "#C9B8A6"
};
// 授權類型顏色（依 category 欄位值）
const CATEGORY_COLORS = { "物販/Goods": "#A98571", "IP授權/IP License": "#D8B880" };
// 地區顏色（依 region 欄位值，未列出的用預設色）
const REGION_COLORS = {
  "台港澳 / TW": "#E98A5E", "大陸 / China": "#B4502A",
  "東南亞 / SEA": "#EFA88A", "南亞 / India": "#E8622A",
  "其他 / Others": "#A9998C", "(空白)": "#4A7FC1"
};
const FONT = '"Noto Sans TC", "Microsoft JhengHei", sans-serif';
// 地區篩選選單的排列順序（未列出的地區排在最後）
const REGION_ORDER = ["台港澳 / TW", "東南亞 / SEA", "大陸 / China", "南亞 / India", "其他 / Others"];
// 剛開啟頁面時預設勾選的季別（資料裡沒有這些季別時改為全選）
const DEFAULT_SEASONS = ["2026 Q3"];

/* ================== 工具函式 ================== */
const $ = (id) => document.getElementById(id);
const countBy = (rows, key) => {
  const m = new Map();
  rows.forEach(r => m.set(r[key], (m.get(r[key]) || 0) + 1));
  return m;
};
const sortDesc = (m) => [...m.entries()].sort((a, b) => b[1] - a[1]);
const uniq = (rows, key) => [...new Set(rows.map(r => r[key]))].filter(v => v !== undefined && v !== "").sort();
const seasonOf = (m) => { const [y, mo] = m.split("/"); return `${y} Q${Math.ceil(mo / 3)}`; };
const baseText ={ fontFamily: FONT, color: C.ink };
const axisLine = { lineStyle: { color: C.grid } };
const dashedGrid = { lineStyle: { type: "dotted", color: C.grid } };

/* ================== 狀態 ================== */
let RAW = [];
const state = { region: "", agent: "", seasons: new Set(), months: new Set() };
const charts = {};

function filtered() {
  return RAW.filter(r =>
    (!state.region || r.region === state.region) &&
    (!state.agent  || r.agent  === state.agent) &&
    r.months.some(m => state.months.has(m))   // 月別選項只含所選季別的月份，所以也涵蓋季別篩選
  );
}
const uniqList = (rows, key) => [...new Set(rows.flatMap(r => r[key]))].sort();

/* ================== 篩選器 ================== */
function buildFilters() {
  const rank = (v) => { const i = REGION_ORDER.indexOf(v); return i < 0 ? REGION_ORDER.length : i; };
  uniq(RAW, "region").sort((a, b) => rank(a) - rank(b))
    .forEach(v => $("fRegion").add(new Option(v, v)));
  const agentOrder = sortDesc(countBy(RAW, "agent")).map(d => d[0]);
  agentOrder.forEach(v => $("fAgent").add(new Option(v, v)));

  $("fRegion").addEventListener("change", e => { state.region = e.target.value; render(); });
  $("fAgent").addEventListener("change",  e => { state.agent  = e.target.value; render(); });

  // 季別：預設勾選 DEFAULT_SEASONS；變更時重建月別選項（只列出所選季別內的月份，預設全選）
  const seasons = uniqList(RAW, "seasons");
  const initial = seasons.filter(s => DEFAULT_SEASONS.includes(s));
  multiSelect("season", seasons, () => { refreshMonths(); render(); }, initial.length ? initial : seasons);
  refreshMonths();
}

function refreshMonths() {
  const months = uniqList(RAW, "months").filter(m => state.seasons.has(seasonOf(m)));
  multiSelect("month", months, render);
}

// 多選下拉：key 對應 state[key + "s"]、#keyFilter / #keyBtn / #keyPanel；selected 為預設勾選的值
function multiSelect(key, values, onChange, selected = values) {
  const set = state[key + "s"] = new Set(selected);
  const panel = $(key + "Panel"), btn = $(key + "Btn"), box = $(key + "Filter");
  panel.innerHTML =
    `<label><input type="checkbox" value="__all"${set.size === values.length ? " checked" : ""}> 全選</label>` +
    values.map(v => `<label><input type="checkbox" value="${v}"${set.has(v) ? " checked" : ""}> ${v}</label>`).join("");

  const updateButton = () => {
    const n = state[key + "s"].size;
    btn.textContent = n === values.length ? "全部" : n === 0 ? "未選取" : n === 1 ? [...state[key + "s"]][0] : "多重選取...";
  };
  updateButton();

  panel.onchange = e => {
    const boxes = [...panel.querySelectorAll('input:not([value="__all"])')];
    if (e.target.value === "__all") boxes.forEach(b => b.checked = e.target.checked);
    state[key + "s"] = new Set(boxes.filter(b => b.checked).map(b => b.value));
    panel.querySelector('[value="__all"]').checked = state[key + "s"].size === boxes.length;
    updateButton();
    onChange();
  };

  if (box.dataset.bound) return;   // 開關事件只綁一次（月別會重建選項）
  box.dataset.bound = "1";
  const close = () => { panel.classList.remove("open"); btn.setAttribute("aria-expanded", false); };
  btn.addEventListener("click", () => btn.setAttribute("aria-expanded", panel.classList.toggle("open")));
  document.addEventListener("click", e => { if (!box.contains(e.target)) close(); });
  document.addEventListener("keydown", e => { if (e.key === "Escape") close(); });
}

/* ================== 圖表 ================== */
function initCharts() {
  ["trendChart", "agentChart", "pieChart", "subtypeChart", "ipChart", "regionChart"]
    .forEach(id => charts[id] = echarts.init($(id), null, { renderer: "svg" }));
  let resizeTimer;
  window.addEventListener("resize", () => {
    Object.values(charts).forEach(c => c.resize());
    clearTimeout(resizeTimer); resizeTimer = setTimeout(render, 200);
  });
}

function render() {
  const rows = filtered();

  // 標題：依月別／季別篩選顯示
  const s = [...state.seasons].sort(), m = [...state.months];
  const period = m.length === 1 ? m[0] : s.length === 1 ? s[0] : "";
  $("title").textContent = (period ? period + " " : "") + "IP&物販授權統計儀表板";

  // KPI
  $("kpiCases").textContent = rows.length.toLocaleString();
  $("kpiIps").textContent = new Set(rows.map(r => r.ip)).size.toLocaleString();

  // 活動走勢（依月份；跨月活動在每個進行中的月份各算一筆，只顯示所選月份）
  const months = [...countBy(rows.flatMap(r => r.months.filter(m => state.months.has(m)).map(k => ({ k }))), "k")
    .entries()].sort((a, b) => a[0].localeCompare(b[0]));
  charts.trendChart.setOption({
    textStyle: baseText,
    grid: { left: 44, right: 24, top: 20, bottom: 46 },
    tooltip: { trigger: "axis" },
    xAxis: { type: "category", data: months.map(d => d[0]), name: "月份", nameLocation: "middle",
             nameGap: 28, axisLine, axisTick: { show: false }, boundaryGap: true },
    yAxis: { type: "value", splitLine: dashedGrid,
             min: v => v.min < v.max * 0.5 ? 0 : Math.floor((v.min - (v.max - v.min) * 0.35) / 10) * 10,
             max: v => Math.ceil((v.max + (v.max - v.min) * 0.1) / 10) * 10 },
    series: [{
      type: "line", data: months.map(d => d[1]),
      lineStyle: { color: C.brownDark, width: 3 },
      itemStyle: { color: C.brownDark }, symbolSize: 9,
      label: { show: true, position: "bottom", distance: 8, fontWeight: 700, color: "#8A3A1E" }
    }]
  }, true);

  // 授權 & 主辦方（可水平捲動）
  const agents = sortDesc(countBy(rows, "agent"));
  const narrow = $("agentChart").clientWidth < 500;
  const visible = narrow ? 8 : 16;
  charts.agentChart.setOption({
    textStyle: baseText,
    grid: { left: 52, right: 12, top: 26, bottom: 82 },
    tooltip: { trigger: "axis" },
    xAxis: { type: "category", data: agents.map(d => d[0]), axisLine, axisTick: { show: false },
             axisLabel: { rotate: 90, width: 60, overflow: "truncate", color: C.muted } },
    yAxis: { type: "value", name: "授權數量計數", nameLocation: "middle", nameGap: 36, splitLine: dashedGrid },
    dataZoom: agents.length > visible ? [
      { type: "slider", xAxisIndex: 0, startValue: 0, endValue: visible - 1, height: 10, bottom: 4,
        brushSelect: false, showDetail: false, borderColor: "transparent",
        fillerColor: "rgba(142,102,80,.45)", handleSize: 0, backgroundColor: "#E5D8C8" },
      { type: "inside", xAxisIndex: 0, zoomOnMouseWheel: false, moveOnMouseWheel: true }
    ] : [],
    series: [{ type: "bar", data: agents.map(d => d[1]), barCategoryGap: "15%",
               itemStyle: { color: C.brown }, label: { show: true, position: "top", color: C.muted } }]
  }, true);

  // 授權類型圓餅
  const cats = sortDesc(countBy(rows, "category"));
  charts.pieChart.setOption({
    textStyle: baseText,
    tooltip: { trigger: "item", formatter: p => `${p.name}<br>${p.value} (${p.percent.toFixed(1)}%)` },
    legend: narrow
      ? { orient: "horizontal", bottom: 0, left: "center", icon: "circle",
          data: cats.map(d => d[0]), textStyle: { color: C.muted, fontSize: 13 } }
      : { orient: "vertical", right: 0, top: "middle", icon: "circle",
              data: cats.map(d => d[0]), textStyle: { color: C.muted, fontSize: 14 } },
    series: [{
      type: "pie", radius: narrow ? "55%" : "62%", center: narrow ? ["50%", "44%"] : ["36%", "52%"], startAngle: 90,
      data: cats.map(d => ({ name: d[0], value: d[1],
                             itemStyle: { color: CATEGORY_COLORS[d[0]] || C.brown } })),
      label: { formatter: p => `${p.value}\n(${p.percent.toFixed(1)}%)`, color: C.ink, fontSize: 13 },
      labelLine: { length: 8, length2: 12 }
    }]
  }, true);

  // 授權類型細項（依授權類型堆疊）
  const subTotal = sortDesc(countBy(rows.map(r => ({ k: r.subtype || "(空白)" })), "k"));
  const subNames = subTotal.map(d => d[0]);
  const catNames = sortDesc(countBy(rows, "category")).map(d => d[0]);
  charts.subtypeChart.setOption({
    textStyle: baseText,
    grid: { left: 36, right: 8, top: 14, bottom: 40 },
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
    xAxis: { type: "category", data: subNames, axisLine, axisTick: { show: false },
             axisLabel: { rotate: 35, interval: 0, color: C.muted, fontSize: 11 } },
    yAxis: { type: "value", splitLine: dashedGrid },
    series: catNames.map(cat => {
      const m = countBy(rows.filter(r => r.category === cat).map(r => ({ k: r.subtype || "(空白)" })), "k");
      return {
        name: cat, type: "bar", stack: "total", barCategoryGap: "20%",
        itemStyle: { color: CATEGORY_COLORS[cat] || C.brown },
        data: subNames.map(n => m.get(n) || 0),
        label: { show: true, position: "inside", color: "#fff", fontSize: 11,
                 formatter: p => p.value >= (subTotal[0]?.[1] || 0) * 0.15 ? p.value : "" }
      };
    })
  }, true);

  // IP 統計（可垂直捲動）
  const ips = [...countBy(rows, "ip").entries()]
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], "zh-Hant")).reverse(); // 反轉讓最大值在上方
  const ipVisible = 13;
  charts.ipChart.setOption({
    textStyle: baseText,
    grid: { left: 150, right: 36, top: 6, bottom: 26 },
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
    xAxis: { type: "value", splitLine: dashedGrid },
    yAxis: { type: "category", data: ips.map(d => d[0]), axisLine, axisTick: { show: false },
             axisLabel: { width: 140, overflow: "truncate", fontStyle: "italic", color: C.muted, fontSize: 13 } },
    dataZoom: ips.length > ipVisible ? [
      { type: "slider", yAxisIndex: 0, startValue: ips.length - ipVisible, endValue: ips.length - 1,
        width: 8, right: 4, brushSelect: false, showDetail: false, borderColor: "transparent",
        fillerColor: "rgba(142,102,80,.45)", handleSize: 0, backgroundColor: "#E5D8C8", zoomLock: true },
      { type: "inside", yAxisIndex: 0, zoomOnMouseWheel: false, moveOnMouseWheel: true }
    ] : [],
    series: [{ type: "bar", data: ips.map(d => d[1]), barCategoryGap: "22%",
               itemStyle: { color: C.brownDark }, label: { show: true, position: "right", color: C.muted } }]
  }, true);

  // 各地區
  const regions = sortDesc(countBy(rows, "region")).reverse();
  const regMax = regions.length ? regions[regions.length - 1][1] : 0;
  charts.regionChart.setOption({
    textStyle: baseText,
    grid: { left: 110, right: 24, top: 10, bottom: 26 },
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
    xAxis: { type: "value", splitLine: dashedGrid },
    yAxis: { type: "category", data: regions.map(d => d[0]), axisLine: { show: false }, axisTick: { show: false },
             axisLabel: { width: 100, overflow: "truncate", color: C.muted, fontSize: 13 } },
    series: [{
      type: "bar", barCategoryGap: "35%", barMaxWidth: 60,
      data: regions.map(d => {
        const small = d[1] < regMax * 0.12;   // 數值太小時，標籤改放在長條外側
        return { value: d[1], itemStyle: { color: REGION_COLORS[d[0]] || C.brown },
                 label: small ? { position: "right", color: C.ink } : {} };
      }),
      label: { show: true, position: "insideRight", color: "#fff", fontWeight: 700, fontSize: 16 }
    }]
  }, true);
}

/* ================== 啟動 ================== */
function showNotice(html) { const n = $("notice"); n.innerHTML = html; n.style.display = "block"; }

const hideLoading = () => $("loading").remove();

if (!window.Papa || !window.echarts) {
  hideLoading();
  showNotice("圖表元件載入失敗，請確認網路連線後重新整理頁面。");
} else Papa.parse(DATA_URL, {
  download: true, header: true, skipEmptyLines: true,
  transformHeader: h => h.trim().replace(/^\uFEFF/, ""),
  transform: v => v.trim(),
  complete: (res) => {
    hideLoading();
    // month / season 欄位可能有多個值（以「|」分隔），例如 2026/07|2026/08
    RAW = res.data.map(r => ({ ...r, months: r.month.split("|"), seasons: r.season.split("|") }));
    if (!RAW.length) { showNotice(`找不到資料：<code>${DATA_URL}</code> 是空的，請放入至少一筆資料。`); return; }
    initCharts(); buildFilters(); render();
  },
  error: () => {
    hideLoading();
    showNotice(
      `無法讀取 <code>${DATA_URL}</code>，請重新整理頁面；若持續發生，請確認 <code>site/data/data.csv</code> 已部署。` +
      `<br>本機預覽時，直接雙擊開啟 index.html 會被瀏覽器擋下讀檔，請在 <code>site</code> 資料夾執行 ` +
      `<code>python -m http.server</code> 後開啟 <code>http://localhost:8000</code>。`);
  }
});
