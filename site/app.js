"use strict";
const BEH = [["sugar", "Sugar feeding"], ["bitter", "Bitter stops feeding"], ["water", "Water feeding"], ["grooming", "Antenna grooming"]];
const STATE = { ok: ["ok", "Works"], drifts: ["drifts", "Drifts"], mixed: ["mixed", "Mixed"], lost: ["lost", "Lost"], "not measurable": ["nm", "Can't be measured"] };
const COLOR = { "As damaged": "var(--s1)", "Input topped up": "var(--s2)", "With background activity": "var(--s3)" };
const TOP = 1.5; // the scale ends here; higher scores are drawn at the edge and written out
const $ = id => document.getElementById(id);
function el(tag, props = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k === "style" ? (e.style.cssText = v) : k in e ? (e[k] = v) : e.setAttribute(k, v);
  e.append(...kids);
  return e;
}
function svg(tag, attrs, ...kids) {
  const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  e.append(...kids);
  return e;
}
const dot = s => el("span", { className: "dot " + STATE[s][0] });
const num = x => x.toFixed(2);
const pos = x => Math.max(0, Math.min(TOP, x)) / TOP * 100;

function head(first, cols) {
  return el("thead", {}, el("tr", {}, el("th", { scope: "col" }, first), ...cols.map(c => el("th", { scope: "col" }, c))));
}
function scoreCell(p) {
  if (!p) return el("td", {}, "not run");
  const words = p.score === undefined ? "–" : num(p.score);
  const d = el("div", {}, dot(p.state), words);
  d.append(el("span", { className: "small" }, " " + STATE[p.state][1].toLowerCase()));
  return el("td", {}, d);
}

function breakTable(d) {
  const body = el("tbody");
  for (const p of d.panels) {
    const l = p.lines[0];
    body.append(el("tr", {}, el("th", { scope: "row" }, p.title, el("span", {}, p.unit)), ...BEH.map(([b]) => {
      const x = l.breaks[b], td = el("td");
      const states = l.points.map(q => q && q[b].state), bad = states.findIndex(s => s && s !== "ok");
      const good = bad < 0 ? p.levels[p.levels.length - 1] : p.levels[bad - 1];
      if (good) td.append(el("div", {}, dot("ok"), (bad < 0 ? "works at every level, to " : "works to ") + good));
      if (x.mixed && !(x.drifts || x.lost || x.not_measurable)) td.append(el("div", {}, dot("mixed"), "mixed from " + x.mixed));
      if (x.drifts && x.drifts !== x.lost) td.append(el("div", {}, dot("drifts"), "drifts at " + x.drifts));
      if (x.lost) td.append(el("div", {}, dot("lost"), "lost at " + x.lost));
      if (x.not_measurable) td.append(el("div", {}, dot("not measurable"), "can't be measured at " + x.not_measurable));
      return td;
    })));
  }
  $("breaks").append(head("Damage", BEH.map(b => b[1])), body);
}

function chart(panel, b, set) {
  const W = 230, H = 120, L = 24, R = 8, T = 8, B = 20, n = panel.levels.length;
  const x = i => L + (i + 1) / n * (W - L - R), y = v => T + (1 - Math.max(0, Math.min(TOP, v)) / TOP) * (H - T - B); // i = -1 is the undamaged model
  const g = svg("svg", { viewBox: `0 0 ${W} ${H}`, "aria-hidden": "true" });
  g.append(svg("rect", { x: L, y: y(1.25), width: W - L - R, height: y(0.8) - y(1.25), fill: "var(--band)" }));
  for (const v of [0, 1]) g.append(svg("line", { x1: L, x2: W - R, y1: y(v), y2: y(v), stroke: "var(--line)" }), svg("text", { x: L - 6, y: y(v) + 4, "text-anchor": "end" }, String(v)));
  g.append(svg("text", { x: L, y: H - 4 }, "undamaged"), svg("text", { x: W - R, y: H - 4, "text-anchor": "end" }, panel.levels[n - 1]));
  const cur = svg("line", { y1: T, y2: H - B, stroke: "var(--ink2)" });
  g.append(cur);
  for (const l of panel.lines) {
    const pts = l.points.map((p, i) => p && p[b].score !== undefined ? [x(i), y(p[b].score), y(p[b].low), y(p[b].high)] : null).filter(Boolean);
    const color = COLOR[l.name];
    const line = [[x(-1), y(1), y(1), y(1)], ...pts];
    if (l.name !== "With background activity") {
      g.append(svg("path", { d: "M" + line.map(p => p[0] + " " + p[3]).join("L") + "L" + line.slice().reverse().map(p => p[0] + " " + p[2]).join("L") + "Z", fill: color, opacity: 0.12 }));
      g.append(svg("path", { d: "M" + line.map(p => p[0] + " " + p[1]).join("L"), fill: "none", stroke: color, "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
    } else for (const p of pts) g.append(svg("line", { x1: p[0], x2: p[0], y1: p[2], y2: p[3], stroke: color, "stroke-width": 1.5 }), svg("circle", { cx: p[0], cy: p[1], r: 4, fill: color, stroke: "var(--card)", "stroke-width": 2 }));
  }
  const at = e => { const r = g.getBoundingClientRect(); return Math.max(-1, Math.min(n - 1, Math.round(((e.clientX - r.left) / r.width * W - L) / (W - L - R) * n) - 1)); };
  const hit = svg("rect", { x: 0, y: 0, width: W, height: H, fill: "transparent", style: "cursor:pointer" });
  hit.addEventListener("pointermove", e => tip(e, panel, b, at(e)));
  hit.addEventListener("pointerleave", () => { $("tip").hidden = true; });
  hit.addEventListener("click", e => set(at(e) + 1));
  g.append(hit);
  return [g, i => { cur.setAttribute("x1", x(i)); cur.setAttribute("x2", x(i)); }];
}

function tip(e, panel, b, i) {
  const t = $("tip");
  t.replaceChildren(el("div", { className: "small" }, i < 0 ? "Undamaged" : `${panel.levels[i]} ${panel.unit}`));
  for (const l of panel.lines) {
    const p = i < 0 ? { score: 1, low: 1, high: 1 } : l.points[i] && l.points[i][b];
    if (!p) continue;
    t.append(el("div", {}, el("i", { style: "background:" + COLOR[l.name] }), p.score === undefined ? "can't be measured" : el("b", {}, num(p.score)),
      " " + l.name.toLowerCase() + (i >= 0 && p.score !== undefined ? ` (${num(p.low)} to ${num(p.high)})` : "")));
  }
  t.hidden = false;
  const w = t.offsetWidth;
  t.style.left = Math.max(8, Math.min(innerWidth - w - 8, e.clientX + 14)) + "px";
  t.style.top = Math.max(8, e.clientY - t.offsetHeight - 12) + "px";
}

function panelView(p) {
  const n = p.levels.length, first = p.lines[0];
  const input = el("input", { type: "range", min: 0, max: n, step: 1, value: 0, id: "s-" + p.id });
  input.setAttribute("aria-label", p.title);
  const out = el("output", { htmlFor: "s-" + p.id });
  const cells = [], grid = el("div", { className: "grid" });
  const set = v => { input.value = v; draw(); };
  for (const [b, name] of BEH) {
    const rows = el("div"), [g, move] = chart(p, b, set);
    grid.append(el("div", { className: "beh" }, el("h4", {}, name), rows, g));
    cells.push([b, rows, move]);
  }
  function draw() {
    const i = +input.value - 1;
    out.replaceChildren(...(i < 0 ? [el("b", {}, "Undamaged")] : [el("b", {}, p.levels[i]), " " + p.unit]));
    input.setAttribute("aria-valuetext", out.textContent);
    for (const [b, rows, move] of cells) {
      move(i);
      rows.replaceChildren(...p.lines.map(l => {
        const q = i < 0 ? { state: "ok", score: 1, low: 1, high: 1 } : l.points[i] && l.points[i][b];
        const m = el("div", { className: "meter" }, el("span", { className: "band", style: `left:${pos(.8)}%;width:${pos(1.25) - pos(.8)}%` }));
        if (q && q.score !== undefined) {
          m.append(el("span", { className: "fill", style: `width:${pos(q.score)}%;background:${COLOR[l.name]}` }));
          if (i >= 0) m.append(el("span", { className: "ci", style: `left:${pos(q.low)}%;width:${pos(q.high) - pos(q.low)}%` }));
        }
        const label = q ? el("p", {}, dot(q.state), STATE[q.state][1], el("b", {}, q.score === undefined ? "–" : num(q.score))) : el("p", {}, "Not run at this level");
        if (p.lines.length > 1) label.title = l.name;
        return el("div", { className: "row" }, label, m);
      }));
    }
  }
  input.addEventListener("input", draw);
  const legend = p.lines.length > 1 ? el("div", { className: "legend" }, ...p.lines.map(l => el("span", {}, el("i", { style: "background:" + COLOR[l.name] }), l.name))) : "";
  const t = el("table", {}, head("Level", p.lines.length > 1 ? ["Line", ...BEH.map(b => b[1])] : BEH.map(b => b[1])));
  const body = el("tbody");
  p.levels.forEach((lv, i) => p.lines.forEach(l => {
    if (l.points[i]) body.append(el("tr", {}, el("th", { scope: "row" }, lv), ...(p.lines.length > 1 ? [el("td", {}, l.name)] : []), ...BEH.map(([b]) => scoreCell(l.points[i][b]))));
  }));
  t.append(body);
  const files = el("p", { className: "small" }, "From ");
  [...new Set(p.lines.map(l => l.file))].forEach((f, i) => files.append(i ? ", " : "", el("a", { href: "https://github.com/daniel-beachy/fly-brain-sim/blob/main/" + f }, f)));
  set(Math.max(1, first.points.findIndex(q => q && BEH.some(([b]) => q[b].state !== "ok")) + 1));
  return el("article", { className: "panel", id: p.id }, el("h3", {}, p.title), el("p", {}, p.text), el("div", { className: "control" }, input, out), legend, grid,
    el("details", {}, el("summary", {}, "All numbers"), el("div", { className: "scroll", tabIndex: 0, role: "region", ariaLabel: p.title + ", all numbers" }, t), files));
}

fetch("data/results.json").then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(d => {
  breakTable(d);
  $("key").append(...Object.keys(STATE).map(s => el("li", {}, dot(s), { ok: "Works: not clearly outside 0.8 to 1.25", drifts: "Drifts: clearly outside, in most tries", mixed: "Mixed: the random tries disagree", lost: "Lost: clearly below 0.2 or above 5, in most tries", "not measurable": "Can't be measured: no feeding left for bitter to stop" }[s])));
  $("panels").append(...d.panels.map(panelView));
  $("simpler").append(head("Change", BEH.map(b => b[1])), el("tbody", {}, ...d.simpler.map(r => el("tr", {}, el("th", { scope: "row" }, r.name), ...BEH.map(([b]) => scoreCell(r.points && r.points[b]))))));
  $("params").append(head("Setting", ["Changed to", ...BEH.map(b => b[1])]), el("tbody", {}, ...d.params.flatMap(p => p.levels.map((lv, i) => el("tr", {},
    ...(i ? [] : [el("th", { scope: "rowgroup", rowSpan: 4 }, p.name, el("span", {}, "normally " + p.normal))]), el("td", {}, lv), ...BEH.map(([b]) => scoreCell(p.points[i][b])))))));
}).catch(() => $("panels").append(el("p", { role: "alert" }, "The results didn't load. Reload the page to try again.")));
