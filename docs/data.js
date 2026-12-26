const REPORT = {
 "first_day": "2026-09-01",
 "last_day": "2026-11-30",
 "raw": {
  "shop_orders": 8389,
  "shipping_orders": 8556,
  "status_events": 39627,
  "web_transactions": 7726,
  "web_funnel": 1380,
  "web_items": 4126,
  "ad_spend": 460,
  "product_costs": 56
 },
 "warehouse": {
  "fact_orders": 8557,
  "fact_order_items": 19128,
  "fact_item_price_adjustments": 7225,
  "fact_status_events": 39627,
  "fact_web_transactions": 7475,
  "fact_web_funnel": 276,
  "fact_web_items": 3680,
  "fact_ad_spend": 460,
  "dim_product_cost": 56
 },
 "problems": {
  "missing_orders": 168,
  "missing_sales": 76996,
  "misleading_statuses": 211,
  "repeated_purchases": 251,
  "untracked_orders": 1083,
  "broken_days": 3,
  "other_product_numbers": 354,
  "currency_difference": 282688,
  "lines_with_two_discounts": 615
 },
 "checks": [
  {
   "name": "ad spend matches the source",
   "level": "error",
   "bad_rows": 0
  },
  {
   "name": "every order is in one channel",
   "level": "error",
   "bad_rows": 0
  },
  {
   "name": "every raw order is in the warehouse once",
   "level": "error",
   "bad_rows": 0
  },
  {
   "name": "finished orders stay finished",
   "level": "error",
   "bad_rows": 0
  },
  {
   "name": "order status matches its events",
   "level": "error",
   "bad_rows": 0
  },
  {
   "name": "order totals match the source",
   "level": "error",
   "bad_rows": 0
  },
  {
   "name": "price minus discounts is the price paid",
   "level": "error",
   "bad_rows": 0
  },
  {
   "name": "product lines add up to their order",
   "level": "error",
   "bad_rows": 0
  },
  {
   "name": "products plus shipping make the order total",
   "level": "error",
   "bad_rows": 0
  },
  {
   "name": "visits and product views match the source",
   "level": "error",
   "bad_rows": 0
  },
  {
   "name": "changed orders waiting for more than an hour",
   "level": "warning",
   "bad_rows": 0
  },
  {
   "name": "days when two analytics reports show different purchases",
   "level": "warning",
   "bad_rows": 0
  },
  {
   "name": "days with a funnel step that was not recorded",
   "level": "warning",
   "bad_rows": 3
  },
  {
   "name": "open orders with no news for 10 days",
   "level": "warning",
   "bad_rows": 0
  },
  {
   "name": "orders with a city that is not in the mapping",
   "level": "warning",
   "bad_rows": 0
  },
  {
   "name": "orders with no status",
   "level": "warning",
   "bad_rows": 1
  },
  {
   "name": "paid orders from a campaign with no spend",
   "level": "warning",
   "bad_rows": 0
  },
  {
   "name": "sold products with no cost",
   "level": "warning",
   "bad_rows": 0
  },
  {
   "name": "viewed products that are not in the catalogue",
   "level": "warning",
   "bad_rows": 0
  },
  {
   "name": "web purchases with no order",
   "level": "warning",
   "bad_rows": 1
  }
 ]
};
