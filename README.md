# E-commerce data platform

A data pipeline for a synthetic online store. It pulls orders from two APIs, receives status changes through a webhook, and builds a checked PostgreSQL warehouse and a sales report.

**[Open the report](https://mohamed171999.github.io/ecommerce-data-platform/)** | [Design and business rules](docs/DESIGN.md)

```
Shop API ---------\
Shipping API ------> raw -> staging -> warehouse -> checks -> report
Shipping webhook -/
```

## What it handles

| Problem | What the pipeline does |
|---|---|
| The API fails in the middle of a load | Stops at that day and sends an alert. The next run starts from it, so no day is lost |
| An old order is delivered or returned | The webhook reports it, and only that order is fetched again |
| The same event arrives twice or late | Each event is stored once, and events are ordered by the time they happened |
| A courier scan or a note is recorded after the delivery | A finished order never reopens, and notes are not a status |
| An order never reaches the shop's API | It is taken from the shipping system and labelled |
| One product has two discounts | The discounts are added up first, so the sale is counted once |
| An update produces wrong numbers | Checks cancel it, and the previous numbers stay |

The source systems are simulated, because real company data cannot be published. The code was written with AI assistance.

**Status:** in progress. Orders and status changes flow from the two APIs and the webhook to a checked warehouse and a report. Web analytics, ad spend and product cost come next.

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
| `POST /demo/fail-day` | Makes one day fail, to test recovery |
| `POST /demo/clock` | Moves the store's clock, so new orders appear and new statuses are sent to the webhook |

The shop needs the header `Authorization: Bearer demo-shop-token`. It answers 429 to every seventh call on purpose.

## Run the pipeline

With the store running, in a second terminal (Docker is needed):

```
docker compose up -d --wait
python pipeline.py
```

This runs the steps below in order, writes the report to `docs/`, and stops at the first step that fails:

```
python -m extract.run shop
python -m extract.run shipping
python -m webhook.worker
python -m warehouse.build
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
