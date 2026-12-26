const $ = (id) => document.getElementById(id);
const whole = (n) => Math.round(n).toLocaleString("en-US");
const day = (iso) => new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
const { raw, warehouse, problems, checks } = REPORT;

function table(id, head, rows) {
  const cells = (tag, row) => row.map((cell) => `<${tag}>${cell}</${tag}>`).join("");
  $(id).innerHTML = `<table class="text"><thead><tr>${cells("th", head)}</tr></thead><tbody>${
    rows.map((row) => `<tr>${cells("td", row)}</tr>`).join("")}</tbody></table>`;
}

const sum = (values) => values.reduce((total, value) => total + value, 0);
const errors = checks.filter((c) => c.level === "error").length;
$("totals").innerHTML = [
  ["Source systems", 5, "2 order APIs, web analytics, ads, ERP"],
  ["Raw rows", whole(sum(Object.values(raw))), "in the main raw tables"],
  ["Warehouse tables", 11, "facts and dimensions"],
  ["Checks on every update", checks.length, `${errors} can cancel the update`],
].map(([name, value, note]) => `<div><dt>${name}</dt><dd>${value}<small>${note}</small></dd></div>`).join("");

// title, what it does, what makes it hard, what came out, folder
const steps = [
  ["Orders and shipping APIs", "Pulls one day at a time, page by page, and saves a day only when all its pages have arrived.",
    "Calls fail, tokens expire, and the API limits the number of calls.",
    `${whole(raw.shop_orders)} shop orders and ${whole(raw.shipping_orders)} shipping orders`, "extract"],
  ["Order status webhook", "The courier's system reports each change. The order waits in a queue, and a worker fetches the history of that order only.",
    "Events arrive twice, late or in the wrong order.",
    `${whole(raw.status_events)} status events`, "webhook"],
  ["Web analytics", "Pulls three daily reports: purchases with their source, visits by step, and product views.",
    "One purchase appears in several rows, an event stops working for days, and one product has two numbers.",
    `${whole(raw.web_transactions)} purchase rows, ${whole(raw.web_funnel)} funnel rows, ${whole(raw.web_items)} product rows`, "extract/web_analytics.py"],
  ["Ads and product cost", "Reads one CSV report a day from the ad platforms, and copies product costs from a second database.",
    "Two currencies, campaign names that differ from web analytics, and costs that change over time.",
    `${whole(raw.ad_spend)} campaign days and ${whole(raw.product_costs)} product costs`, "extract/ads.py"],
  ["Warehouse", "Views clean the raw data and apply the business rules. The load changes only the rows that are new or different.",
    "The sources disagree, and joining them carelessly counts one sale many times.",
    `${whole(warehouse.fact_orders)} orders and ${whole(warehouse.fact_order_items)} product lines, each stored once`, "sql/warehouse"],
  ["Checks and alerts", "Compares the warehouse with its sources before the new numbers are used.",
    "A wrong number looks exactly like a right one.",
    `${errors} error checks and ${checks.length - errors} warnings`, "warehouse/checks.py"],
  ["Automation and exports", "One command runs everything. On every change, GitHub tests it on an empty database. Clean tables are exported for the analyses.",
    "A change in one step can break another one without anyone seeing it.",
    "4 tables, ready to analyse", "exports"],
];
$("steps").innerHTML = steps.map(([title, what, hard, result, path]) => `<li>
  <h3>${title}</h3><p>${what}</p>
  <p><strong>The hard part:</strong> ${hard}</p>
  <p><strong>Result:</strong> ${result}. <a href="https://github.com/Mohamed171999/ecommerce-etl-data-warehouse/tree/main/${path}"><code>${path}</code></a></p></li>`).join("");

table("t-problems", ["Problem in the sources", "How often", "What the pipeline does"], [
  ["Orders that never reached the shop's API", `${whole(problems.missing_orders)} orders, ${whole(problems.missing_sales)} SAR`, "Takes them from the shipping system and labels them"],
  ["The newest event is not the true status", `${whole(problems.misleading_statuses)} orders`, "Ignores notes, and never reopens a finished order"],
  ["Product lines with two discounts", `${whole(problems.lines_with_two_discounts)} lines`, "Adds up the discounts first, so the sale is counted once"],
  ["The same purchase in several analytics rows", `${whole(problems.repeated_purchases)} extra rows`, "Keeps the first visit"],
  ["Orders that web analytics did not see", `${whole(problems.untracked_orders)} orders`, "Labels them “Not tracked” and gives them to no campaign"],
  ["Days with a funnel step that was not recorded", `${whole(problems.broken_days)} days`, "Marks them, because nobody can buy without a checkout"],
  ["A product number written in another way", `${whole(problems.other_product_numbers)} rows`, "Adds them to the same product"],
  ["Ad spend in US dollars", `${whole(problems.currency_difference)} SAR would be missing`, "Turns all spend into riyals. An unknown currency stops the update"],
]);
table("t-checks", ["Check", "Type", "Result"], checks.map((c) =>
  [c.name[0].toUpperCase() + c.name.slice(1), c.level === "error" ? "Error" : "Warning", c.bad_rows === 0 ? "✓ passed" : `⚠ ${c.bad_rows} to review`]));
$("period").textContent = `Data from ${day(REPORT.first_day)}. The exports end on ${day(REPORT.last_day)}, the last full day.`;
