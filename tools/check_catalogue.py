"""Lists catalogue items whose picture no longer loads, so they can be removed or replaced.

    python tools/check_catalogue.py
"""

import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CATALOGUE = Path(__file__).resolve().parent.parent / "data" / "catalogue.json"


def problem_with(item):
    try:
        request = urllib.request.Request(item["image"], headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=15) as response:
            kind = response.headers.get_content_type()
        return None if kind.startswith("image/") else f"is {kind}, not a picture"
    except OSError as error:
        return str(error)


def main():
    items = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    with ThreadPoolExecutor(8) as pool:
        broken = [(item, problem) for item, problem in zip(items, pool.map(problem_with, items)) if problem]
    for item, problem in broken:
        print(f"{item['id']}: {problem}")
    print(f"{len(items) - len(broken)} of {len(items)} pictures load.")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
