"""
Unit tests for the extract/load logic that need no database.

    python -m unittest discover -s tests -v
"""
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
from sqlalchemy.exc import OperationalError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import db  # noqa: E402
from config import LOOKBACK_MINUTES, TableConfig  # noqa: E402
from extract import build_query  # noqa: E402
from load import to_records  # noqa: E402
from main import max_cursor  # noqa: E402

ORDERS = TableConfig("orders", "order_id", "incremental")
PRODUCTS = TableConfig("products", "product_id", "full")


class BuildQueryTests(unittest.TestCase):
    def test_full_load_reads_everything(self):
        sql, params = build_query(PRODUCTS, datetime.now(timezone.utc))
        self.assertNotIn("where", str(sql).lower())
        self.assertEqual(params, {})

    def test_first_incremental_run_reads_everything(self):
        sql, params = build_query(ORDERS, None)
        self.assertNotIn("where", str(sql).lower())

    def test_incremental_uses_watermark_minus_lookback(self):
        wm = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
        sql, params = build_query(ORDERS, wm)
        self.assertIn("coalesce(updated_at, created_at) >= :since", str(sql))
        self.assertEqual(params["since"], wm - timedelta(minutes=LOOKBACK_MINUTES))


class WatermarkTests(unittest.TestCase):
    def test_max_cursor_falls_back_to_created_at(self):
        df = pd.DataFrame({
            "updated_at": [pd.Timestamp("2026-01-01", tz="UTC"), pd.NaT],
            "created_at": [pd.Timestamp("2025-01-01", tz="UTC"), pd.Timestamp("2026-06-01", tz="UTC")],
        })
        self.assertEqual(max_cursor(df, None), datetime(2026, 6, 1, tzinfo=timezone.utc))

    def test_max_cursor_never_moves_backwards(self):
        current = datetime(2027, 1, 1, tzinfo=timezone.utc)
        df = pd.DataFrame({"updated_at": [pd.Timestamp("2026-01-01", tz="UTC")],
                           "created_at": [pd.Timestamp("2026-01-01", tz="UTC")]})
        self.assertEqual(max_cursor(df, current), current)


class LoadTests(unittest.TestCase):
    def test_nan_and_nat_become_null(self):
        df = pd.DataFrame({"a": [1.0, float("nan")], "b": [pd.Timestamp("2026-01-01"), pd.NaT]})
        rows = to_records(df)
        self.assertIsNone(rows[1][0])
        self.assertIsNone(rows[1][1])


class RetryTests(unittest.TestCase):
    def setUp(self):
        self._wait = db.RETRY_WAIT_SECONDS
        db.RETRY_WAIT_SECONDS = 0

    def tearDown(self):
        db.RETRY_WAIT_SECONDS = self._wait

    def test_transient_error_is_retried_then_succeeds(self):
        calls = []

        def flaky(attempt=1):
            calls.append(attempt)
            if attempt < 2:
                raise OperationalError("select 1", {}, Exception("server closed the connection unexpectedly"))
            return "ok"

        self.assertEqual(db.with_retry(flaky)(), "ok")
        self.assertEqual(calls, [1, 2])

    def test_wrong_password_is_not_retried(self):
        calls = []

        def bad_password(attempt=1):
            calls.append(attempt)
            raise OperationalError("connect", {}, Exception("password authentication failed for user x"))

        with self.assertRaises(OperationalError):
            db.with_retry(bad_password)()
        self.assertEqual(calls, [1])


if __name__ == "__main__":
    unittest.main()
