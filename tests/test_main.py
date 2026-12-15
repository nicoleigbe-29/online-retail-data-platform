from src.main import build_query


def test_full_load_query():
    query, params = build_query("customers")

    assert query == "SELECT * FROM shop.customers"
    assert params == {}


def test_incremental_query():
    watermark = "2026-12-01 10:00:00"

    query, params = build_query("orders", watermark)

    assert "WHERE updated_at > :watermark" in query
    assert params == {"watermark": watermark}