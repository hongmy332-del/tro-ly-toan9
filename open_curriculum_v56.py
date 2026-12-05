"""Open curriculum knowledge retrieval – V5.6 pilot, Chapter V.

Retrieves teacher-curated concept cards from a versioned JSON file, not
solutions or a fixed exercise bank. Does not crawl the Internet, change the
SGK scope, or certify a learner's proof. New cards require teacher review.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from circle_curriculum import LESSONS, normalize

_DATA = Path(__file__).with_name("chapter_v_knowledge_v56.json")
_STOP = frozenset(
    "cho tinh tim hay la mot hai ba cua voi va trong tren ngoai "
    "duoc co can nhu the nao tai tu em diem duong tron cm ban "
    "nhieu lon nho ra cac vao de cau hoi biet".split()
)


@lru_cache(maxsize=1)
def load_knowledge() -> tuple[dict, ...]:
    """Only local teacher-reviewed-in-repo cards; never user text as content."""
    payload = json.loads(_DATA.read_text(encoding="utf-8"))
    if payload.get("schema") != "open_chapter_v_knowledge_v56_v1":
        raise ValueError("Unknown knowledge schema")
    cards = payload.get("items")
    if not isinstance(cards, list):
        raise ValueError("Invalid knowledge file")
    ids = set()
    safe = []
    for card in cards:
        if not isinstance(card, dict):
            raise ValueError("Invalid knowledge item")
        cid = card.get("id")
        lid = card.get("lesson")
        if not isinstance(cid, str) or cid in ids or lid not in LESSONS:
            raise ValueError("Invalid or duplicated knowledge ID/lesson")
        if card.get("review_state") != "in_repo_teacher_content":
            raise ValueError("Knowledge card has not been approved for pilot")
        if not all(isinstance(card.get(k), str) and card[k].strip() for k in
                   ("title", "content", "check_question")):
            raise ValueError("Knowledge card is incomplete")
        terms = card.get("keywords")
        if not isinstance(terms, list) or not terms or not all(
            isinstance(t, str) and t.strip() for t in terms
        ):
            raise ValueError("Knowledge keywords are invalid")
        if card.get("answer") is not None or card.get("solution") is not None:
            raise ValueError("Student knowledge card cannot contain full solution")
        # Every concept must have an auditable textbook location and a
        # transparent distinction between SGK-stated facts and pedagogy.
        audit = card.get("audit")
        if not isinstance(audit, dict) or audit.get("sample_check") != "cross_checked_to_2023_sample":
            raise ValueError("Knowledge card missing SGK sample audit")
        if audit.get("print_2026_verification") != "not_independently_verified":
            raise ValueError("Unexpected 2026 edition verification assertion")
        if not (isinstance(audit.get("sample_pages"), list)
                and len(audit["sample_pages"]) == 2
                and all(isinstance(page, int) and 83 <= page <= 107
                        for page in audit["sample_pages"])):
            raise ValueError("Missing/invalid SGK sample pages")
        ids.add(cid)
        safe.append(card)
    return tuple(safe)


def _tokens(text: str) -> set[str]:
    return {t for t in normalize(text).split() if len(t) >= 2 and t not in _STOP}


def _score(problem: str, card: dict) -> int:
    """Conservative lexical signal, *not* an assertion of topic certainty."""
    p = normalize(problem)
    p_padded = f" {p} "
    score = 0
    for keyword in card["keywords"]:
        term = normalize(keyword)
        if term and f" {term} " in p_padded:
            score += 8 if len(term.split()) >= 2 else 5
    title = normalize(card["title"])
    if title and f" {title} " in p_padded:
        score += 7
    score += min(3, len(_tokens(problem) & _tokens(card["title"])))
    return score


def retrieve_open_knowledge(problem: str, lesson_id: str | None,
                            limit: int = 3) -> list[dict]:
    """Retrieve concept cards for an arbitrary learner problem.

    Empty result means uncertain lexical matching; it does not mean the
    question is mathematically unsolvable or lies outside Chapter V.
    """
    if lesson_id not in LESSONS or not normalize(problem):
        return []
    if not isinstance(limit, int) or limit < 1:
        return []
    scored = [
        (score, card) for card in load_knowledge()
        if card["lesson"] == lesson_id
        for score in [_score(problem, card)] if score >= 5
    ]
    scored.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
    return [
        {"id": c["id"], "lesson": c["lesson"],
         "type": c["title"], "knowledge": c["content"],
         "check_question": c["check_question"],
         "source_type": c["source"]["type"],
         "sgk_sample_pages": c["audit"]["sample_pages"],
         "sgk_statement_class": c["audit"]["statement_class"],
         "sgk_sample_checked": True,
         "sgk_2026_print_checked": False,
         "relevance": "keyword_match_unverified"}
        for _, c in scored[:min(limit, 4)]
    ]
