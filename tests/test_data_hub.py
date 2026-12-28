import importlib.util
import json
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "validate_data_hub",
    ROOT / "scripts" / "validate_data_hub.py",
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class DataHubValidationTests(unittest.TestCase):
    def setUp(self):
        self.manifest = MODULE.read_json(MODULE.HUB / "manifest.json")
        self.html = (ROOT / "index.html").read_text(encoding="utf-8")

    def test_published_data_hub_is_valid(self):
        datasets, records, partitions = MODULE.validate()
        self.assertEqual(datasets, 9)
        self.assertEqual(records, 3)
        self.assertEqual(partitions, 2)

    def test_product_version_is_independent_of_schema_version(self):
        self.manifest["productVersion"] = "0.0.0"
        with self.assertRaisesRegex(ValueError, "productVersion"):
            MODULE.validate_release(self.manifest, self.html)

    def test_stale_catalog_metadata_is_rejected(self):
        jgp = self.manifest["datasets"]["jgp"]
        for field in ("recordCount", "orderNumber", "updatedAt", "effectiveFrom"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                MODULE.validate_jgp({**jgp, field: None}, self.html)

    def test_script_list_must_match_public_page(self):
        jgp = self.manifest["datasets"]["jgp"]
        with self.assertRaisesRegex(ValueError, "lista skryptów"):
            MODULE.validate_jgp({**jgp, "paths": jgp["paths"][:-1]}, self.html)

    def test_missing_groups_are_detected_even_when_metadata_matches(self):
        original = MODULE.read_jgp_payload

        def partial(name, prefix, suffix):
            if name.endswith("jgp-data-01.js"):
                return []
            return original(name, prefix, suffix)

        with mock.patch.object(MODULE, "read_jgp_payload", side_effect=partial):
            with self.assertRaisesRegex(ValueError, "liczba grup"):
                MODULE.validate_jgp(self.manifest["datasets"]["jgp"], self.html)

    def test_old_legislation_is_valid_but_static_date_and_broken_counts_are_not(self):
        descriptor = self.manifest["datasets"]["legislation"]
        payload = {"meta": {"checkedAt": "2020-01-01T10:00:00+00:00", "projectCount": 1},
                   "items": [{"id": "test"}]}
        MODULE.validate_legislation(descriptor, payload)
        with self.assertRaisesRegex(ValueError, "meta.checkedAt"):
            MODULE.validate_legislation({**descriptor, "updatedAt": "2020-01-01"}, payload)
        payload["meta"]["projectCount"] = 2
        with self.assertRaisesRegex(ValueError, "projectCount"):
            MODULE.validate_legislation(descriptor, payload)
        payload["items"].append({"id": "test"})
        with self.assertRaisesRegex(ValueError, "identyfikator"):
            MODULE.validate_legislation(descriptor, payload)

    def test_raw_document_fields_are_forbidden(self):
        keys = set(
            MODULE.walk_keys(
                {
                    "source": {"url": "https://example.test"},
                    "rawDocument": "nie powinno trafić do repozytorium",
                }
            )
        )
        self.assertTrue(keys.intersection(MODULE.FORBIDDEN_CONTENT_KEYS))

    def test_non_clinical_procurement_is_rejected(self):
        shard = json.loads(
            (ROOT / "data-hub/datasets/procurements/shards/2022.json").read_text(
                encoding="utf-8"
            )
        )
        record = shard["records"][0]
        record["hospital"]["kind"] = "general"
        with self.assertRaisesRegex(ValueError, "wyłącznie szpitale kliniczne"):
            MODULE.validate_procurement(record, set(), "testowy rekord")


if __name__ == "__main__":
    unittest.main()
