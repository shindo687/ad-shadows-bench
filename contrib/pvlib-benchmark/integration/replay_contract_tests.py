#!/usr/bin/env python3
"""Focused public tests for the strict replay serialization contract."""

from __future__ import annotations

import math
from pathlib import Path
import tempfile
import unittest

from replay_support import compare_reviewed_json, dumps_strict, load_json_strict


class StrictJsonTests(unittest.TestCase):
    def load_text(self, value: str):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "value.json"
            path.write_text(value)
            return load_json_strict(path)

    def test_duplicate_key_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            self.load_text('{"x": 1, "x": 2}')

    def test_nonfinite_tokens_and_overflow_are_rejected(self):
        for value in ('{"x": NaN}', '{"x": Infinity}', '{"x": 1e400}'):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "non-finite"):
                self.load_text(value)

    def test_dump_rejects_nonfinite(self):
        with self.assertRaises(ValueError):
            dumps_strict({"x": math.nan})


class ReviewedComparisonTests(unittest.TestCase):
    def test_two_ulp_budget_is_inclusive(self):
        expected = {"case": {"value": 1.0, "count": 2, "label": "fixed"}}
        one = math.nextafter(1.0, math.inf)
        two = math.nextafter(one, math.inf)
        compare_reviewed_json(
            {"case": {"value": two, "count": 2, "label": "fixed"}},
            expected,
            {("case", "value"): 2},
        )

    def test_third_ulp_and_unreviewed_float_are_rejected(self):
        one = math.nextafter(1.0, math.inf)
        two = math.nextafter(one, math.inf)
        three = math.nextafter(two, math.inf)
        with self.assertRaisesRegex(AssertionError, "3 ULP"):
            compare_reviewed_json({"value": three}, {"value": 1.0}, {("value",): 2})
        with self.assertRaisesRegex(AssertionError, "unreviewed float"):
            compare_reviewed_json({"value": 1.0}, {"value": 1.0}, {})

    def test_integer_and_string_fields_are_exact(self):
        with self.assertRaisesRegex(AssertionError, "exact JSON value differs"):
            compare_reviewed_json({"count": 3}, {"count": 2}, {})
        with self.assertRaisesRegex(AssertionError, "exact JSON value differs"):
            compare_reviewed_json({"label": "other"}, {"label": "fixed"}, {})


if __name__ == "__main__":
    unittest.main()
