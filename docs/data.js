const REPORT = {
 "first_day": "2026-09-01",
 "last_day": "2026-11-30",
 "settled_day": "2026-11-09",
 "totals": {
  "orders": 8509,
  "sales": 3796952.6,
  "cancelled": 202573.9,
  "returned": 352727.8,
  "net_sales": 3241650.9
 },
 "weeks": [
  {
   "week_start": "2026-09-01",
   "orders": 592,
   "kept": 229150.9,
   "lost": 39423.5,
   "settled": true
  },
  {
   "week_start": "2026-09-08",
   "orders": 591,
   "kept": 226812.4,
   "lost": 47547.4,
   "settled": true
  },
  {
   "week_start": "2026-09-15",
   "orders": 625,
   "kept": 233212.8,
   "lost": 48771.1,
   "settled": true
  },
  {
   "week_start": "2026-09-22",
   "orders": 586,
   "kept": 238758.3,
   "lost": 42771.5,
   "settled": true
  },
  {
   "week_start": "2026-09-29",
   "orders": 615,
   "kept": 227935.7,
   "lost": 45632.2,
   "settled": true
  },
  {
   "week_start": "2026-10-06",
   "orders": 686,
   "kept": 270120.2,
   "lost": 40188.5,
   "settled": true
  },
  {
   "week_start": "2026-10-13",
   "orders": 631,
   "kept": 258071.1,
   "lost": 43355.2,
   "settled": true
  },
  {
   "week_start": "2026-10-20",
   "orders": 636,
   "kept": 238953.5,
   "lost": 50609.3,
   "settled": true
  },
  {
   "week_start": "2026-10-27",
   "orders": 630,
   "kept": 230827.6,
   "lost": 45232.0,
   "settled": true
  },
  {
   "week_start": "2026-11-03",
   "orders": 647,
   "kept": 241757.4,
   "lost": 52212.0,
   "settled": true
  },
  {
   "week_start": "2026-11-10",
   "orders": 641,
   "kept": 228571.5,
   "lost": 44699.1,
   "settled": false
  },
  {
   "week_start": "2026-11-17",
   "orders": 634,
   "kept": 250712.0,
   "lost": 33046.1,
   "settled": false
  },
  {
   "week_start": "2026-11-24",
   "orders": 995,
   "kept": 366767.6,
   "lost": 21813.9,
   "settled": false
  }
 ],
 "groups": [
  {
   "reason": "COD, returned after a failed delivery",
   "orders": 377,
   "sales": 168933.5,
   "percent": 37.1
  },
  {
   "reason": "Cancelled before delivery",
   "orders": 324,
   "sales": 147496.1,
   "percent": 32.4
  },
  {
   "reason": "Card or wallet, returned",
   "orders": 240,
   "sales": 110471.5,
   "percent": 24.2
  },
  {
   "reason": "COD, returned with no failed delivery",
   "orders": 54,
   "sales": 28841.5,
   "percent": 6.3
  }
 ],
 "payments": [
  {
   "payment_method": "COD",
   "orders": 2204,
   "cancelled_percent": 4.6,
   "returned_percent": 20.0
  },
  {
   "payment_method": "WALLET",
   "orders": 915,
   "cancelled_percent": 6.4,
   "returned_percent": 7.0
  },
  {
   "payment_method": "CARD",
   "orders": 3120,
   "cancelled_percent": 5.2,
   "returned_percent": 5.6
  }
 ],
 "failed": [
  {
   "failed_attempts": 0,
   "is_cod": false,
   "orders": 3005,
   "returned_percent": 4.4
  },
  {
   "failed_attempts": 0,
   "is_cod": true,
   "orders": 1356,
   "returned_percent": 4.0
  },
  {
   "failed_attempts": 1,
   "is_cod": false,
   "orders": 408,
   "returned_percent": 11.3
  },
  {
   "failed_attempts": 1,
   "is_cod": true,
   "orders": 311,
   "returned_percent": 39.9
  },
  {
   "failed_attempts": 2,
   "is_cod": false,
   "orders": 413,
   "returned_percent": 15.3
  },
  {
   "failed_attempts": 2,
   "is_cod": true,
   "orders": 422,
   "returned_percent": 60.0
  }
 ],
 "missing": {
  "orders": 167,
  "sales": 76896.1
 },
 "checks": [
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
   "name": "changed orders waiting for more than an hour",
   "level": "warning",
   "bad_rows": 0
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
  }
 ]
};
