"""Automated API and data-integrity tests for the Lab360 Django API."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile

from django.test import SimpleTestCase
from rest_framework.test import APIClient

from .repository import DatasetValidationError, Lab360Repository


class Lab360DjangoApiTests(SimpleTestCase):
    def setUp(self) -> None:
        self.client = APIClient()

    def test_health_endpoint(self) -> None:
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["service"], "lab360-api-django")
        self.assertEqual(body["familiesCount"], 4)
        self.assertEqual(body["offeringsCount"], 15)
        self.assertEqual(body["productsCount"], 8)

    def test_families_matches_verified_live_content_and_contract(self) -> None:
        res = self.client.get("/api/lab360/families")
        self.assertEqual(res.status_code, 200)
        payload = res.json()
        self.assertTrue(payload["success"])
        families = payload["data"]
        self.assertEqual(len(families), 4)

        by_id = {family["id"]: family for family in families}
        self.assertEqual(
            set(by_id.keys()),
            {"deepschool", "deeplabs-presents", "fuelling-deeplabs", "building-deeplabs"},
        )

        # Contract keys expected by frontend App.jsx and root README.md
        for family in families:
            self.assertIn("shortName", family)
            self.assertIn("darkColor", family)
            self.assertNotIn("short", family)
            self.assertNotIn("dark", family)
            for offering in family["offerings"]:
                self.assertNotIn("orbit", offering)
                self.assertNotIn("description", offering)

        self.assertEqual(
            by_id["deepschool"]["intro"],
            "Grows people and founders with purpose, through learning paths, public sessions and university partnerships.",
        )
        deepschool_ids = [item["id"] for item in by_id["deepschool"]["offerings"]]
        self.assertEqual(
            deepschool_ids,
            ["learning-paths", "public-sessions", "university-partnerships"],
        )
        self.assertNotIn("founder-development", deepschool_ids)

        self.assertEqual(
            by_id["deeplabs-presents"]["intro"],
            "Builds products that create or replace a space: DeepScrum, DeepCloud, DeepWiki, DeepHealth and Physical AI.",
        )
        self.assertEqual(
            by_id["fuelling-deeplabs"]["intro"],
            "Earns the revenue that keeps the mission independent: Trillium, Service 360, Integration Technology & Exchange.",
        )
        self.assertEqual(
            by_id["building-deeplabs"]["intro"],
            "Builds the capability to endure: the Lab Model, SOPs and SOWs, and GCC-level readiness.",
        )
        self.assertEqual(
            [item["name"] for item in by_id["building-deeplabs"]["offerings"]],
            ["the Lab Model", "SOPs", "SOWs", "GCC-level readiness"],
        )

    def test_optional_trailing_slash_works_without_redirect(self) -> None:
        res_no_slash = self.client.get("/api/lab360/families")
        res_with_slash = self.client.get("/api/lab360/families/")
        self.assertEqual(res_no_slash.status_code, 200)
        self.assertEqual(res_with_slash.status_code, 200)
        self.assertEqual(res_no_slash.json(), res_with_slash.json())

    def test_single_family_and_404_envelope(self) -> None:
        ok = self.client.get("/api/lab360/families/deepschool")
        self.assertEqual(ok.status_code, 200)
        self.assertTrue(ok.json()["success"])
        self.assertEqual(ok.json()["data"]["name"], "DeepSchool")

        missing = self.client.get("/api/lab360/families/does-not-exist")
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(
            missing.json(),
            {"success": False, "message": "Family 'does-not-exist' not found."},
        )

    def test_products_derived_from_single_source_of_truth(self) -> None:
        fam_res = self.client.get("/api/lab360/families")
        all_offering_ids = {
            offering["id"]
            for family in fam_res.json()["data"]
            for offering in family["offerings"]
        }

        res = self.client.get("/api/lab360/products")
        self.assertEqual(res.status_code, 200)
        payload = res.json()
        self.assertTrue(payload["success"])
        products = payload["data"]
        self.assertEqual(len(products), 8)

        for product in products:
            self.assertIn(product["id"], all_offering_ids)
            self.assertNotIn("status", product)
            self.assertNotIn("description", product)

        presents = self.client.get("/api/lab360/products?group=deeplabs%20presents")
        self.assertEqual(presents.status_code, 200)
        self.assertEqual(len(presents.json()["data"]), 5)

        fuelling = self.client.get("/api/lab360/products?group=Fuelling%20Deeplabs")
        self.assertEqual(fuelling.status_code, 200)
        self.assertEqual(len(fuelling.json()["data"]), 3)

    def test_single_product_and_404_envelope(self) -> None:
        ok = self.client.get("/api/lab360/products/physical-ai")
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()["data"]["group"], "Deeplabs Presents")

        missing = self.client.get("/api/lab360/products/nope")
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(
            missing.json(),
            {"success": False, "message": "Product 'nope' not found."},
        )

    def test_meta_endpoint(self) -> None:
        res = self.client.get("/api/lab360/meta")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["data"]["sourceUrl"], "https://www.deeplabs-pi.com/#labs-360")
        self.assertTrue(len(body["data"]["pendingVerification"]) > 0)

    def test_cors_allows_vite_origin(self) -> None:
        res = self.client.get(
            "/api/lab360/families",
            HTTP_ORIGIN="http://localhost:5173",
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(
            res.headers.get("Access-Control-Allow-Origin"),
            "http://localhost:5173",
        )

    def test_repository_rejects_duplicate_offering_ids(self) -> None:
        invalid_payload = {
            "meta": {
                "sourceUrl": "https://example.com",
                "verifiedFrom": "test",
                "lastVerified": "2026-12-22",
                "contentPolicy": "test",
                "pendingVerification": [],
            },
            "families": [
                {
                    "id": "fam-1",
                    "name": "Fam 1",
                    "shortName": "F1",
                    "letter": "F",
                    "intro": "Intro 1",
                    "offerings": [{"id": "dup", "name": "One"}],
                },
                {
                    "id": "fam-2",
                    "name": "Fam 2",
                    "shortName": "F2",
                    "letter": "G",
                    "intro": "Intro 2",
                    "offerings": [{"id": "dup", "name": "Two"}],
                },
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            bad_file = Path(tmp) / "bad.json"
            bad_file.write_text(json.dumps(invalid_payload), encoding="utf-8")
            repo = Lab360Repository(data_file=bad_file)
            with self.assertRaises(DatasetValidationError):
                repo.load_dataset()

    def test_repository_rejects_invalid_hex_color(self) -> None:
        invalid_payload = {
            "meta": {
                "sourceUrl": "https://example.com",
                "verifiedFrom": "test",
                "lastVerified": "2026-12-22",
                "contentPolicy": "test",
                "pendingVerification": [],
            },
            "families": [
                {
                    "id": "fam-1",
                    "name": "Fam 1",
                    "shortName": "F1",
                    "letter": "F",
                    "color": "not-a-color",
                    "intro": "Intro 1",
                    "offerings": [],
                }
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            bad_file = Path(tmp) / "bad_color.json"
            bad_file.write_text(json.dumps(invalid_payload), encoding="utf-8")
            repo = Lab360Repository(data_file=bad_file)
            with self.assertRaises(DatasetValidationError):
                repo.load_dataset()
