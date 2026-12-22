"""File-backed repository with strict schema validation and mtime-based reload."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from django.conf import settings

HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")

_ALLOWED_META_KEYS = {
    "sourceUrl",
    "verifiedFrom",
    "lastVerified",
    "contentPolicy",
    "pendingVerification",
}
_ALLOWED_FAMILY_KEYS = {
    "id",
    "name",
    "shortName",
    "letter",
    "color",
    "darkColor",
    "intro",
    "offerings",
}
_ALLOWED_OFFERING_KEYS = {"id", "name", "description", "orbit"}
_ALLOWED_ORBIT_KEYS = {"group", "color", "status", "description"}


class DatasetValidationError(ValueError):
    """Raised when lab360_data.json violates the expected schema."""


def _require_non_empty_str(obj: dict[str, Any], key: str, ctx: str) -> str:
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise DatasetValidationError(f"{ctx}.{key} must be a non-empty string.")
    return value


def _check_optional_hex(obj: dict[str, Any], key: str, ctx: str) -> None:
    if key not in obj or obj[key] is None:
        return
    value = obj[key]
    if not isinstance(value, str) or not HEX_COLOR_RE.match(value):
        raise DatasetValidationError(f"{ctx}.{key} has invalid hex color: {value!r}")


def _check_no_extra_keys(obj: dict[str, Any], allowed: set[str], ctx: str) -> None:
    extras = set(obj.keys()) - allowed
    if extras:
        raise DatasetValidationError(f"{ctx} has unexpected keys: {sorted(extras)}")


def validate_dataset(raw: Any) -> dict[str, Any]:
    """Validate structure, unique IDs, required fields, and color values."""
    if not isinstance(raw, dict):
        raise DatasetValidationError("Dataset root must be a JSON object.")
    _check_no_extra_keys(raw, {"meta", "families"}, "root")

    meta = raw.get("meta")
    if not isinstance(meta, dict):
        raise DatasetValidationError("meta must be an object.")
    _check_no_extra_keys(meta, _ALLOWED_META_KEYS, "meta")
    for field in ("sourceUrl", "verifiedFrom", "lastVerified", "contentPolicy"):
        _require_non_empty_str(meta, field, "meta")
    pending = meta.get("pendingVerification", [])
    if not isinstance(pending, list) or not all(isinstance(x, str) for x in pending):
        raise DatasetValidationError("meta.pendingVerification must be a list of strings.")

    families = raw.get("families")
    if not isinstance(families, list):
        raise DatasetValidationError("families must be a list.")

    family_ids: set[str] = set()
    offering_ids: set[str] = set()

    for f_idx, family in enumerate(families):
        f_ctx = f"families[{f_idx}]"
        if not isinstance(family, dict):
            raise DatasetValidationError(f"{f_ctx} must be an object.")
        _check_no_extra_keys(family, _ALLOWED_FAMILY_KEYS, f_ctx)

        family_id = _require_non_empty_str(family, "id", f_ctx)
        if family_id in family_ids:
            raise DatasetValidationError(f"Duplicate family id: {family_id!r}")
        family_ids.add(family_id)

        _require_non_empty_str(family, "name", f_ctx)
        _require_non_empty_str(family, "shortName", f_ctx)
        letter = _require_non_empty_str(family, "letter", f_ctx)
        if len(letter) > 2:
            raise DatasetValidationError(f"{f_ctx}.letter must be 1-2 characters.")
        _require_non_empty_str(family, "intro", f_ctx)
        _check_optional_hex(family, "color", f_ctx)
        _check_optional_hex(family, "darkColor", f_ctx)

        offerings = family.get("offerings", [])
        if not isinstance(offerings, list):
            raise DatasetValidationError(f"{f_ctx}.offerings must be a list.")

        for o_idx, offering in enumerate(offerings):
            o_ctx = f"{f_ctx}.offerings[{o_idx}]"
            if not isinstance(offering, dict):
                raise DatasetValidationError(f"{o_ctx} must be an object.")
            _check_no_extra_keys(offering, _ALLOWED_OFFERING_KEYS, o_ctx)

            offering_id = _require_non_empty_str(offering, "id", o_ctx)
            if offering_id in offering_ids:
                raise DatasetValidationError(f"Duplicate offering id: {offering_id!r}")
            offering_ids.add(offering_id)

            _require_non_empty_str(offering, "name", o_ctx)
            if "description" in offering and offering["description"] is not None:
                if not isinstance(offering["description"], str):
                    raise DatasetValidationError(f"{o_ctx}.description must be a string.")

            orbit = offering.get("orbit")
            if orbit is not None:
                orb_ctx = f"{o_ctx}.orbit"
                if not isinstance(orbit, dict):
                    raise DatasetValidationError(f"{orb_ctx} must be an object.")
                _check_no_extra_keys(orbit, _ALLOWED_ORBIT_KEYS, orb_ctx)
                _require_non_empty_str(orbit, "group", orb_ctx)
                _check_optional_hex(orbit, "color", orb_ctx)
                for opt_key in ("status", "description"):
                    if opt_key in orbit and orbit[opt_key] is not None:
                        if not isinstance(orbit[opt_key], str):
                            raise DatasetValidationError(f"{orb_ctx}.{opt_key} must be a string.")

    return raw


def _omit_none(data: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in data.items() if v is not None}


class Lab360Repository:
    """Loads validated Lab360 data from a single JSON source with mtime caching."""

    def __init__(self, data_file: Path | None = None) -> None:
        self._data_file = data_file
        self._cached_mtime_ns: int | None = None
        self._dataset: dict[str, Any] | None = None

    @property
    def data_file(self) -> Path:
        return (
            self._data_file
            if self._data_file is not None
            else Path(settings.LAB360_DATA_FILE)
        )

    def load_dataset(self) -> dict[str, Any]:
        path = self.data_file
        if not path.is_file():
            raise FileNotFoundError(f"Lab360 data file not found: {path}")

        mtime_ns = path.stat().st_mtime_ns
        if self._dataset is not None and self._cached_mtime_ns == mtime_ns:
            return self._dataset

        raw = json.loads(path.read_text(encoding="utf-8"))
        validated = validate_dataset(raw)
        self._dataset = validated
        self._cached_mtime_ns = mtime_ns
        return validated

    def get_meta(self) -> dict[str, Any]:
        return dict(self.load_dataset()["meta"])

    def list_families(self) -> list[dict[str, Any]]:
        dataset = self.load_dataset()
        result: list[dict[str, Any]] = []
        for family in dataset["families"]:
            offerings = [
                _omit_none(
                    {
                        "id": offering["id"],
                        "name": offering["name"],
                        "description": offering.get("description"),
                    }
                )
                for offering in family.get("offerings", [])
            ]
            result.append(
                _omit_none(
                    {
                        "id": family["id"],
                        "name": family["name"],
                        "shortName": family["shortName"],
                        "letter": family["letter"],
                        "color": family.get("color"),
                        "darkColor": family.get("darkColor"),
                        "intro": family["intro"],
                        "offerings": offerings,
                    }
                )
            )
        return result

    def get_family(self, family_id: str) -> dict[str, Any] | None:
        for family in self.list_families():
            if family["id"] == family_id:
                return family
        return None

    def list_products(self, group: str | None = None) -> list[dict[str, Any]]:
        dataset = self.load_dataset()
        group_filter = group.strip().lower() if group else None
        products: list[dict[str, Any]] = []

        for family in dataset["families"]:
            for offering in family.get("offerings", []):
                orbit = offering.get("orbit")
                if not orbit:
                    continue
                if group_filter and orbit["group"].lower() != group_filter:
                    continue
                products.append(
                    _omit_none(
                        {
                            "id": offering["id"],
                            "name": offering["name"],
                            "group": orbit["group"],
                            "status": orbit.get("status"),
                            "color": orbit.get("color"),
                            "description": orbit.get("description") or offering.get("description"),
                        }
                    )
                )

        return products

    def get_product(self, product_id: str) -> dict[str, Any] | None:
        for product in self.list_products():
            if product["id"] == product_id:
                return product
        return None


repository = Lab360Repository()
