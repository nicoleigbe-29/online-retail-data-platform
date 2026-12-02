"""
Simulate a day of activity on the LOCAL mock source, so you can prove that the
incremental load picks up only new or changed rows.

It:
  * inserts new orders (+ items + payments)
  * moves some existing orders forward in status (pending -> processing -> ...)
  * moves a random customer to another city and raises product 1's price (to exercise SCD Type 2)

Usage:
    python tests/mock_source/simulate_changes.py "postgresql://user:pass@localhost:5432/mock_source"
"""
import random
import sys
from datetime import datetime, timezone

import psycopg2

random.seed()
NEXT = {"pending": "processing", "processing": "shipped", "shipped": "delivered"}


def main(dsn):
    now = datetime.now(timezone.utc)
    with psycopg2.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select max(order_id), (select max(order_item_id) from shop.order_items), "
                    "(select max(payment_id) from shop.payments) from shop.orders")
        oid, iid, pyid = cur.fetchone()
        cur.execute("select customer_id from shop.customers order by random() limit 40")
        custs = [r[0] for r in cur.fetchall()]
        cur.execute("select product_id, abs(unit_price) from shop.products where unit_price > 0")
        prods = cur.fetchall()

        new_orders = 0
        for c in custs:
            oid += 1
            new_orders += 1
            total = 0
            for _ in range(random.randint(1, 3)):
                iid += 1
                pid, price = random.choice(prods)
                qty = random.randint(1, 3)
                total += float(price) * qty
                cur.execute("insert into shop.order_items values (%s,%s,%s,%s,%s,0,%s,%s)",
                            (iid, oid, pid, qty, price, now, now))
            cur.execute("insert into shop.orders values (%s,%s,null,%s,'pending',%s,%s,%s)",
                        (oid, c, now, round(total, 2), now, now))
            pyid += 1
            cur.execute("insert into shop.payments values (%s,%s,'card','success',%s,%s,%s,%s,%s)",
                        (pyid, oid, round(total, 2), f"TX{pyid:08d}", now, now, now))

        moved = 0
        cur.execute("select order_id, lower(trim(status)) from shop.orders "
                    "where lower(trim(status)) in ('pending','processing','shipped') "
                    "order by random() limit 60")
        for order_id, st in cur.fetchall():
            cur.execute("update shop.orders set status=%s, updated_at=%s where order_id=%s",
                        (NEXT[st], now, order_id))
            moved += 1

        city, state = random.choice([("Abuja", "FCT"), ("Enugu", "Enugu"), ("Kano", "Kano"), ("Uyo", "Akwa Ibom")])
        cur.execute("update shop.addresses set city=%s, state=%s, updated_at=%s "
                    "where address_id = (select address_id from shop.addresses where is_default "
                    "and coalesce(city, '') <> %s order by random() limit 1) "
                    "returning customer_id", (city, state, now, city))
        moved_cust = cur.fetchone()[0]
        cur.execute("update shop.customers set updated_at=%s where customer_id=%s", (now, moved_cust))
        cur.execute("update shop.products set unit_price = round(abs(unit_price)*1.10, 2), updated_at=%s "
                    "where product_id = 1", (now,))
    print(f"inserted {new_orders} new orders, advanced {moved} order statuses, "
          f"moved customer {moved_cust} to {city}, raised price of product 1 by 10%")


if __name__ == "__main__":
    main(sys.argv[1])
