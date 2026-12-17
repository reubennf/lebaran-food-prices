// Lebaran food prices: interactive charts drawn with plain SVG (no libraries).
// All numbers come from data.json, which `python -m lebaran.report` writes.

const NS = "http://www.w3.org/2000/svg";
let W = 860; // set from the container width before each draw
const tip = document.getElementById("tooltip");

const pct = (v, digits = 0) => (v >= 0 ? "+" : "−") + Math.abs(v * 100).toFixed(digits) + "%";
const rp = (v) => (v < 0 ? "−" : "") + "Rp" + Math.round(Math.abs(v)).toLocaleString("en-US");
const short = (food) => food.replace(/ \(.*\)/, "");

function el(name, attrs = {}, parent) {
  const node = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (parent) parent.appendChild(node);
  return node;
}

function text(parent, x, y, str, attrs = {}) {
  const t = el("text", { x, y, ...attrs }, parent);
  t.textContent = str;
  return t;
}

function svg(container, height) {
  container.innerHTML = "";
  W = Math.max(320, Math.round(container.clientWidth || 860));
  return el("svg", { viewBox: `0 0 ${W} ${height}`, width: W, height, role: "img" }, container);
}
const narrow = () => document.querySelector("main").clientWidth < 600;

function scale(d0, d1, r0, r1) {
  const f = (v) => r0 + ((v - d0) / (d1 - d0)) * (r1 - r0);
  f.invert = (p) => d0 + ((p - r0) / (r1 - r0)) * (d1 - d0);
  return f;
}

function niceTicks(lo, hi, count = 5) {
  const step0 = (hi - lo) / count;
  const mag = Math.pow(10, Math.floor(Math.log10(step0)));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= step0);
  const ticks = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) ticks.push(+v.toFixed(10));
  return ticks;
}

function showTip(evt, html) {
  tip.innerHTML = html;
  tip.hidden = false;
  const pad = 14;
  let x = evt.clientX + pad;
  let y = evt.clientY + pad;
  const r = tip.getBoundingClientRect();
  if (x + r.width > window.innerWidth - 8) x = evt.clientX - r.width - pad;
  if (y + r.height > window.innerHeight - 8) y = evt.clientY - r.height - pad;
  tip.style.left = x + "px";
  tip.style.top = y + "px";
}
const hideTip = () => (tip.hidden = true);

function hover(node, html) {
  node.addEventListener("pointermove", (e) => showTip(e, typeof html === "function" ? html() : html));
  node.addEventListener("pointerleave", hideTip);
}

function fillSelect(select, options, value) {
  select.innerHTML = options.map((o) => `<option${o === value ? " selected" : ""}>${o}</option>`).join("");
}

// ---------------------------------------------------------------- hero tiles

function tiles(data) {
  const byFood = Object.fromEntries(data.spikes.map((s) => [s.food, s]));
  const items = [
    ["Chicken", "rise in the last week, beyond chance"],
    ["Beef", "every single year, beyond chance"],
    ["Eggs", "rise in the last week, beyond chance"],
  ];
  const html = items.map(([food, sub]) => {
    const s = byFood[food];
    return `<div class="tile"><div class="label">${food}</div><div class="value">${pct(s.uplift_mean)}</div><div class="sub">${sub}</div></div>`;
  });
  const chili = byFood["Bird's eye chili"];
  html.push(`<div class="tile"><div class="label">Chili</div><div class="value">No effect</div><div class="sub">any 7 weeks can swing ${pct(chili.placebo_p10)} to ${pct(chili.placebo_p90)}</div></div>`);
  document.getElementById("tiles").innerHTML = html.join("");
}

// ---------------------------------------------------------------- 1. spike vs chance

function spikes(data) {
  const rows = [...data.spikes].sort((a, b) => b.uplift_mean - a.uplift_mean);
  const top = 16, rowH = 34;
  const H = top + rows.length * rowH + 40;
  const s = svg(document.getElementById("spikes"), H);
  const left = narrow() ? 118 : 150, right = narrow() ? 44 : 70;
  const lo = Math.min(...rows.map((r) => Math.min(r.chance_low, r.uplift_mean)));
  const hi = Math.max(...rows.map((r) => Math.max(r.chance_high, r.uplift_mean)));
  const x = scale(lo - 0.01, hi + 0.01, left, W - right);
  const ticks = niceTicks(lo, hi, 6);
  ticks.forEach((t) => {
    el("line", { x1: x(t), x2: x(t), y1: top - 6, y2: H - 30, class: t === 0 ? "axisline" : "gridline" }, s);
    text(s, x(t), H - 12, pct(t), { "text-anchor": "middle" });
  });
  rows.forEach((r, i) => {
    const y = top + i * rowH + rowH / 2;
    text(s, left - 12, y + 4, r.food, { "text-anchor": "end" });
    el("line", { x1: x(r.chance_low), x2: x(r.chance_high), y1: y, y2: y, class: "chance" }, s);
    const out = r.p_value < 0.05;
    el("circle", { cx: x(r.uplift_mean), cy: y, r: 6.5, class: out ? "dot-out" : "dot-in" }, s);
    text(s, x(Math.max(r.uplift_mean, r.chance_high)) + 10, y + 4, pct(r.uplift_mean), { class: "value-label" });
    const hit = el("rect", { x: left, y: y - rowH / 2, width: W - left - right + 60, height: rowH, fill: "transparent" }, s);
    hover(hit, `<b>${r.food}</b>Lebaran average: ${pct(r.uplift_mean, 1)}<br>Chance range: ${pct(r.chance_low, 1)} to ${pct(r.chance_high, 1)}<br>p-value: ${r.p_value < 0.001 ? "< 0.001" : r.p_value.toFixed(3)}<br>Rose 5%+ in ${r.years_up_5pct} of ${r.years} years`);
  });
  const real = rows.filter((r) => r.p_value < 0.05).map((r) => r.food);
  document.getElementById("spikes-note").textContent =
    `Red dots beat chance (p < 0.05): ${real.join(", ")}. Hollow dots are within normal price swings.`;
}

// ---------------------------------------------------------------- 2. curves

function curve(data, food) {
  const days = data.curve_days;
  const years = data.curves[food];
  const median = data.tier_medians.retail[food];
  const left = 48, right = 14, top = 14, bottom = 40, H = narrow() ? 280 : 340;
  const s = svg(document.getElementById("curve"), H);
  const all = Object.values(years).flat().filter((v) => v !== null);
  const sorted = [...all].sort((a, b) => a - b);
  const q = (p) => sorted[Math.floor(p * (sorted.length - 1))];
  const lo = Math.min(-0.05, q(0.01)), hi = Math.max(0.1, q(0.99));
  const x = scale(days[0], days[days.length - 1], left, W - right);
  const y = scale(lo, hi, H - bottom, top);
  niceTicks(lo, hi, 5).forEach((t) => {
    el("line", { x1: left, x2: W - right, y1: y(t), y2: y(t), class: t === 0 ? "axisline" : "gridline" }, s);
    text(s, left - 8, y(t) + 4, pct(t), { "text-anchor": "end" });
  });
  (narrow() ? [-60, -30, 0, 30] : [-60, -45, -30, -15, 0, 15, 30]).forEach((d) => {
    text(s, x(d), H - bottom + 18, d === 0 ? "Lebaran" : (d > 0 ? "+" : "") + d, { "text-anchor": "middle" });
  });
  text(s, (left + W - right) / 2, H - 4, "Days from Lebaran", { "text-anchor": "middle" });
  el("line", { x1: x(0), x2: x(0), y1: top, y2: H - bottom, class: "axisline", "stroke-dasharray": "4 4" }, s);
  const clip = (v) => Math.max(lo, Math.min(hi, v));
  const path = (vals) => vals.map((v, i) => (v === null ? null : `${x(days[i]).toFixed(1)},${y(clip(v)).toFixed(1)}`))
    .filter(Boolean).map((p, i) => (i ? "L" : "M") + p).join("");
  const lines = {};
  for (const [yr, vals] of Object.entries(years)) lines[yr] = el("path", { d: path(vals), class: "year-line" }, s);
  el("path", { d: path(median), class: "median-line" }, s);
  for (const [yr, vals] of Object.entries(years)) {
    const hit = el("path", { d: path(vals), class: "hit" }, s);
    hit.addEventListener("pointerenter", () => lines[yr].classList.add("hot"));
    hit.addEventListener("pointerleave", () => lines[yr].classList.remove("hot"));
    hover(hit, () => {
      const last = vals.slice(days.indexOf(-7), days.indexOf(-1) + 1).filter((v) => v !== null);
      const avg = last.reduce((a, b) => a + b, 0) / last.length;
      return `<b>Lebaran ${yr}</b>Last week vs. 2 months before: ${pct(avg, 1)}`;
    });
  }
  const mi = days.indexOf(-3);
  text(s, x(-3) - 6, y(clip(median[mi])) - 10, "typical year", { "text-anchor": "end", style: "fill: var(--accent)" });
}

// ---------------------------------------------------------------- 3. chain

function chain(data) {
  const foods = ["Chicken", "Beef", "Eggs", "Shallots", "Cooking oil (bulk)", "Rice (medium)"];
  const rows = foods.map((f) => data.chain.find((c) => c.food === f));
  const tiers = [["d_producer", "Farm gate", "bar-producer", "var(--series-3)"], ["d_wholesale", "Wholesale", "bar-wholesale", "var(--series-2)"], ["d_retail", "Retail market", "bar-retail", "var(--series-1)"]];
  const container = document.getElementById("chain");
  container.innerHTML = "";
  const legend = document.createElement("div");
  legend.className = "legend";
  legend.innerHTML =
    tiers.map((t) => `<span style="--swatch:${t[3]}">${t[1]}</span>`).join("") +
    "<em>Number above each food: farmers' share of the rise</em>";
  container.appendChild(legend);
  const holder = document.createElement("div");
  container.appendChild(holder);
  const left = 64, right = 6, top = 20, bottom = 34, H = narrow() ? 260 : 320;
  const s = svg(holder, H);
  const hi = Math.max(...rows.map((r) => Math.max(r.d_retail, r.d_wholesale, r.d_producer)));
  const y = scale(0, hi * 1.1, H - bottom, top);
  niceTicks(0, hi * 1.1, 5).forEach((t) => {
    el("line", { x1: left, x2: W - right, y1: y(t), y2: y(t), class: t === 0 ? "axisline" : "gridline" }, s);
    text(s, left - 8, y(t) + 4, rp(t), { "text-anchor": "end" });
  });
  const group = (W - left - right) / rows.length;
  const gap = narrow() ? 2 : 4;
  const bw = Math.min(30, group / 4.5);
  rows.forEach((r, i) => {
    const cx = left + group * i + group / 2;
    text(s, cx, H - bottom + 20, narrow() ? { Shallots: "Shallot", "Cooking oil": "Oil", Chicken: "Chicken" }[short(r.food)] || short(r.food) : short(r.food), { "text-anchor": "middle" });
    tiers.forEach(([key, label, cls], j) => {
      const v = Math.max(0, r[key]);
      const bx = cx + (j - 1) * (bw + gap) - bw / 2;
      const h = y(0) - y(v);
      const bar = el("path", { d: roundedTop(bx, y(v), bw, h, 4), class: cls }, s);
      hover(bar, `<b>${r.food} · ${label}</b>${rp(r[key])} per kg more than 2 months earlier`);
    });
    const share = r.farmer_share;
    text(s, cx, top - 4, `${Math.round(Math.min(1, share) * 100)}%`, {
      "text-anchor": "middle",
      class: "value-label",
      "font-size": 11,
    });
  });
}

function roundedTop(x, y, w, h, r) {
  if (h <= 0) return "";
  r = Math.min(r, h, w / 2);
  return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`;
}

// ---------------------------------------------------------------- 4. provinces

function provinces(data, food) {
  const rows = data.provinces.filter((p) => p.food === food && p.uplift !== null).sort((a, b) => b.uplift - a.uplift);
  const national = data.spikes.find((s) => s.food === food).uplift_mean;
  const top = 24, rowH = 20;
  const H = top + rows.length * rowH + 30;
  const s = svg(document.getElementById("provinces"), H);
  const left = narrow() ? 150 : 200, right = narrow() ? 44 : 60;
  const lo = Math.min(0, ...rows.map((r) => r.uplift)), hi = Math.max(0.02, ...rows.map((r) => r.uplift));
  const x = scale(lo, hi, left, W - right);
  niceTicks(lo, hi, 5).forEach((t) => {
    el("line", { x1: x(t), x2: x(t), y1: top - 6, y2: H - 24, class: t === 0 ? "axisline" : "gridline" }, s);
    text(s, x(t), H - 8, pct(t), { "text-anchor": "middle" });
  });
  rows.forEach((r, i) => {
    const yy = top + i * rowH;
    text(s, left - 10, yy + rowH / 2 + 4, r.region, { "text-anchor": "end" });
    const x0 = x(Math.min(0, r.uplift)), x1 = x(Math.max(0, r.uplift));
    const bar = el("rect", { x: x0, y: yy + 3, width: Math.max(1, x1 - x0), height: rowH - 6, rx: 3, class: "bar-prov" + (r.uplift < 0 ? " neg" : "") }, s);
    text(s, x1 + 6, yy + rowH / 2 + 4, pct(r.uplift), { class: "value-label", "font-size": 11 });
    hover(bar, `<b>${r.region}</b>${food}: ${pct(r.uplift, 1)} in the last week (average of ${r.years} Lebarans)`);
  });
  el("line", { x1: x(national), x2: x(national), y1: top - 10, y2: H - 24, class: "axisline", "stroke-dasharray": "3 3" }, s);
  text(s, x(national) + 4, top - 12, `national ${pct(national)}`, { class: "value-label", "font-size": 11 });
}

// ---------------------------------------------------------------- 5. plan

function plan(data) {
  const next = new Date(data.next_lebaran + "T00:00:00");
  const fmt = (d) => d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
  document.getElementById("plan-intro").textContent =
    `Lebaran 2027 (Idul Fitri 1448 H) is on ${fmt(next)}, per the government's 2027 holiday decree. Based on the last nine Lebarans, here is when it is worth buying foods that keep.`;
  const rows = [...data.stock_up].sort((a, b) => b.lebaran_effect - a.lebaran_effect || b.saving_vs_last_week - a.saving_vs_last_week);
  const body = rows.map((r) => {
    const worth = r.lebaran_effect && r.saving_vs_last_week >= 0.02;
    const day = new Date(next);
    day.setDate(day.getDate() + r.best_day);
    const advice = worth ? `Buy around ${fmt(day)}` : r.lebaran_effect ? "Saving too small to bother" : "No real Lebaran rise: buy as usual";
    return `<tr><td>${r.food}</td><td class="num">${pct(r.saving_vs_last_week, 1).replace("+", "")}</td><td class="num">${pct(r.saving_d30_vs_last_week, 1).replace("+", "")}</td><td>${advice}</td></tr>`;
  });
  document.getElementById("plan").innerHTML =
    `<thead><tr><th>Food</th><th class="num">Typical saving</th><th class="num">Saving if bought 30 days before</th><th>Suggestion</th></tr></thead><tbody>${body.join("")}</tbody>`;
}

// ---------------------------------------------------------------- boot

fetch("data.json")
  .then((r) => r.json())
  .then((data) => {
    tiles(data);
    spikes(data);
    const curveSel = document.getElementById("curve-food");
    fillSelect(curveSel, data.foods, "Chicken");
    curveSel.addEventListener("change", () => curve(data, curveSel.value));
    curve(data, "Chicken");
    chain(data);
    const provSel = document.getElementById("prov-food");
    fillSelect(provSel, data.foods, "Chicken");
    provSel.addEventListener("change", () => provinces(data, provSel.value));
    provinces(data, "Chicken");
    plan(data);
    let last = window.innerWidth;
    let timer;
    window.addEventListener("resize", () => {
      if (window.innerWidth === last) return;
      last = window.innerWidth;
      clearTimeout(timer);
      timer = setTimeout(() => {
        spikes(data);
        curve(data, curveSel.value);
        chain(data);
        provinces(data, provSel.value);
      }, 150);
    });
    document.getElementById("date-range").textContent = `${data.data.first_date} to ${data.data.last_date}`;
  });
