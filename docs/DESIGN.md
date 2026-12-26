# E-commerce ETL and data warehouse: design

All data is synthetic.

## Goal

Move data from a store's source systems to numbers the business can trust, and handle the problems that normally break those numbers: failed pages, repeated events, late status changes, stacked discounts and missing orders.

Database: PostgreSQL in Docker. Language: Python and SQL.

## Flow

```
Shop API ------------\
Shipping API ---------\
Shipping webhook ------> raw -> staging -> dwh (fact, dim) -> checks -> exports
Web analytics API ----/
Ads reports (CSV) ---/
ERP database -------/
```

## 1. Extraction

| Source | Method | Simulated behaviour |
|---|---|---|
| Shop API | Date window on `creation_date`, `limit` and `offset` | 429 responses, failed pages |
| Shipping API | Date window on order date, page number, 100 per page | Expired token (401) |
| Shipping webhook | The order goes to a pending table; a worker runs every 20 minutes | Repeated and out-of-order events |
| Web analytics API | Three reports a day (purchases, funnel, products), paged | The same purchase in more than one row, untracked orders, a missing event, product numbers written in two ways |
| Ads reports | One CSV report a day | The current day is not complete, two currencies, other campaign names |
| ERP database | SQL query from a second database | Cost changes over time |

### New orders: `creation_date`

`creation_date` is set once by the source system and never changes, so it decides what to pull. `extracted_at` is stored for monitoring only and never decides what to pull.

1. Start from `MAX(creation_date)` in raw, minus one day of overlap.
2. Pull one date window at a time, oldest first.
3. Write a window only after all its pages arrived.
4. If a page still fails after the retries, stop the run. Later windows are not loaded, so the next run starts again from the failed window. The failure and its dates are sent as a Telegram alert.
5. Upsert on the order number, so the overlap never creates duplicates.
6. A forced update pulls any chosen dates again, then the normal run continues from there. It cannot jump ahead of a missing day.

The Telegram token is read from the environment. Without one, the alert is written to the log, so the project runs with no account.

### Changes to existing orders: webhook

`creation_date` does not show that an old order was delivered or returned. The webhook does.

1. The webhook checks the signature, puts the order number in the pending table and answers at once.
2. The worker fetches the history of the pending orders only, up to 100 in one call.
3. It stores every status event and marks the order as processed. Staging works out the current status (see Business rules).
4. A failed order stays pending, with its attempt count and last error.
5. An event that arrives while the worker is fetching keeps the order pending for the next pass.

The daily shipping pull puts new orders in the same pending table, so their first history comes the same way.

Old orders are not pulled again in bulk.

## 2. Raw

| Schema | Tables |
|---|---|
| `raw_shop` | orders, order items, price adjustments, payments, shipping addresses |
| `raw_shipping` | orders, order items, status events, pending orders |
| `raw_web` | transactions, funnel, items |
| `raw_ads` | daily spend |
| `raw_erp` | product costs |

One shop order arrives as one nested JSON document and is split into the `raw_shop` order tables.

## 3. Warehouse

Staging is a set of views that clean the raw data and apply the business rules. The load adds new rows and updates only the rows that changed.

| Table | One row is | Key |
|---|---|---|
| `fact_orders` | an order | `order_no` |
| `fact_order_items` | a product line in an order | `item_id` |
| `fact_item_price_adjustments` | one discount on a product line | `price_adjustment_id` |
| `fact_status_events` | one status event of a shipment | `order_no, shipment_id, status, status_at` |
| `dim_products` | a product | `product_id` |
| `dim_customers` | a customer, built from the orders | `customer_id` |
| `dim_date` | a day | `date` |
| `dim_city_mapping` | a city spelling | `raw_city` |
| `dim_product_cost` | a product cost from a start date | `product_id, valid_from` |
| `fact_web_transactions` | an online purchase and the visit that brought it | `transaction_id` |
| `fact_web_funnel` | a device on one day, with a column for each step | `date, device` |
| `fact_web_items` | a product on one day: views and additions to the cart | `date, product_id` |
| `fact_ad_spend` | a campaign on one day | `date, platform, campaign` |
| `channel_daily` | a channel on one day: sales, cost and spend | `date, channel` |
| `daily_sales` | a day, for reports | `order_date` |

Planned, with the sources that are not built yet:

| Table | One row is | Key |
|---|---|---|
| `fact_stock_daily` | product and day | `product_id, stock_date` |

## 4. Business rules

- **Missing orders.** An order that exists in the shipping system but not in the shop is added with `data_source = 'shipping'`. If the shop sends it later, the shop's version replaces it.
- **Status.** The newest event is not always the true status, so three rules apply:

  | Case | Example | Rule |
  |---|---|---|
  | A message arrives late | `delivered` at 14:00 arrives, then `out_for_delivery` from 10:00 | Compare the event time, not the arrival time |
  | An event is a note, not a delivery step | `information_update` after `delivered` | Ignore it as a status |
  | A scan is recorded late, with a wrong time | `out_for_delivery` at 14:01, after `delivered` at 14:00 | A finished order (delivered, returned or cancelled) never reopens. Only another finished status can replace it, so a return after delivery still counts |

  All events stay in the raw layer. Only the current status follows these rules.
- **Sales.** Products after discounts, without the 15% VAT and without the shipping fee.
- **Net sales.** Sales, or 0 when the order was cancelled or returned. An order still on its way counts until it is returned.
- **Gifts.** They stay in the order but add no sales and no units sold.
- **Discounts.** Two discounts on one line are two rows, so each promotion has its own amount. They are added up before they meet the product lines, so no line is counted twice.
- **Channel.** Web analytics says which visit brought an order (`transaction_id` is the order number). If a purchase was reported more than once, the first visit counts. An order that analytics did not see is "Not tracked" and is not given to any campaign.
- **Money.** Sales come from the orders, never from web analytics or an ad platform, because neither knows about returns.
- **Campaign names.** Links and ad platforms write them differently, so both are turned into the same key.
- **Ad spend.** Converted to riyals. A day that is pulled again replaces what was saved, because platforms correct recent days.
- **Product cost.** The cost that was valid on the day of the order. A returned or cancelled order has no cost, because the products come back to stock.
- **Funnel.** It counts visits, not people: visit, product view, cart, checkout, purchase. The rates come from web analytics alone, so both sides of a rate are measured the same way.
- **Missing step.** Nobody can buy without a checkout. If a later step has more visits than the one before it, an event was not recorded, and that day and device are marked with `is_complete = false`.
- **Product interest.** Views and carts come from web analytics and orders from the warehouse. They are not linked visit by visit, so they compare products and are not an exact conversion rate.
- **Day.** Reports use the day in Riyadh. The source dates are in UTC.

## 5. Checks

The load and its checks run in one transaction. If an error check finds a problem, the build is cancelled, an alert is sent and the previous numbers stay.

Errors:

- a raw order is missing from the warehouse, or the warehouse has one that raw does not;
- an order total differs from its source;
- products plus shipping do not make the order total;
- product lines do not add up to their order;
- the price minus the discounts is not the price paid;
- the order status does not match its events;
- an order that was delivered, returned or cancelled is open again;
- ad spend differs from its source, or has an unknown currency;
- an order is in no channel, or in more than one;
- visits, product views or carts differ from their source.

Warnings:

- a city is not in the mapping;
- an order has no status;
- a product was sold and its cost is not known;
- a paid order has a campaign with no spend;
- web analytics has a purchase that is not in the orders;
- a day has a funnel step that was not recorded;
- two analytics reports show different purchases for one day;
- a viewed product is not in the catalogue;
- a changed order has waited for more than an hour;
- an open order has had no news for 10 days, which can mean a lost webhook event.

Every run and every check result is saved in the `monitoring` schema.

## 6. Exports

The business analyses are separate projects. They read these files and never the raw data, so they all start from the same checked numbers. The newest day is left out, because it is still open.

| File | One row is |
|---|---|
| `orders.csv` | an order, with its status, failed deliveries, channel, sales and product cost |
| `ad_spend.csv` | a campaign on one day |
| `web_funnel.csv` | a device on one day, with the visits that reached each step |
| `product_interest.csv` | a product on one day: views, carts and orders |

## Build order

1. Synthetic store, shop API and shipping API
2. Extraction and raw
3. Webhook and worker
4. Staging, warehouse and checks
5. Purchases from web analytics, ad spend and product cost
6. Visits by step and product views
7. Exports for the business analyses
8. Stock (planned)

## Not included

Kafka, change data capture, Airflow, dbt and BigQuery. One store with daily loads and a 20-minute worker does not need them.
