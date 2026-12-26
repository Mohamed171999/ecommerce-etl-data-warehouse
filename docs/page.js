const $ = (id) => document.getElementById(id);
const whole = (n) => Math.round(n).toLocaleString("en-US");
const money = (n) => `${whole(n)} SAR`;
const percent = (n) => `${n.toFixed(1)}%`;
const day = (iso, options = { day: "numeric", month: "short" }) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { ...options, timeZone: "UTC" });

function table(id, head, rows) {
  const cells = (tag, row) => row.map((cell) => `<${tag}>${cell}</${tag}>`).join("");
  $(id).innerHTML = `<table><thead><tr>${cells("th", head)}</tr></thead><tbody>${
    rows.map((row) => `<tr>${cells("td", row)}</tr>`).join("")}</tbody></table>`;
}

const svg = (width, height, label, body) =>
  `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${label}">${body}</svg>`;
// A bar with rounded corners on its data end only.
const column = (x, y, w, h, fill, tip, extra = "") => {
  const r = Math.min(4, h);
  return `<path d="M${x},${y + h}V${y + r}q0,${-r} ${r},${-r}H${x + w - r}q${r},0 ${r},${r}V${y + h}Z" fill="${fill}" tabindex="0" data-tip="${tip}" ${extra}/>`;
};

const { totals, weeks, groups, payments, failed, campaigns, missing, checks } = REPORT;
const lost = totals.cancelled + totals.returned;
const cod = payments.find((p) => p.payment_method === "COD");
const card = payments.find((p) => p.payment_method === "CARD");
const lostShare = (p) => p.cancelled_percent + p.returned_percent;
const failedShare = (attempts, isCod) =>
  failed.find((f) => f.failed_attempts === attempts && f.is_cod === isCod).returned_percent;
const worst = Math.max(...failed.map((f) => f.failed_attempts));

$("lead").textContent = `The largest group is "${groups[0].reason}": ${Math.round(groups[0].percent)}% of all lost sales. ` +
  `When delivery of a COD order fails twice, ${Math.round(failedShare(worst, true))}% are returned. With no failed attempt, ${Math.round(failedShare(0, true))}% are.`;

$("h-sales").textContent = `${Math.round((100 * lost) / totals.sales)}% of sales were cancelled or returned`;
$("period").textContent = `Orders from ${day(REPORT.first_day)} to ${day(REPORT.last_day, { day: "numeric", month: "short", year: "numeric" })}.`;
$("totals").innerHTML = [
  ["Sales", money(totals.sales), `${whole(totals.orders)} orders`],
  ["Cancelled", money(totals.cancelled), `${percent((100 * totals.cancelled) / totals.sales)} of sales`],
  ["Returned", money(totals.returned), `${percent((100 * totals.returned) / totals.sales)} of sales`],
  ["Net sales", money(totals.net_sales), "what the store kept"],
].map(([name, value, note]) => `<div><dt>${name}</dt><dd>${value}<small>${note}</small></dd></div>`).join("");

// Weekly sales
{
  const W = 880, H = 260, left = 36, bottom = 34, top = 24;
  const max = Math.ceil(Math.max(...weeks.map((w) => w.kept + w.lost)) / 100000) * 100000;
  const step = (W - left) / weeks.length, bar = Math.min(40, step * 0.66);
  const y = (value) => top + (H - top - bottom) * (1 - value / max);
  let body = "";
  for (let value = 0; value <= max; value += 100000)
    body += `<line class="grid" x1="${left}" x2="${W}" y1="${y(value)}" y2="${y(value)}"/><text x="${left - 8}" y="${y(value) + 4}" text-anchor="end">${value / 1000}</text>`;
  weeks.forEach((w, i) => {
    const x = left + step * i + (step - bar) / 2;
    const tip = `Week of ${day(w.week_start)}\nKept ${money(w.kept)}\nLost ${money(w.lost)} (${percent((100 * w.lost) / (w.kept + w.lost))})${w.settled ? "" : "\nNot final yet"}`;
    const faded = w.settled ? "" : 'fill-opacity=".45"';
    body += `<rect x="${x}" y="${y(w.kept)}" width="${bar}" height="${y(0) - y(w.kept)}" fill="var(--kept)" tabindex="0" data-tip="${tip}" ${faded}/>`;
    body += column(x, y(w.kept + w.lost), bar, Math.max(0, y(w.kept) - y(w.kept + w.lost) - 2), "var(--lost)", tip, faded);
    body += `<text x="${x + bar / 2}" y="${H - 12}" text-anchor="middle">${day(w.week_start)}</text>`;
  });
  const open = weeks.findIndex((w) => !w.settled);
  if (open > 0) {
    const x = left + step * open;
    body += `<line class="grid" x1="${x}" x2="${x}" y1="6" y2="${H - bottom}"/><text class="strong" x="${x + 6}" y="14">Not final yet</text>`;
  }
  $("c-weeks").innerHTML = svg(W, H, "Sales by week, kept and lost. The table below has the numbers.", body);

  const share = (list) => percent((100 * list.reduce((s, w) => s + w.lost, 0)) / list.reduce((s, w) => s + w.kept + w.lost, 0));
  const last = weeks[weeks.length - 1];
  $("weeks-text").textContent = last.settled ? "" :
    `The last week looks best, with ${share([last])} of its sales lost against ${share(weeks.filter((w) => w.settled))} in the final weeks. ` +
    `Its orders are new and some will still come back, so it is too early to call it a success.`;
  table("t-weeks", ["Week of", "Orders", "Kept", "Lost", "Lost, %", "Final"], weeks.map((w) =>
    [day(w.week_start), whole(w.orders), whole(w.kept), whole(w.lost), percent((100 * w.lost) / (w.kept + w.lost)), w.settled ? "yes" : "not yet"]));
}

document.querySelectorAll(".settled").forEach((note) => {
  note.textContent = `Orders up to ${day(REPORT.settled_day)} only, so late returns are included.`;
});

// Losses by payment method
{
  const names = { COD: "COD", CARD: "Card", WALLET: "Wallet" };
  $("h-payment").textContent = `COD loses ${percent(lostShare(cod))} of its sales, card ${percent(lostShare(card))}`;
  const W = 880, row = 44, left = 70, max = Math.max(...payments.map(lostShare));
  const body = payments.map((p, i) => {
    const y = i * row + 8, w = (lostShare(p) / max) * (W - left - 330), h = 24;
    const fill = p.payment_method === "COD" ? "var(--cod)" : "var(--prepaid)";
    return `<text class="strong" x="0" y="${y + 17}">${names[p.payment_method] || p.payment_method}</text>
      <path d="M${left},${y}H${left + w - 4}q4,0 4,4V${y + h - 4}q0,4 -4,4H${left}Z" fill="${fill}" tabindex="0" data-tip="${whole(p.orders)} orders\nReturned ${percent(p.returned_percent)}\nCancelled ${percent(p.cancelled_percent)}"/>
      <text x="${left + w + 10}" y="${y + 17}"><tspan class="strong" font-weight="600">${percent(lostShare(p))}</tspan>  (returned ${percent(p.returned_percent)}, cancelled ${percent(p.cancelled_percent)})</text>`;
  }).join("");
  $("c-payment").innerHTML = svg(W, payments.length * row, "Share of sales lost by payment method. The table below has the numbers.", body);
  table("t-payment", ["Payment", "Orders", "Returned", "Cancelled", "Lost"], payments.map((p) =>
    [names[p.payment_method] || p.payment_method, whole(p.orders), percent(p.returned_percent), percent(p.cancelled_percent), percent(lostShare(p))]));
}

// Which orders make up the lost sales
{
  const W = 880, row = 44, left = 270, max = groups[0].percent;
  const body = groups.map((g, i) => {
    const y = i * row + 8, w = (g.percent / max) * (W - left - 150), h = 24;
    return `<text class="strong" x="0" y="${y + 17}">${g.reason}</text>
      <path d="M${left},${y}H${left + w - 4}q4,0 4,4V${y + h - 4}q0,4 -4,4H${left}Z" fill="var(--lost)" tabindex="0" data-tip="${g.reason}\n${whole(g.orders)} orders\n${money(g.sales)}"/>
      <text class="strong" x="${left + w + 10}" y="${y + 17}">${percent(g.percent)}</text>`;
  }).join("");
  $("c-groups").innerHTML = svg(W, groups.length * row, "Share of lost sales by group of orders. The table below has the numbers.", body);
  table("t-groups", ["Orders", "Number", "Lost sales, SAR", "Share"], groups.map((g) =>
    [g.reason, whole(g.orders), whole(g.sales), percent(g.percent)]));
}

// Failed deliveries
{
  $("h-failed").textContent = "A failed delivery attempt is the warning sign for COD";
  const W = 880, H = 250, bottom = 30, top = 24, bar = 70;
  const groups = [...new Set(failed.map((f) => f.failed_attempts))];
  const max = Math.max(...failed.map((f) => f.returned_percent)), step = W / groups.length;
  const label = (n) => (n === 0 ? "No failed attempt" : n === 1 ? "1 failed attempt" : `${n} failed attempts`);
  let body = `<line class="grid" x1="0" x2="${W}" y1="${H - bottom}" y2="${H - bottom}"/>`;
  groups.forEach((attempts, i) => {
    const middle = step * (i + 0.5);
    [true, false].forEach((isCod, j) => {
      const f = failed.find((r) => r.failed_attempts === attempts && r.is_cod === isCod);
      const h = ((H - top - bottom) * f.returned_percent) / max, x = middle + (j === 0 ? -bar - 1 : 1);
      body += column(x, H - bottom - h, bar, h, isCod ? "var(--cod)" : "var(--prepaid)",
        `${isCod ? "COD" : "Card or wallet"}, ${label(attempts).toLowerCase()}\n${whole(f.orders)} orders\n${percent(f.returned_percent)} returned`);
      body += `<text class="strong" x="${x + bar / 2}" y="${H - bottom - h - 6}" text-anchor="middle">${percent(f.returned_percent)}</text>`;
    });
    body += `<text x="${middle}" y="${H - 8}" text-anchor="middle">${label(attempts)}</text>`;
  });
  $("c-failed").innerHTML = svg(W, H, "Share of orders returned by failed delivery attempts. The table below has the numbers.", body);
  table("t-failed", ["Failed attempts", "Payment", "Orders", "Returned"], failed.map((f) =>
    [f.failed_attempts, f.is_cod ? "COD" : "Card or wallet", whole(f.orders), percent(f.returned_percent)]));
}

// Campaign profit
{
  const names = { brand_search: "Google: brand search", shopping_home: "Google: shopping", snap_prospecting: "Snapchat: new customers",
    snap_retargeting: "Snapchat: retargeting", tiktok_prospecting: "TikTok: new customers" };
  const name = (c) => names[c.channel] || c.channel;
  const signed = (n) => `${n < 0 ? "−" : ""}${whole(Math.abs(n))}`;
  const ads = campaigns.filter((c) => c.spend > 0), others = campaigns.filter((c) => c.spend === 0);
  const losers = ads.filter((c) => c.profit < 0), last = ads[ads.length - 1];

  if (losers.length) {
    // The net sales needed for each riyal of ads, so that the margin covers the ads.
    const needed = last.net_sales / (last.net_sales - last.product_cost);
    $("campaigns-text").textContent = `${name(last)} reports a ROAS of ${last.reported_roas.toFixed(1)}, but it lost ${money(-last.profit)}. ` +
      `After VAT, cancelled and returned orders its real ROAS is ${last.real_roas.toFixed(1)}, and it needs ${needed.toFixed(1)} to cover the products and the ads.`;
    $("campaigns-action").innerHTML = `<strong>What to try:</strong> lower the ${name(last)} budget for a few weeks and watch total sales, ` +
      `not only the sales of this campaign. If total sales hold, keep the lower budget.`;
  } else {
    $("campaigns-text").textContent = "Every campaign covered its products and its ads.";
  }
  const total = campaigns.reduce((sum, c) => sum + c.orders, 0);
  const untracked = campaigns.find((c) => c.channel === "Not tracked");
  $("campaigns-limits").textContent = `Delivery and payment fees are not included, so the real profit is lower. ` +
    (untracked ? `${percent((100 * untracked.orders) / total)} of orders were not tracked and are not credited to any campaign. ` : "") +
    `Credit goes to the visit that ended in the order. That does not prove the ad caused it: brand search and retargeting reach people who may buy anyway.`;

  const W = 880, row = 44, left = 200, right = 90, h = 24;
  const low = Math.min(0, ...ads.map((c) => c.profit)), high = Math.max(...ads.map((c) => c.profit), 1);
  const start = left + (low < 0 ? 80 : 0), x = (value) => start + ((value - low) / (high - low)) * (W - start - right);
  const body = ads.map((c, i) => {
    const y = i * row + 8, a = x(Math.min(0, c.profit)), b = x(Math.max(0, c.profit)), r = Math.min(4, b - a);
    const shape = c.profit < 0
      ? `M${b},${y}H${a + r}q${-r},0 ${-r},${r}V${y + h - r}q0,${r} ${r},${r}H${b}Z`
      : `M${a},${y}H${b - r}q${r},0 ${r},${r}V${y + h - r}q0,${r} ${-r},${r}H${a}Z`;
    const label = c.profit < 0 ? `x="${a - 8}" text-anchor="end"` : `x="${b + 8}"`;
    return `<text class="strong" x="0" y="${y + 17}">${name(c)}</text>
      <path d="${shape}" fill="var(${c.profit < 0 ? "--lost" : "--kept"})" tabindex="0" data-tip="${name(c)}\nNet sales ${money(c.net_sales)}\nProduct cost ${money(c.product_cost)}\nAds ${money(c.spend)}\nProfit ${signed(c.profit)} SAR"/>
      <text class="strong" ${label} y="${y + 17}">${signed(c.profit)}</text>`;
  }).join("") + `<line class="grid" x1="${x(0)}" x2="${x(0)}" y1="0" y2="${ads.length * row}"/>`;
  $("c-campaigns").innerHTML = svg(W, ads.length * row, "Profit by campaign in riyals. The table below has the numbers.", body);
  table("t-campaigns", ["Campaign", "Orders", "Net sales", "Product cost", "Ads", "ROAS, platform", "ROAS, real", "Profit"], ads.map((c) =>
    [name(c), whole(c.orders), whole(c.net_sales), whole(c.product_cost), whole(c.spend), c.reported_roas.toFixed(1), c.real_roas.toFixed(1), signed(c.profit)]));
  table("t-channels", ["Channel", "Orders", "Net sales", "Product cost", "Profit before other costs"], others.map((c) =>
    [name(c), whole(c.orders), whole(c.net_sales), whole(c.product_cost), signed(c.profit)]));
}

$("missing-text").textContent = `${whole(missing.orders)} orders worth ${money(missing.sales)} never reached the shop's API. ` +
  `The pipeline found them in the shipping system. A report built only on the shop would miss them.`;
table("t-checks", ["Check", "Result"], checks.map((c) =>
  [c.name[0].toUpperCase() + c.name.slice(1), c.bad_rows === 0 ? "✓ passed" : `⚠ ${c.bad_rows} to review`]));

// One tooltip for every mark, by mouse or keyboard
const tip = $("tip");
function show(event) {
  const mark = event.target.closest?.("[data-tip]");
  tip.hidden = !mark;
  if (!mark) return;
  tip.textContent = mark.dataset.tip;
  const box = mark.getBoundingClientRect();
  const x = event.clientX || box.left + box.width / 2, y = event.clientY || box.top;
  tip.style.left = `${Math.max(8, Math.min(x + 12, innerWidth - tip.offsetWidth - 8))}px`;
  tip.style.top = `${Math.max(8, y - tip.offsetHeight - 10)}px`;
}
document.addEventListener("pointermove", show);
document.addEventListener("focusin", show);
document.addEventListener("focusout", () => { tip.hidden = true; });
