/**
 * Мінімальні SVG-графіки без сторонніх бібліотек: стовпчикова діаграма
 * (одна серія або стопка категорій) з підказкою при наведенні та горизонтальні смуги.
 * Специфікація: стовпчик ≤ 24px, заокруглений лише кінець 4px, проміжок 2px між сегментами,
 * сітка 1px, текст — кольором тексту, а не серії.
 */

const SVG = "http://www.w3.org/2000/svg";
const tip = () => document.getElementById("chart-tip");

function el(name, attrs = {}, parent) {
  const node = document.createElementNS(SVG, name);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (parent) parent.appendChild(node);
  return node;
}

/** Прямокутник із заокругленим лише верхнім кінцем (основа — пряма). */
function topRoundedRect(x, y, w, h, r) {
  r = Math.min(r, h, w / 2);
  return `M${x},${y + h} V${y + r} Q${x},${y} ${x + r},${y} H${x + w - r} Q${x + w},${y} ${x + w},${y + r} V${y + h} Z`;
}

function niceMax(value) {
  if (value <= 0) return 1;
  const step = 10 ** Math.floor(Math.log10(value));
  for (const m of [1, 2, 2.5, 5, 10]) if (m * step >= value) return m * step;
  return 10 * step;
}

/**
 * @param {HTMLElement} container
 * @param {{labels: string[], series: {name: string, color: string, values: number[]}[],
 *          max?: number, format: (v:number)=>string, tooltip: (i:number)=>string}} opts
 */
export function columnChart(container, { labels, series, max, format, tooltip }) {
  const width = 520, height = 240;
  const pad = { top: 12, right: 6, bottom: 30, left: 62 };
  const innerW = width - pad.left - pad.right;
  const innerH = height - pad.top - pad.bottom;
  const totals = labels.map((_, i) => series.reduce((s, ser) => s + ser.values[i], 0));
  const yMax = max ?? niceMax(Math.max(...totals));
  const band = innerW / labels.length;
  const barW = Math.min(24, band * 0.5);
  const y = (v) => pad.top + innerH - (v / yMax) * innerH;

  container.innerHTML = "";
  const svg = el("svg", { viewBox: `0 0 ${width} ${height}`, role: "img", "aria-label": container.dataset.label || "" }, container);

  for (let t = 0; t <= 4; t++) {
    const v = (yMax / 4) * t;
    el("line", { x1: pad.left, x2: width - pad.right, y1: y(v), y2: y(v), class: t ? "grid" : "axis" }, svg);
    el("text", { x: pad.left - 8, y: y(v) + 4, class: "tick", "text-anchor": "end" }, svg).textContent = format(v);
  }

  labels.forEach((label, i) => {
    const cx = pad.left + band * i + band / 2;
    el("text", { x: cx, y: height - 8, class: "tick", "text-anchor": "middle" }, svg).textContent = label;

    let base = 0;
    const visible = series.filter((s) => s.values[i] > 0);
    visible.forEach((s, k) => {
      const v = s.values[i];
      const top = y(base + v);
      const bottom = y(base);
      const gap = k > 0 ? 2 : 0; // 2px проміжок кольору поверхні між сегментами
      const h = Math.max(bottom - top - gap, 0);
      const isTop = k === visible.length - 1;
      el("path", {
        d: isTop ? topRoundedRect(cx - barW / 2, top, barW, h, 4) : `M${cx - barW / 2},${top} h${barW} v${h} h${-barW} Z`,
        fill: s.color,
      }, svg);
      base += v;
    });

    // Зона наведення — уся смуга місяця, більша за сам стовпчик
    const hit = el("rect", { x: pad.left + band * i, y: pad.top, width: band, height: innerH, class: "hit", tabindex: 0 }, svg);
    const show = (ev) => showTip(ev, tooltip(i), hit);
    hit.addEventListener("pointerenter", show);
    hit.addEventListener("pointermove", show);
    hit.addEventListener("focus", show);
    hit.addEventListener("pointerleave", hideTip);
    hit.addEventListener("blur", hideTip);
  });
}

function showTip(ev, html, target) {
  const t = tip();
  t.innerHTML = html;
  t.hidden = false;
  const rect = target.getBoundingClientRect();
  const x = ev.clientX ?? rect.left + rect.width / 2;
  const yPos = ev.clientY ?? rect.top + 20;
  const left = Math.min(x + 14, window.innerWidth - t.offsetWidth - 8);
  t.style.left = `${left + window.scrollX}px`;
  t.style.top = `${yPos + window.scrollY + 14}px`;
}

function hideTip() { tip().hidden = true; }

/** Горизонтальні смуги: підпис, смуга і значення (значення — текстом, не лише довжиною). */
export function barList(container, rows, { color, format, max }) {
  const top = max ?? Math.max(...rows.map((r) => r.value), 1);
  container.innerHTML = rows.map((r) => `
    <div class="bar-row">
      <span class="bar-row__label">${r.label}</span>
      <span class="bar-row__track"><span class="bar-row__fill" style="width:${(r.value / top) * 100}%;background:${color}"></span></span>
      <span class="bar-row__value">${format(r.value)}${r.note ? ` <span class="muted">${r.note}</span>` : ""}</span>
    </div>`).join("");
}
