from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    if len(sys.argv) < 3:
        print("Usage: python scripts/release_checksums.py OUTPUT.json FILE [FILE ...]")
        return 2
    output = Path(sys.argv[1])
    files = [Path(item) for item in sys.argv[2:]]
    missing = [str(path) for path in files if not path.is_file()]
    if missing:
        raise SystemExit("Missing release files: " + ", ".join(missing))
    payload = {
        "schema_version": "1.0",
        "artifacts": [
            {
                "name": path.name,
                "size_bytes": path.stat().st_size,
                "sha256": sha256(path),
            }
            for path in files
        ],
    }
    output.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
