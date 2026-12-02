"""
Build a LOCAL imitation of the Supabase `shop` schema for offline testing.

Why: the real source is shared and read-only. This mock lets you (or a grader)
run the whole pipeline end to end on a laptop, and it deliberately contains the
same kinds of problems the brief warns about: missing values, duplicates,
inconsistent text, invalid numbers.

Usage:
    python tests/mock_source/create_mock_source.py "postgresql://user:pass@localhost:5432/mock_source"

Never point this at the real source database. It drops and recreates `shop`.
"""
import random
import sys
from datetime import datetime, timedelta, timezone

import psycopg2
from psycopg2.extras import execute_values

random.seed(42)
NOW = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
START = NOW - timedelta(days=540)

DDL = """
drop schema if exists shop cascade;
create schema shop;
create table shop.categories (
  category_id int primary key, category_name text unique, description text,
  created_at timestamptz, updated_at timestamptz);
create table shop.customers (
  customer_id bigint primary key, first_name text, last_name text, email text,
  phone text, signup_date date, is_active boolean,
  created_at timestamptz, updated_at timestamptz);
create table shop.addresses (
  address_id bigint primary key, customer_id bigint, address_type text,
  address_line text, city text, state text, country text, postal_code text,
  is_default boolean, created_at timestamptz, updated_at timestamptz);
create table shop.products (
  product_id bigint primary key, category_id int, sku text unique, product_name text,
  unit_price numeric(12,2), cost_price numeric(12,2), is_active boolean,
  created_at timestamptz, updated_at timestamptz);
create table shop.orders (
  order_id bigint primary key, customer_id bigint, shipping_address_id bigint,
  order_date timestamptz, status text, total_amount numeric(14,2),
  created_at timestamptz, updated_at timestamptz);
create table shop.order_items (
  order_item_id bigint primary key, order_id bigint, product_id bigint,
  quantity int, unit_price numeric(12,2), discount_pct numeric(5,2),
  created_at timestamptz, updated_at timestamptz);
create table shop.payments (
  payment_id bigint primary key, order_id bigint, payment_method text,
  payment_status text, amount numeric(14,2), transaction_ref text, paid_at timestamptz,
  created_at timestamptz, updated_at timestamptz);
"""

FIRST = ["Ada", "Chinedu", "Tunde", "Ngozi", "Ifeoma", "Emeka", "Bola", "Kemi", "Musa",
         "Aisha", "Osaro", "Efe", "Isoken", "Yemi", "Uche", "Zainab", "Femi", "Halima"]
LAST = ["Okafor", "Adeyemi", "Bello", "Eze", "Igbe", "Ogunleye", "Ibrahim", "Nwosu",
        "Osagie", "Balogun", "Abubakar", "Okon", "Uduak", "Lawal"]
# (city, state) pairs, written in messy ways on purpose further down
PLACES = [("Lagos", "Lagos"), ("Ikeja", "Lagos"), ("Abuja", "FCT"), ("Benin City", "Edo"),
          ("Port Harcourt", "Rivers"), ("Ibadan", "Oyo"), ("Kano", "Kano"), ("Enugu", "Enugu"),
          ("Kaduna", "Kaduna"), ("Uyo", "Akwa Ibom"), ("Abeokuta", "Ogun"), ("Jos", "Plateau")]
CATS = ["Electronics", "Phones & Tablets", "Home & Kitchen", "Fashion", "Beauty",
        "Sports", "Books", "Toys", "Groceries", "Computing", "Baby Products", "Automotive"]
STATUS_FLOW = ["pending", "processing", "shipped", "delivered"]


def messy_text(s):
    """Randomly mangle casing / whitespace like a real hand-entered system would."""
    r = random.random()
    if r < 0.06:
        return s.upper()
    if r < 0.12:
        return s.lower()
    if r < 0.17:
        return f"  {s} "
    return s


def rand_ts(a, b):
    return a + timedelta(seconds=random.randint(0, int((b - a).total_seconds())))


def build():
    cats, custs, addrs, prods, orders, items, pays = [], [], [], [], [], [], []

    for i, name in enumerate(CATS, 1):
        ts = START - timedelta(days=30)
        cats.append((i, name, None if i % 5 == 0 else f"All {name.lower()}", ts, ts))

    # ---- customers (with duplicate people, bad emails, null names)
    for cid in range(1, 2001):
        fn, ln = random.choice(FIRST), random.choice(LAST)
        email = f"{fn}.{ln}{cid}@example.com".lower()
        if random.random() < 0.05:
            email = email.upper()
        if random.random() < 0.03:
            email = f" {email} "
        if random.random() < 0.02:
            email = None
        phone = random.choice([f"+234{random.randint(7000000000, 9099999999)}",
                               f"0{random.randint(7000000000, 9099999999)}",
                               f"234-{random.randint(700, 909)}-{random.randint(1000000, 9999999)}"])
        if random.random() < 0.04:
            phone = None
        signup = rand_ts(START - timedelta(days=200), NOW - timedelta(days=5))
        created = signup
        custs.append([cid, messy_text(fn) if random.random() > 0.02 else None, messy_text(ln),
                      email, phone, signup.date(), random.random() > 0.08, created, created])
    # duplicate customers: same person registered twice (same email, new id)
    for k in range(60):
        src = random.choice(custs[:1900])
        if not src[3]:
            continue
        dup = list(src)
        dup[0] = 2001 + k
        dup[3] = src[3].strip().upper() if random.random() < 0.5 else src[3]
        dup[7] = dup[8] = min(src[7] + timedelta(days=random.randint(1, 60)), NOW - timedelta(days=2))
        custs.append(dup)

    # ---- addresses (messy city/state/country spellings)
    aid = 0
    for c in custs:
        for j in range(random.choice([1, 1, 2])):
            aid += 1
            city, state = random.choice(PLACES)
            country = random.choice(["Nigeria"] * 8 + ["nigeria", "NG", "NGA", " Nigeria "])
            st = random.choice([state, state, state.upper(), state.lower(), f"{state} State"])
            if random.random() < 0.03:
                city = None
            addrs.append([aid, c[0], "shipping" if j == 0 else random.choice(["billing", "Billing", "SHIPPING"]),
                          f"{random.randint(1, 200)} {random.choice(LAST)} Street",
                          messy_text(city) if city else None, st, country,
                          None if random.random() < 0.1 else f"{random.randint(100000, 999999)}",
                          j == 0, c[7], c[7]])
    # orphan address (customer does not exist)
    aid += 1
    addrs.append([aid, 999999, "shipping", "1 Ghost Road", "Lagos", "Lagos", "Nigeria", None, True, START, START])

    # ---- products (negative price, cost > price, null category, bad sku case)
    for pid in range(1, 201):
        cat = random.randint(1, len(CATS))
        price = round(random.uniform(1500, 450000), 2)
        cost = round(price * random.uniform(0.45, 0.85), 2)
        if pid % 37 == 0:
            price = -price                       # invalid: negative price
        if pid % 41 == 0:
            cost = price * 1.3                   # cost above price
        if pid % 53 == 0:
            cat = None                           # missing category
        ts = START - timedelta(days=random.randint(1, 30))
        prods.append([pid, cat, f"SKU-{pid:05d}" if pid % 29 else f"sku-{pid:05d}",
                      messy_text(f"{CATS[(cat or 1) - 1]} item {pid}"), price, cost,
                      pid % 17 != 0, ts, ts])

    # ---- orders, items, payments
    addr_by_cust = {}
    for a in addrs:
        addr_by_cust.setdefault(a[1], []).append(a[0])
    oid = iid = pyid = 0
    for _ in range(15000):
        oid += 1
        c = random.choice(custs)
        odate = rand_ts(max(c[7], START), NOW - timedelta(hours=1))
        age = (NOW - odate).days
        if random.random() < 0.08:
            status = "cancelled"
        elif random.random() < 0.03:
            status = "returned"
        else:
            status = STATUS_FLOW[min(3, age // 3)] if age < 12 else "delivered"
        raw_status = random.choice([status] * 6 + [status.upper(), status.capitalize(), f"{status} "])
        updated = odate + timedelta(days=min(age, random.randint(0, 10)))
        total = 0.0
        for _ in range(random.choice([1, 1, 2, 2, 3, 4, 5])):
            iid += 1
            p = random.choice(prods)
            qty = random.choice([1, 1, 1, 2, 2, 3, 5])
            if random.random() < 0.004:
                qty = 0                          # invalid
            if random.random() < 0.003:
                qty = -qty or -1                 # invalid
            disc = random.choice([0, 0, 0, 0, 5, 10, 15, 20])
            if random.random() < 0.01:
                disc = None
            if random.random() < 0.003:
                disc = 150                       # invalid > 100
            pid = p[0] if random.random() > 0.002 else 99999   # orphan product
            price = abs(p[4])
            items.append([iid, oid, pid, qty, price, disc, odate, odate])
            total += max(qty, 0) * price * (1 - (disc or 0) / 100)
        total = round(total, 2)
        if random.random() < 0.02:
            total = None
        ship = random.choice(addr_by_cust.get(c[0], [None]))
        orders.append([oid, c[0], ship, odate, raw_status, total, odate, updated])
        # payments: sometimes a failed attempt before success
        if status in ("pending",) and random.random() < 0.6:
            continue
        attempts = ["failed", "success"] if random.random() < 0.12 else ["success"]
        if status == "cancelled":
            attempts = random.choice([["failed"], ["success", "refunded"], ["failed"]])
        method = random.choice(["card", "card", "bank_transfer", "ussd", "wallet", "pay_on_delivery"])
        for st in attempts:
            pyid += 1
            m = random.choice([method, method, method.upper(), method.replace("_", " ").title()])
            pst = random.choice([st, st, st.upper(), {"success": "successful", "failed": "FAILED",
                                                      "refunded": "Refunded"}[st]])
            paid = odate + timedelta(minutes=random.randint(1, 600))
            pays.append([pyid, oid, m, pst, total if total is not None else 0, f"TX{pyid:08d}",
                         paid if st != "failed" else None, paid, paid])
            if random.random() < 0.004:
                pyid += 1                        # duplicate transaction_ref (double insert)
                pays.append([pyid, oid, m, pst, total or 0, f"TX{pyid - 1:08d}",
                             paid if st != "failed" else None, paid, paid])
    # a few negative / null amounts
    for p in random.sample(pays, 25):
        p[4] = -abs(p[4] or 100)
    return cats, custs, addrs, prods, orders, items, pays


def main(dsn):
    data = build()
    names = ["categories", "customers", "addresses", "products", "orders", "order_items", "payments"]
    with psycopg2.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute(DDL)
        for name, rows in zip(names, data):
            execute_values(cur, f"insert into shop.{name} values %s", rows, page_size=5000)
            print(f"shop.{name}: {len(rows)} rows")
        # behave like the real read-only learner account
        cur.execute("grant usage on schema shop to learner_ro; "
                    "grant select on all tables in schema shop to learner_ro;")
    print("mock source ready")


if __name__ == "__main__":
    main(sys.argv[1])
