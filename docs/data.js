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
 "campaigns": [
  {
   "channel": "Direct",
   "orders": 1052.0,
   "sales": 483138.7,
   "net_sales": 421555.4,
   "product_cost": 210033.8,
   "spend": 0.0,
   "reported_roas": null,
   "real_roas": null,
   "profit": 211521.7
  },
  {
   "channel": "Organic search",
   "orders": 955.0,
   "sales": 429874.1,
   "net_sales": 360779.1,
   "product_cost": 180495.0,
   "spend": 0.0,
   "reported_roas": null,
   "real_roas": null,
   "profit": 180284.1
  },
  {
   "channel": "Not tracked",
   "orders": 798.0,
   "sales": 350818.0,
   "net_sales": 301667.2,
   "product_cost": 152393.9,
   "spend": 0.0,
   "reported_roas": null,
   "real_roas": null,
   "profit": 149273.3
  },
  {
   "channel": "brand_search",
   "orders": 499.0,
   "sales": 233409.3,
   "net_sales": 192479.3,
   "product_cost": 96350.1,
   "spend": 24494.0,
   "reported_roas": 12.1,
   "real_roas": 7.9,
   "profit": 71635.2
  },
  {
   "channel": "snap_retargeting",
   "orders": 509.0,
   "sales": 242175.2,
   "net_sales": 205358.5,
   "product_cost": 102332.9,
   "spend": 33835.2,
   "reported_roas": 14.1,
   "real_roas": 6.1,
   "profit": 69190.3
  },
  {
   "channel": "shopping_home",
   "orders": 869.0,
   "sales": 403013.0,
   "net_sales": 333883.7,
   "product_cost": 164802.8,
   "spend": 105186.3,
   "reported_roas": 5.3,
   "real_roas": 3.2,
   "profit": 63894.6
  },
  {
   "channel": "snap_prospecting",
   "orders": 849.0,
   "sales": 393096.5,
   "net_sales": 327620.7,
   "product_cost": 162737.3,
   "spend": 110235.3,
   "reported_roas": 6.2,
   "real_roas": 3.0,
   "profit": 54648.0
  },
  {
   "channel": "tiktok_prospecting",
   "orders": 708.0,
   "sales": 315817.4,
   "net_sales": 252255.9,
   "product_cost": 126767.8,
   "spend": 137534.5,
   "reported_roas": 4.3,
   "real_roas": 1.8,
   "profit": -12046.4
  }
 ],
 "funnel": [
  {
   "device": "mobile",
   "visits": 311306,
   "viewed": 193349,
   "added": 27037,
   "checkout": 14020,
   "purchased": 5838,
   "days": 88,
   "broken_days": 3
  },
  {
   "device": "desktop",
   "visits": 38540,
   "viewed": 24613,
   "added": 3768,
   "checkout": 2096,
   "purchased": 1369,
   "days": 91,
   "broken_days": 0
  },
  {
   "device": "tablet",
   "visits": 9031,
   "viewed": 5592,
   "added": 788,
   "checkout": 418,
   "purchased": 229,
   "days": 91,
   "broken_days": 0
  }
 ],
 "products": [
  {
   "product_id": "P026",
   "name": "Classic Clock",
   "views": 49959,
   "added": 1786,
   "orders": 484,
   "cart_percent": 3.6,
   "typical_percent": 12.7,
   "is_weak": true
  },
  {
   "product_id": "P019",
   "name": "Oak Vase",
   "views": 39499,
   "added": 1724,
   "orders": 450,
   "cart_percent": 4.4,
   "typical_percent": 12.7,
   "is_weak": true
  },
  {
   "product_id": "P021",
   "name": "Classic Blanket",
   "views": 33015,
   "added": 1624,
   "orders": 469,
   "cart_percent": 4.9,
   "typical_percent": 12.7,
   "is_weak": true
  },
  {
   "product_id": "P037",
   "name": "Modern Candle",
   "views": 24185,
   "added": 2534,
   "orders": 444,
   "cart_percent": 10.5,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P036",
   "name": "Classic Candle",
   "views": 23875,
   "added": 2394,
   "orders": 447,
   "cart_percent": 10.0,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P018",
   "name": "Linen Vase",
   "views": 22600,
   "added": 2415,
   "orders": 490,
   "cart_percent": 10.7,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P011",
   "name": "Classic Cushion",
   "views": 22208,
   "added": 2251,
   "orders": 442,
   "cart_percent": 10.1,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P013",
   "name": "Linen Cushion",
   "views": 21402,
   "added": 2215,
   "orders": 456,
   "cart_percent": 10.3,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P017",
   "name": "Modern Vase",
   "views": 20930,
   "added": 2115,
   "orders": 490,
   "cart_percent": 10.1,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P034",
   "name": "Oak Tray",
   "views": 20251,
   "added": 2312,
   "orders": 472,
   "cart_percent": 11.4,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P003",
   "name": "Linen Mug",
   "views": 19789,
   "added": 2486,
   "orders": 421,
   "cart_percent": 12.6,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P009",
   "name": "Oak Lamp",
   "views": 18701,
   "added": 2309,
   "orders": 502,
   "cart_percent": 12.3,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P007",
   "name": "Modern Lamp",
   "views": 17719,
   "added": 2473,
   "orders": 441,
   "cart_percent": 14.0,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P023",
   "name": "Linen Blanket",
   "views": 17514,
   "added": 2328,
   "orders": 419,
   "cart_percent": 13.3,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P005",
   "name": "Stone Mug",
   "views": 16730,
   "added": 2646,
   "orders": 445,
   "cart_percent": 15.8,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P012",
   "name": "Modern Cushion",
   "views": 16538,
   "added": 2099,
   "orders": 472,
   "cart_percent": 12.7,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P015",
   "name": "Stone Cushion",
   "views": 16473,
   "added": 2359,
   "orders": 470,
   "cart_percent": 14.3,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P006",
   "name": "Classic Lamp",
   "views": 16406,
   "added": 1699,
   "orders": 450,
   "cart_percent": 10.4,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P033",
   "name": "Linen Tray",
   "views": 15494,
   "added": 2013,
   "orders": 462,
   "cart_percent": 13.0,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P027",
   "name": "Modern Clock",
   "views": 15250,
   "added": 2324,
   "orders": 433,
   "cart_percent": 15.2,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P040",
   "name": "Stone Candle",
   "views": 14654,
   "added": 1928,
   "orders": 440,
   "cart_percent": 13.2,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P035",
   "name": "Stone Tray",
   "views": 14616,
   "added": 1953,
   "orders": 439,
   "cart_percent": 13.4,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P030",
   "name": "Stone Clock",
   "views": 14573,
   "added": 2194,
   "orders": 420,
   "cart_percent": 15.1,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P004",
   "name": "Oak Mug",
   "views": 14432,
   "added": 1651,
   "orders": 460,
   "cart_percent": 11.4,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P022",
   "name": "Modern Blanket",
   "views": 14399,
   "added": 1754,
   "orders": 476,
   "cart_percent": 12.2,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P001",
   "name": "Classic Mug",
   "views": 14360,
   "added": 1471,
   "orders": 443,
   "cart_percent": 10.2,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P032",
   "name": "Modern Tray",
   "views": 14094,
   "added": 1422,
   "orders": 503,
   "cart_percent": 10.1,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P028",
   "name": "Linen Clock",
   "views": 13804,
   "added": 2109,
   "orders": 508,
   "cart_percent": 15.3,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P008",
   "name": "Linen Lamp",
   "views": 13575,
   "added": 2153,
   "orders": 450,
   "cart_percent": 15.9,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P038",
   "name": "Linen Candle",
   "views": 13532,
   "added": 1545,
   "orders": 466,
   "cart_percent": 11.4,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P014",
   "name": "Oak Cushion",
   "views": 13488,
   "added": 1552,
   "orders": 473,
   "cart_percent": 11.5,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P002",
   "name": "Modern Mug",
   "views": 13024,
   "added": 1883,
   "orders": 436,
   "cart_percent": 14.5,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P029",
   "name": "Oak Clock",
   "views": 13023,
   "added": 1900,
   "orders": 460,
   "cart_percent": 14.6,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P031",
   "name": "Classic Tray",
   "views": 12589,
   "added": 1608,
   "orders": 469,
   "cart_percent": 12.8,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P010",
   "name": "Stone Lamp",
   "views": 12525,
   "added": 2049,
   "orders": 447,
   "cart_percent": 16.4,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P039",
   "name": "Oak Candle",
   "views": 11054,
   "added": 1844,
   "orders": 504,
   "cart_percent": 16.7,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P024",
   "name": "Oak Blanket",
   "views": 10897,
   "added": 1712,
   "orders": 451,
   "cart_percent": 15.7,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P020",
   "name": "Stone Vase",
   "views": 10614,
   "added": 1563,
   "orders": 442,
   "cart_percent": 14.7,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P025",
   "name": "Stone Blanket",
   "views": 10586,
   "added": 1441,
   "orders": 451,
   "cart_percent": 13.6,
   "typical_percent": 12.7,
   "is_weak": false
  },
  {
   "product_id": "P016",
   "name": "Classic Vase",
   "views": 9613,
   "added": 1456,
   "orders": 455,
   "cart_percent": 15.1,
   "typical_percent": 12.7,
   "is_weak": false
  }
 ],
 "missing": {
  "orders": 167,
  "sales": 76896.1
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
