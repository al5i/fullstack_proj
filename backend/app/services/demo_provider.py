from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class DemoDataProvider:
    def __init__(self) -> None:
        fixture_path = Path(__file__).resolve().parents[1] / "data" / "demo_fixture.json"
        self._payload = json.loads(fixture_path.read_text(encoding="utf-8"))

    def get_group(self) -> dict[str, Any]:
        return dict(self._payload["group"])

    def get_posts(self) -> list[dict[str, Any]]:
        return [dict(post) for post in self._payload["posts"]]
