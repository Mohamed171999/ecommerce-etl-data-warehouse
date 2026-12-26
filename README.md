# E-commerce ETL and data warehouse

An online store keeps its orders, deliveries, web visits, ads and product costs in five systems that do not agree with each other. This project collects them every day, cleans them, checks them, and loads one PostgreSQL warehouse.

**[Open the project page](https://mohamed171999.github.io/ecommerce-etl-data-warehouse/)** | [Design and business rules](docs/DESIGN.md)

```
Shop API ----------\
Shipping API -------\
Shipping webhook ----\
Web analytics API ----> raw -> staging -> warehouse -> checks -> exports -> business analyses
Ads reports (CSV) ---/
ERP database -------/
```

## The seven steps

| Step | What it does | The hard part | Where |
|---|---|---|---|
| **1. Orders and shipping APIs** | Pulls one day at a time and saves it only when all its pages have arrived | Failed calls, expired tokens, call limits | [`extract/`](extract), [`sql/01`](sql/01_raw_shop.sql), [`sql/02`](sql/02_raw_shipping.sql) |
| **2. Order status webhook** | Queues each changed order, and a worker fetches that order only | Events that arrive twice, late or in the wrong order | [`webhook/`](webhook) |
| **3. Web analytics** | Pulls purchases with their source, visits by step, and product views | Repeated purchases, an event that stops working, two spellings of a product number | [`extract/web_analytics.py`](extract/web_analytics.py), [`sql/03`](sql/03_raw_web_analytics.sql) |
| **4. Ads and product cost** | Reads a daily CSV report and a second database | Two currencies, different campaign names, costs that change | [`extract/ads.py`](extract/ads.py), [`extract/erp.py`](extract/erp.py) |
| **5. Warehouse** | Cleans the data, applies the business rules and changes only what is new or different | Sources that disagree, and joins that count a sale twice | [`sql/warehouse/`](sql/warehouse) |
| **6. Checks and alerts** | Compares the warehouse with its sources before the numbers are used | A wrong number looks like a right one | [`warehouse/checks.py`](warehouse/checks.py) |
| **7. Automation and exports** | One command runs everything, and GitHub tests every change on an empty database | A change in one step can break another | [`pipeline.py`](pipeline.py), [`exports/`](exports) |

## What it handles

| Problem | What the pipeline does |
|---|---|
| The API fails in the middle of a load | Stops at that day and sends an alert. The next run starts from it, so no day is lost |
| An old order is delivered or returned | The webhook reports it, and only that order is fetched again |
| The same event arrives twice or late | Each event is stored once, and events are ordered by the time they happened |
| A courier scan or a note is recorded after the delivery | A finished order never reopens, and notes are not a status |
| An order never reaches the shop's API | It is taken from the shipping system and labelled |
| One product has two discounts | The discounts are added up first, so the sale is counted once |
| Web analytics reports one purchase twice | The first visit gets the order, so the sale is counted once |
| An ad platform overstates its sales | Its number is kept next to the real orders, returns and product cost of the campaign |
| A tracking event stops working for a few days | The days are found, because more people bought than started the checkout, and marked as not complete |
| Web analytics writes one product number in two ways | Both are added up as one product |
| An update produces wrong numbers | Checks cancel it, and the previous numbers stay |

The source systems are simulated, because real company data cannot be published. The code was written with AI assistance.

## What was built on it

This project only prepares the data. The business questions have their own projects, which read the tables in [`exports/`](exports):

| Project | Question |
|---|---|
| [ecommerce-cro-analysis](https://github.com/Mohamed171999/ecommerce-cro-analysis) | Before the purchase: where do visitors stop? |
| [ecommerce-profit-analysis](https://github.com/Mohamed171999/ecommerce-profit-analysis) | After the purchase: what is lost to returns, and which campaigns make money? |

## Run the store

```
pip install -r requirements.txt
python -m store.api
```

The store runs on `http://127.0.0.1:8000`. Its clock starts at 30 November 2026, 12:00 UTC.

| Request | Returns |
|---|---|
| `GET /shop/orders` | Orders by `creationDateFrom`, `creationDateTo`, `limit` (up to 200) and `offset` |
| `POST /shipping/refreshToken` | A token that lasts one minute |
| `GET /shipping/orders` | Orders by `minDate`, `maxDate`, `page` and `perPage` (up to 100) |
| `POST /shipping/orderHistory` | Status events for a list of `orderIds` |
| `GET /analytics/transactions` | Purchases of one `date` with their source, medium and campaign |
| `GET /analytics/funnel` | Visits that reached each step on one `date`, by device |
| `GET /analytics/items` | Views and additions to the cart of each product on one `date` |
| `GET /ads/report` | A CSV file with the spend of each campaign on one `date` |
| `POST /demo/fail-day` | Makes one day fail, to test recovery |
| `POST /demo/clock` | Moves the store's clock, so new orders appear and new statuses are sent to the webhook |

The shop needs the header `Authorization: Bearer demo-shop-token`. It answers 429 to every seventh call on purpose.

## Run the pipeline

With the store running, in a second terminal (Docker is needed):

```
docker compose up -d --wait
python -m store.erp
python pipeline.py
```

`store.erp` creates the synthetic ERP database and is needed only once. The pipeline runs the steps below in order, writes the exports and the project page, and stops at the first step that fails:

```
python -m extract.run shop
python -m extract.run shipping
python -m extract.run web
python -m extract.run funnel
python -m extract.run items
python -m extract.run ads
python -m extract.erp
python -m webhook.worker
python -m warehouse.build
python -m warehouse.export
python -m report.build_report
```

The worker fetches the status history of the new orders. The build loads the warehouse and checks it; if a check fails, the previous numbers stay. The pull job pulls one day at a time, oldest first, and stops at the first day that fails. Pull chosen days again with:

```
python -m extract.run shop --from 2026-11-05 --to 2026-11-05
```

To receive failures on Telegram, set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`. Without them the alert is only printed.

## Follow a status change

Start the webhook in its own terminal:

```
python -m webhook.app
```

Then move the store's clock one day. The store sends every new status to the webhook, and the worker fetches those orders only:

```
curl -X POST -H "Content-Type: application/json" -d "{\"now\": \"2026-12-01T12:00:00Z\"}" http://127.0.0.1:8000/demo/clock
python -m webhook.worker
python -m warehouse.build
```

`python -m webhook.worker --every 20` keeps the worker running, one pass every 20 minutes.

## Test

```
docker compose up -d --wait
python -m pytest
```
