"""Regression tests for strict OpenPNM paper-workflow snapshots."""

from __future__ import annotations

import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from snapshot_codec import (
    NONFINITE_FLOAT_KEY,
    POSITIVE_INFINITY,
    read_snapshot,
    write_snapshot,
)


SNAPSHOTS = ("expected.json", "fresh-output.json", "trace-output.json")


def reject_nonstandard_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON numeric constant: {value}")


def load_strict_json(path: Path):
    def reject_duplicate_keys(pairs):
        parsed = {}
        for key, value in pairs:
            if key in parsed:
                raise ValueError(f"duplicate object key: {key}")
            parsed[key] = value
        return parsed

    return json.loads(
        path.read_text(encoding="utf-8"),
        parse_constant=reject_nonstandard_constant,
        object_pairs_hook=reject_duplicate_keys,
    )


def snapshot_validator() -> Draft202012Validator:
    schema = load_strict_json(HERE / "snapshot-schema.json")
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


class SnapshotCodecTests(unittest.TestCase):
    def test_every_collection_json_file_is_strict_and_has_unique_keys(self):
        collection_root = HERE.parents[2]
        for path in sorted(collection_root.rglob("*.json")):
            with self.subTest(snapshot=path.relative_to(collection_root)):
                load_strict_json(path)

    def test_committed_snapshots_are_strict_json_and_restore_positive_infinity(self):
        for name in SNAPSHOTS:
            path = HERE / name
            with self.subTest(snapshot=name):
                raw = load_strict_json(path)
                self.assertEqual(raw["candidate"], {"imports": 0, "calls": 0})
                tagged = raw["fuel_cell_drainage_and_invasion"]["drainage_pc_pa"]
                self.assertEqual(tagged["max"], {NONFINITE_FLOAT_KEY: POSITIVE_INFINITY})
                self.assertEqual(tagged["mean"], {NONFINITE_FLOAT_KEY: POSITIVE_INFINITY})
                restored = read_snapshot(path)["fuel_cell_drainage_and_invasion"]["drainage_pc_pa"]
                self.assertTrue(math.isinf(restored["max"]) and restored["max"] > 0)
                self.assertTrue(math.isinf(restored["mean"]) and restored["mean"] > 0)

    def test_committed_snapshots_validate_against_shipped_schema(self):
        validator = snapshot_validator()
        for name in SNAPSHOTS:
            with self.subTest(snapshot=name):
                validator.validate(load_strict_json(HERE / name))

    def test_writer_uses_the_tag_and_never_a_finite_sentinel(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "snapshot.json"
            write_snapshot(path, {"value": math.inf})
            raw = json.loads(path.read_text(encoding="utf-8"), parse_constant=reject_nonstandard_constant)
            self.assertEqual(raw, {"value": {NONFINITE_FLOAT_KEY: POSITIVE_INFINITY}})
            restored = read_snapshot(path)
            self.assertTrue(math.isinf(restored["value"]) and restored["value"] > 0)

    def test_reader_rejects_bare_nonstandard_constants(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "invalid.json"
            path.write_text('{"value": Infinity}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "non-standard JSON numeric constant"):
                read_snapshot(path)

    def test_reader_rejects_duplicate_ordinary_keys(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "invalid.json"
            path.write_text('{"value": 1, "value": 2}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate object key: value"):
                read_snapshot(path)

    def test_reader_rejects_duplicate_tagged_keys(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "invalid.json"
            path.write_text(
                '{"value": {"$openpnm_nonfinite_float": "positive-infinity", '
                '"$openpnm_nonfinite_float": "positive-infinity"}}\n',
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                ValueError, r"duplicate object key: \$openpnm_nonfinite_float"
            ):
                read_snapshot(path)

    def test_codec_reader_and_repository_schema_are_separate_contracts(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "codec-only.json"
            path.write_text('{"value": 1}\n', encoding="utf-8")
            self.assertEqual(read_snapshot(path), {"value": 1})
            with self.assertRaises(ValidationError):
                snapshot_validator().validate(load_strict_json(path))

    def test_writer_rejects_nan_and_negative_infinity(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "invalid.json"
            with self.assertRaises(ValueError):
                write_snapshot(path, {"value": math.nan})
            with self.assertRaises(ValueError):
                write_snapshot(path, {"value": -math.inf})


if __name__ == "__main__":
    unittest.main()
