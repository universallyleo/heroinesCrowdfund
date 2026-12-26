"""Extract review-only organizer milestone candidates from CAMPFIRE HTML."""

import re

from bs4 import BeautifulSoup


HEADING = re.compile(r"(?:達成金額|表示金額|総支援額|総支援金額).{0,100}(?:達成ゴール|達成報酬)")
FALLBACK_HEADING = re.compile(r"支援金の用途について.{0,80}達成金額に応じて")
ENTRY = re.compile(r"^[¥￥]\s*(\d[\d,，.]*)\s*(?:[〜～~]\s*)?(.*)$")
BARE_ENTRY = re.compile(r"^(\d[\d,，.]{3,})(?=\s|[〜～~]|$)\s*(?:[〜～~]\s*)?(.*)$")
AMOUNT_FORMAT = re.compile(r"(?:\d+|\d{1,3}(?:[,，]\d{3})+)$")
CLOSING = re.compile(r"^(?:以上|以降)")
USAGE_CLOSING = re.compile(
    r"(?:使用|充て|充当)(?:させていただ(?:き)?ます|いたします|します)"
    r"|^ご支援金額に応じて.+アップグレードさせていただきます[。！]?$"
)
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

    for br in roots[0].find_all("br"):
        br.replace_with("\n")
    blocks = roots[0].find_all(["p", "h2", "h3", "h4", "li", "tr"], recursive=False)
    # Preserve the source wording and spacing inside each milestone description.
    lines = [line.strip() for block in blocks for line in block.get_text().splitlines()]
    matches = [i for i, line in enumerate(lines) if HEADING.search(line)]
    if not matches:
        matches = [i for i, line in enumerate(lines) if FALLBACK_HEADING.search(line)]
        if not matches:
            matches = [i for i, line in enumerate(lines) if '達成金額に応じて' in line]
        if len(matches) == 1:
            result["warnings"].append("Milestone section inferred from its introductory text; review the source.")
    if len(matches) != 1:
        result["warnings"].append(f"Expected one milestone list heading; found {len(matches)}.")
        result["unclassifiedCurrencyLines"] = [line for line in lines if re.match(r"^[¥￥]", line)]
        return result

    result["sourceHeading"] = lines[matches[0]]
    result["sourceLines"] = []
    for line in lines[matches[0] + 1:]:
        if SECTION.search(line):
            break
        if ENTRY.match(line) or BARE_ENTRY.match(line):
            result["sourceLines"].append(line)

    closing = None
    started = False
    incomplete = False
    last_milestone_source = None
    section_lines = lines[matches[0] + 1:]
    consumed = set()
    for offset, line in enumerate(section_lines):
        if offset in consumed:
            continue
        if not line:
            continue
        if SECTION.search(line):
            break
        match = ENTRY.match(line) or BARE_ENTRY.match(line)
        if not match:
            if started:
                if line.startswith(('※', '注：', '注:')):
                    result.setdefault('annotations', []).append({
                        'afterMilestone': len(result['milestones']), 'text': line,
                    })
                    continue
                for following in section_lines[offset + 1:]:
                    if SECTION.search(following):
                        break
                    if ENTRY.match(following) or BARE_ENTRY.match(following):
                        incomplete = True
                        result["warnings"].append("List ended at an unrecognized non-currency line; review completeness.")
                        break
                break
            continue
        started = True
        if not AMOUNT_FORMAT.fullmatch(match.group(1)):
            result.setdefault("unparsedLines", []).append(line)
            result["warnings"].append("An amount has ambiguous formatting; review the source text.")
            continue
        amount = int(re.sub(r"[,，]", "", match.group(1)))
        text = match.group(2).strip()
        detached = False
        if not text:
            next_offset = offset + 1
            while next_offset < len(section_lines) and not section_lines[next_offset]:
                next_offset += 1
            if next_offset < len(section_lines):
                following = section_lines[next_offset]
                if not (ENTRY.match(following) or BARE_ENTRY.match(following) or SECTION.search(following)
                        or following.startswith(('※', '注：', '注:'))):
                    text = following
                    detached = True
                    consumed.add(next_offset)
                    result.setdefault('detachedDescriptions', []).append({'amountLine': line, 'text': text})
        if not amount or not text:
            result["warnings"].append("A milestone has a missing amount or description.")
            continue
        is_usage_closing = (not detached and line == result['sourceLines'][-1] and
                            re.search(r"[〜～~]", line) and USAGE_CLOSING.search(text))
        if CLOSING.match(text) or is_usage_closing:
            if closing is not None:
                result["warnings"].append("Multiple closing thresholds require review.")
            closing = amount
            result["finalGoalSourceText"] = line
            if is_usage_closing and not CLOSING.match(text):
                result["finalGoalReason"] = "closing_usage_statement"
            break
        amount_thousand_yen = amount // 1000 if amount % 1000 == 0 else amount / 1000
        result["milestones"].append({"amountThousandYen": amount_thousand_yen, "unlock": text})
        last_milestone_source = line

    entries = result["milestones"]
    if not entries:
        result["warnings"].append("No milestone entries were found.")
        return result
    if any(item["amountThousandYen"] < prev["amountThousandYen"] for prev, item in zip(entries, entries[1:])):
        result["warnings"].append("Thresholds are not in ascending order.")
    if closing is None:
        if incomplete:
            result["warnings"].append("No recognized closing threshold; the last entry is a candidate only.")
        else:
            result["finalGoalReason"] = "highest_listed_achievement"
            result["finalGoalSourceText"] = last_milestone_source
        result["finalGoalThousandYen"] = entries[-1]["amountThousandYen"]
    elif (closing / 1000 != entries[-1]["amountThousandYen"] and not
          (result.get('finalGoalReason') == 'closing_usage_statement' and
           closing / 1000 > entries[-1]["amountThousandYen"])):
        result["warnings"].append("Closing threshold differs from the last milestone; final goal is unresolved.")
    else:
        result["finalGoalThousandYen"] = closing // 1000 if closing % 1000 == 0 else closing / 1000
    result["warnings"].append("Review every amount and description against the project page before use.")
    return result


