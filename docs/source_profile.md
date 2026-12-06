# Source data profile

Generated 2026-12-06 09:45 from schema `shop` by `src/explore.py`. Read-only.


## Data quality checks

| check | rows affected |
|---|---|
| customers: duplicate emails (case/space-insensitive) | 10 | 
| customers: missing email | 15 |
| customers: email with spaces or upper case | 18 |
| customers: missing first or last name | 0 |
| customers: signup_date in the future | 0 |
| addresses: orphan customer_id | 0 |
| addresses: missing city | 0 |
| addresses: city not in Title Case / padded | 0 |
| products: unit_price <= 0 or null | 0 |
| products: cost_price > unit_price | 0 |
| products: missing category | 0 |
| products: orphan category_id | 0 |
| products: duplicate sku (case-insensitive) | 0 |
| orders: orphan customer_id | 0 |
| orders: missing total_amount | 0 |
| orders: negative total_amount | 1 |
| orders: order_date in the future | 6 |
| orders: status not lower-case/trimmed | 137 |
| orders: no line items | 15 |
| orders: total_amount differs from sum of items by > 1 | 7 |
| order_items: quantity <= 0 or null | 5 |
| order_items: unit_price <= 0 or null | 0 |
| order_items: discount_pct null | 0 |
| order_items: discount_pct outside 0..100 | 0 |
| order_items: orphan order_id | 0 |
| order_items: orphan product_id | 0 |
| payments: orphan order_id | 0 |
| payments: amount <= 0 or null | 0 |
| payments: duplicate transaction_ref | 6 |
| all tables: updated_at null or before created_at | 0 |

## categories

Rows: **8**

| column | type | nulls | distinct | min | max |
|---|---|---|---|---|---|
| category_id | integer | 0 | 8 | 1 | 8 |
| category_name | text | 0 | 8 | Beauty & Personal Care | Toys & Games |
| description | text | 0 | 8 | Appliances, cookware and decor | Toys, puzzles and board games |
| created_at | timestamp with time zone | 0 | 1 | 2025-10-19 04:14:12.788698+00 | 2025-10-19 04:14:12.788698+00 |
| updated_at | timestamp with time zone | 0 | 1 | 2025-10-19 04:14:12.788698+00 | 2025-10-19 04:14:12.788698+00 |

`category_name` values: `'Groceries'` (1), `'Electronics'` (1), `'Home & Kitchen'` (1), `'Beauty & Personal Care'` (1), `'Books & Stationery'` (1), `'Fashion'` (1), `'Sports & Outdoors'` (1), `'Toys & Games'` (1)

`description` values: `'Clothing, bags and accessories'` (1), `'Phones, audio and accessories'` (1), `'Skincare, fragrance and grooming'` (1), `'Food and household staples'` (1), `'Toys, puzzles and board games'` (1), `'Appliances, cookware and decor'` (1), `'Fitness and outdoor equipment'` (1), `'Books, notebooks and office supplies'` (1)

## products

Rows: **48**

| column | type | nulls | distinct | min | max |
|---|---|---|---|---|---|
| product_id | bigint | 0 | 48 | 1 | 48 |
| category_id | integer | 0 | 8 | 1 | 8 |
| sku | text | 0 | 48 | SKU-0001 | SKU-0048 |
| product_name | text | 0 | 48 | Ankara Shirt | Yoga Mat |
| unit_price | numeric | 0 | 36 | 1800.00 | 35000.00 |
| cost_price | numeric | 5 | 34 | 1170.00 | 22750.00 |
| is_active | boolean | 0 | 1 | 1 | 1 |
| created_at | timestamp with time zone | 0 | 1 | 2025-10-19 04:22:21.275259+00 | 2025-10-19 04:22:21.275259+00 |
| updated_at | timestamp with time zone | 0 | 1 | 2025-10-19 04:22:21.275259+00 | 2025-10-19 04:22:21.275259+00 |

## customers

Rows: **310**

| column | type | nulls | distinct | min | max |
|---|---|---|---|---|---|
| customer_id | bigint | 0 | 310 | 1 | 310 |
| first_name | text | 0 | 28 | Adebayo | Zainab |
| last_name | text | 0 | 20 | Abubakar | Salami |
| email | text | 15 | 285 | adebayo.abubakar134@example.co | zainab.onyeka201@example.com |
| phone | text | 12 | 288 | 07010220603 | 09039971693 |
| signup_date | date | 0 | 251 | 2025-04-05 | 2026-11-23 |
| is_active | boolean | 0 | 2 | 0 | 1 |
| created_at | timestamp with time zone | 0 | 251 | 2025-04-05 10:00:00+00 | 2026-11-23 10:00:00+00 |
| updated_at | timestamp with time zone | 0 | 251 | 2025-04-05 10:00:00+00 | 2026-11-23 10:00:00+00 |

`last_name` values: `'Okonkwo'` (22), `'Abubakar'` (20), `'Balogun'` (19), `'Bello'` (19), `'Okafor'` (18), `'Salami'` (18), `'Obi'` (17), `'Musa'` (16), `'Ibekwe'` (16), `'Lawal'` (16), `'Adeyemi'` (15), `'Nwosu'` (15), `'Danjuma'` (15), `'Afolabi'` (14), `'Ogunleye'` (13), `'Adeleke'` (13), `'Akinde'` (12), `'Onyeka'` (12), `'Fashola'` (11), `'Eze'` (9)

## addresses

Rows: **465**

| column | type | nulls | distinct | min | max |
|---|---|---|---|---|---|
| address_id | bigint | 0 | 465 | 1 | 465 |
| customer_id | bigint | 0 | 310 | 1 | 310 |
| address_type | text | 0 | 2 | billing | shipping |
| address_line | text | 0 | 349 | 1 Adeola Odeku Street | 99 Ahmadu Bello Way |
| city | text | 0 | 8 | Abeokuta | Port Harcourt |
| state | text | 0 | 8 | Edo | Rivers |
| country | text | 0 | 1 | Nigeria | Nigeria |
| postal_code | text | 465 | 0 |  |  |
| is_default | boolean | 0 | 2 | 0 | 1 |
| created_at | timestamp with time zone | 0 | 251 | 2025-04-05 10:00:00+00 | 2026-11-23 10:00:00+00 |
| updated_at | timestamp with time zone | 0 | 251 | 2025-04-05 10:00:00+00 | 2026-11-23 10:00:00+00 |

`address_type` values: `'shipping'` (310), `'billing'` (155)

`city` values: `'Kano'` (63), `'Ibadan'` (63), `'Lagos'` (61), `'Port Harcourt'` (60), `'Abeokuta'` (57), `'Abuja'` (57), `'Enugu'` (56), `'Benin City'` (48)

`state` values: `'Oyo'` (63), `'Kano'` (63), `'Lagos'` (61), `'Rivers'` (60), `'FCT'` (57), `'Ogun'` (57), `'Enugu'` (56), `'Edo'` (48)

`country` values: `'Nigeria'` (465)

## orders

Rows: **1,500**

| column | type | nulls | distinct | min | max |
|---|---|---|---|---|---|
| order_id | bigint | 0 | 1,500 | 1 | 1500 |
| customer_id | bigint | 0 | 309 | 1 | 310 |
| shipping_address_id | bigint | 0 | 309 | 1 | 310 |
| order_date | timestamp with time zone | 0 | 1,214 | 2026-01-28 08:02:32.065959+00 | 2026-12-13 04:26:23.138557+00 |
| status | text | 0 | 8 | cancelled | shipped |
| total_amount | numeric | 0 | 1,053 | -5500.00 | 230600.00 |
| created_at | timestamp with time zone | 0 | 1,213 | 2026-01-28 08:02:32.065959+00 | 2026-11-23 04:26:23.138557+00 |
| updated_at | timestamp with time zone | 0 | 1,213 | 2026-01-28 08:02:32.065959+00 | 2026-11-23 04:26:23.138557+00 |

`status` values: `'completed'` (822), `'shipped'` (153), `'processing'` (126), `'cancelled'` (118), `'pending'` (85), `'Completed'` (69), `'COMPLETE'` (68), `'refunded'` (59)

## order_items

Rows: **3,651**

| column | type | nulls | distinct | min | max |
|---|---|---|---|---|---|
| order_item_id | bigint | 0 | 3,651 | 1 | 3691 |
| order_id | bigint | 0 | 1,485 | 1 | 1500 |
| product_id | bigint | 0 | 48 | 1 | 48 |
| quantity | integer | 0 | 4 | -1 | 3 |
| unit_price | numeric | 0 | 36 | 1800.00 | 35000.00 |
| discount_pct | numeric | 0 | 4 | 0.00 | 15.00 |
| created_at | timestamp with time zone | 0 | 1,203 | 2026-01-28 08:02:32.065959+00 | 2026-12-13 04:26:23.138557+00 |
| updated_at | timestamp with time zone | 0 | 1,203 | 2026-01-28 08:02:32.065959+00 | 2026-12-13 04:26:23.138557+00 |

## payments

Rows: **1,583**

| column | type | nulls | distinct | min | max |
|---|---|---|---|---|---|
| payment_id | bigint | 0 | 1,583 | 1 | 1583 |
| order_id | bigint | 0 | 1,484 | 1 | 1500 |
| payment_method | text | 0 | 5 | bank_transfer | wallet |
| payment_status | text | 0 | 4 | failed | successful |
| amount | numeric | 0 | 1,055 | 1620.00 | 230600.00 |
| transaction_ref | text | 85 | 1,492 | TXN-00000001-C4CA | TXN-DUPLICATE-REF |
| paid_at | timestamp with time zone | 302 | 1,048 | 2026-01-28 08:07:32.065959+00 | 2026-11-23 04:31:23.138557+00 |
| created_at | timestamp with time zone | 0 | 1,298 | 2026-01-28 08:03:32.065959+00 | 2026-11-23 04:27:23.138557+00 |
| updated_at | timestamp with time zone | 0 | 1,298 | 2026-01-28 08:03:32.065959+00 | 2026-11-23 04:27:23.138557+00 |

`payment_method` values: `'bank_transfer'` (349), `'ussd'` (327), `'pay_on_delivery'` (313), `'wallet'` (307), `'card'` (287)

`payment_status` values: `'successful'` (1,222), `'failed'` (217), `'pending'` (85), `'refunded'` (59)
