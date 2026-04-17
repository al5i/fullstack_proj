import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import app


def main() -> None:
    schema = app.openapi()
    target = ROOT.parent / "openapi.yaml"
    target.write_text(yaml.safe_dump(schema, sort_keys=False, allow_unicode=True), encoding="utf-8")


if __name__ == "__main__":
    main()
