import json
from pathlib import Path

from django.conf import settings


def _clean(data: dict) -> dict:
    return {k: v for k, v in data.items() if v is not None}


class Lab360Repository:
    def __init__(self) -> None:
        self._mtime: int | None = None
        self._families: list[dict] = []

    def _load(self) -> list[dict]:
        path = Path(settings.LAB360_DATA_FILE)
        mtime = path.stat().st_mtime_ns
        if self._mtime == mtime:
            return self._families

        raw = json.loads(path.read_text(encoding="utf-8"))
        families = raw["families"]

        seen_ids: set[str] = set()
        for family in families:
            for item in [family, *family.get("offerings", [])]:
                if item["id"] in seen_ids:
                    raise ValueError(f"Duplicate id: {item['id']}")
                seen_ids.add(item["id"])

        self._families = families
        self._mtime = mtime
        return families

    def list_families(self) -> list[dict]:
        return [
            _clean(
                {
                    "id": f["id"],
                    "name": f["name"],
                    "shortName": f["shortName"],
                    "letter": f["letter"],
                    "color": f.get("color"),
                    "darkColor": f.get("darkColor"),
                    "intro": f["intro"],
                    "offerings": [
                        _clean(
                            {
                                "id": o["id"],
                                "name": o["name"],
                                "description": o.get("description"),
                            }
                        )
                        for o in f.get("offerings", [])
                    ],
                }
            )
            for f in self._load()
        ]

    def list_products(self) -> list[dict]:
        products = []
        for f in self._load():
            for o in f.get("offerings", []):
                orbit = o.get("orbit")
                if orbit:
                    products.append(
                        _clean(
                            {
                                "id": o["id"],
                                "name": o["name"],
                                "group": orbit["group"],
                                "status": orbit.get("status"),
                                "color": orbit.get("color"),
                                "description": orbit.get("description") or o.get("description"),
                            }
                        )
                    )
        return products


repository = Lab360Repository()
