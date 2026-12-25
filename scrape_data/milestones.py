"""Extract review-only organizer milestone candidates from CAMPFIRE HTML."""

import re

from bs4 import BeautifulSoup


HEADING = re.compile(r"(?:達成金額|表示金額).{0,15}(?:達成ゴール|達成報酬)")
ENTRY = re.compile(r"^[¥￥]\s*(\d[\d,，]*)\s*(?:[〜～~]\s*)?(.*)$")
CLOSING = re.compile(r"^(?:以上|以降)")
SECTION = re.compile(r"実施スケジュール|プロジェクト実施タレント|最後に|お問い合わせ")


def parse_candidates(html: str, project_id: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    roots = soup.select("div.fr-view")
    result = {
        "projectId": project_id,
        "status": "review_required",
        "finalGoalThousandYen": None,
        "milestones": [],
        "warnings": [],
    }
    if len(roots) != 1:
        result["warnings"].append(f"Expected one project description; found {len(roots)}.")
        return result

    blocks = roots[0].find_all(["p", "h2", "h3", "h4", "li", "tr"], recursive=False)
    # Preserve the source wording and spacing inside each milestone description.
    lines = [block.get_text().strip() for block in blocks]
    matches = [i for i, line in enumerate(lines) if HEADING.search(line)]
    if len(matches) != 1:
        result["warnings"].append(f"Expected one milestone list heading; found {len(matches)}.")
        return result

    closing = None
    started = False
    for line in lines[matches[0] + 1:]:
        if not line:
            continue
        if SECTION.search(line):
            break
        match = ENTRY.match(line)
        if not match:
            if started:
                result["warnings"].append("List ended at an unrecognized non-currency line; review completeness.")
                break
            continue
        started = True
        amount = int(re.sub(r"[,，]", "", match.group(1)))
        text = match.group(2).strip()
        if not amount or not text:
            result["warnings"].append("A milestone has a missing amount or description.")
            continue
        if CLOSING.match(text):
            if closing is not None:
                result["warnings"].append("Multiple closing thresholds require review.")
            closing = amount
            break
        amount_thousand_yen = amount // 1000 if amount % 1000 == 0 else amount / 1000
        result["milestones"].append({"amountThousandYen": amount_thousand_yen, "unlock": text})

    entries = result["milestones"]
    if not entries:
        result["warnings"].append("No milestone entries were found.")
        return result
    if any(item["amountThousandYen"] < prev["amountThousandYen"] for prev, item in zip(entries, entries[1:])):
        result["warnings"].append("Thresholds are not in ascending order.")
    if closing is None:
        result["warnings"].append("No recognized closing threshold; the last entry is a candidate only.")
        result["finalGoalThousandYen"] = entries[-1]["amountThousandYen"]
    elif closing / 1000 != entries[-1]["amountThousandYen"]:
        result["warnings"].append("Closing threshold differs from the last milestone; final goal is unresolved.")
    else:
        result["finalGoalThousandYen"] = closing // 1000 if closing % 1000 == 0 else closing / 1000
    result["warnings"].append("Review every amount and description against the project page before use.")
    return result


