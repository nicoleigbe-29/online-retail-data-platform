"""
Profile every source table and write the results to docs/source_profile.md.

    python src/explore.py

Read-only. Uses ONE connection and closes it. Run this on day 1 against the
real Supabase source: the output is the evidence for docs/data_quality.md.
"""
from datetime import datetime

from sqlalchemy import text

import db
from config import PROJECT_ROOT, SOURCE_SCHEMA, TABLES
from logger import get_logger

log = get_logger()
OUT = PROJECT_ROOT / "docs" / "source_profile.md"
MAX_DISTINCT_TO_LIST = 25

# Targeted data-quality checks. Each returns one number: how many rows are affected.
S = SOURCE_SCHEMA
CHECKS = [
    ("customers: duplicate emails (case/space-insensitive)",
     f"select coalesce(sum(n - 1), 0) from (select count(*) n from {S}.customers where email is not null "
     f"group by lower(trim(email)) having count(*) > 1) d"),
    ("customers: missing email", f"select count(*) from {S}.customers where email is null or trim(email) = ''"),
    ("customers: email with spaces or upper case",
     f"select count(*) from {S}.customers where email <> lower(trim(email))"),
    ("customers: missing first or last name",
     f"select count(*) from {S}.customers where nullif(trim(first_name), '') is null or nullif(trim(last_name), '') is null"),
    ("customers: signup_date in the future", f"select count(*) from {S}.customers where signup_date > current_date"),
    ("addresses: orphan customer_id",
     f"select count(*) from {S}.addresses a left join {S}.customers c using (customer_id) where c.customer_id is null"),
    ("addresses: missing city", f"select count(*) from {S}.addresses where nullif(trim(city), '') is null"),
    ("addresses: city not in Title Case / padded",
     f"select count(*) from {S}.addresses where city <> initcap(trim(city))"),
    ("products: unit_price <= 0 or null", f"select count(*) from {S}.products where coalesce(unit_price, 0) <= 0"),
    ("products: cost_price > unit_price", f"select count(*) from {S}.products where cost_price > unit_price"),
    ("products: missing category", f"select count(*) from {S}.products where category_id is null"),
    ("products: orphan category_id",
     f"select count(*) from {S}.products p left join {S}.categories c using (category_id) "
     f"where p.category_id is not null and c.category_id is null"),
    ("products: duplicate sku (case-insensitive)",
     f"select coalesce(sum(n - 1), 0) from (select count(*) n from {S}.products group by upper(trim(sku)) having count(*) > 1) d"),
    ("orders: orphan customer_id",
     f"select count(*) from {S}.orders o left join {S}.customers c using (customer_id) where c.customer_id is null"),
    ("orders: missing total_amount", f"select count(*) from {S}.orders where total_amount is null"),
    ("orders: negative total_amount", f"select count(*) from {S}.orders where total_amount < 0"),
    ("orders: order_date in the future", f"select count(*) from {S}.orders where order_date > now()"),
    ("orders: status not lower-case/trimmed", f"select count(*) from {S}.orders where status <> lower(trim(status))"),
    ("orders: no line items",
     f"select count(*) from {S}.orders o where not exists (select 1 from {S}.order_items i where i.order_id = o.order_id)"),
    ("orders: total_amount differs from sum of items by > 1",
     f"select count(*) from {S}.orders o join (select order_id, sum(quantity * unit_price * (1 - coalesce(discount_pct, 0) / 100.0)) s "
     f"from {S}.order_items group by order_id) i using (order_id) where abs(o.total_amount - i.s) > 1"),
    ("order_items: quantity <= 0 or null", f"select count(*) from {S}.order_items where coalesce(quantity, 0) <= 0"),
    ("order_items: unit_price <= 0 or null", f"select count(*) from {S}.order_items where coalesce(unit_price, 0) <= 0"),
    ("order_items: discount_pct null", f"select count(*) from {S}.order_items where discount_pct is null"),
    ("order_items: discount_pct outside 0..100",
     f"select count(*) from {S}.order_items where discount_pct < 0 or discount_pct > 100"),
    ("order_items: orphan order_id",
     f"select count(*) from {S}.order_items i left join {S}.orders o using (order_id) where o.order_id is null"),
    ("order_items: orphan product_id",
     f"select count(*) from {S}.order_items i left join {S}.products p using (product_id) where p.product_id is null"),
    ("payments: orphan order_id",
     f"select count(*) from {S}.payments p left join {S}.orders o using (order_id) where o.order_id is null"),
    ("payments: amount <= 0 or null", f"select count(*) from {S}.payments where coalesce(amount, 0) <= 0"),
    ("payments: duplicate transaction_ref",
     f"select coalesce(sum(n - 1), 0) from (select count(*) n from {S}.payments where transaction_ref is not null "
     f"group by transaction_ref having count(*) > 1) d"),
    ("all tables: updated_at null or before created_at",
     " + ".join(f"(select count(*) from {S}.{t.name} where updated_at is null or updated_at < created_at)" for t in TABLES)
     .join(["select ", ""])),
]


def profile_table(conn, table: str) -> list:
    lines = [f"\n## {table}\n"]
    n = conn.execute(text(f"select count(*) from {S}.{table}")).scalar_one()
    cols = conn.execute(text(
        "select column_name, data_type from information_schema.columns "
        "where table_schema = :s and table_name = :t order by ordinal_position"),
        {"s": S, "t": table}).all()
    lines.append(f"Rows: **{n:,}**\n")
    lines.append("| column | type | nulls | distinct | min | max |")
    lines.append("|---|---|---|---|---|---|")
    small_sets = []
    for col, dtype in cols:
        q = (f"select count(*) filter (where {col} is null), count(distinct {col}), "
             f"min({col})::text, max({col})::text from {S}.{table}")
        if dtype == "boolean":
            q = (f"select count(*) filter (where {col} is null), count(distinct {col}), "
                 f"min({col}::int)::text, max({col}::int)::text from {S}.{table}")
        nulls, distinct, mn, mx = conn.execute(text(q)).one()
        trunc = lambda v: (v or "")[:30].replace("|", "/")
        lines.append(f"| {col} | {dtype} | {nulls:,} | {distinct:,} | {trunc(mn)} | {trunc(mx)} |")
        if dtype in ("text", "character varying") and 0 < distinct <= MAX_DISTINCT_TO_LIST:
            small_sets.append(col)
    for col in small_sets:
        vals = conn.execute(text(
            f"select coalesce({col}, '<NULL>'), count(*) from {S}.{table} group by 1 order by 2 desc")).all()
        lines.append(f"\n`{col}` values: " + ", ".join(f"`{v!r}` ({c:,})" for v, c in vals))
    return lines


def main():
    engine = db.source_engine()
    out = [f"# Source data profile\n\nGenerated {datetime.now():%Y-%m-%d %H:%M} from schema `{S}` "
           f"by `src/explore.py`. Read-only.\n"]
    try:
        with engine.connect() as conn:
            conn.execute(text("set transaction read only"))
            out.append("\n## Data quality checks\n\n| check | rows affected |\n|---|---|")
            for label, sql in CHECKS:
                try:
                    out.append(f"| {label} | {conn.execute(text(sql)).scalar_one():,} |")
                except Exception as exc:  # one bad check shouldn't kill the profile
                    conn.rollback()
                    conn.execute(text("set transaction read only"))
                    out.append(f"| {label} | error: {str(exc).splitlines()[0][:80]} |")
            for t in TABLES:
                log.info("profiling %s", t.name)
                out.extend(profile_table(conn, t.name))
    finally:
        engine.dispose()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    log.info("Wrote %s", OUT)


if __name__ == "__main__":
    main()
