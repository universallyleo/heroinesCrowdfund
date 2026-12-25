#!/usr/bin/env python3
"""Preview milestone candidates from one CAMPFIRE page without changing project data.

This is an independent, review-only experiment. It is not used by the scraper or
the GitHub Actions workflow. Results must be checked against the source page.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scraper import HttpFetcher, ScrapeError


from milestones import parse_candidates


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="CAMPFIRE project URL")
    args = parser.parse_args()
    url = urlsplit(args.url)
    match = re.fullmatch(r"/projects/(\d+)(?:/view)?/?", url.path)
    if url.scheme != "https" or url.netloc != "camp-fire.jp" or not match or url.query or url.fragment:
        parser.error("Use a public https://camp-fire.jp/projects/<id>/view URL.")
    project_id = match.group(1)
    try:
        html = HttpFetcher()(f"https://camp-fire.jp/projects/{project_id}/view")
    except ScrapeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(parse_candidates(html, project_id), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
