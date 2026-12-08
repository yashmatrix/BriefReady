"""Merge LLM proposals into the rule-engine items.

Guarantees (from the Round 1 plan):
  * Gate 1: an AI item survives only if its quote is found in the request.
    Exact (whitespace-insensitive) match passes; a close match is snapped to the
    real text and flagged "fuzzy"; anything else is dropped.
  * Gate 2: the interpretation rules run on every proposal.
  * Confirmation rule: an AI proposal is never Confirmed. A rule item stays
    Confirmed only if the AI does not contradict its polarity or condition.
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Any

from .rules import _apply_interpretation_gates, _item, _make_question, _validate_quotes
from .schemas import EvidenceItem, Polarity, ReviewFlag, Status

FUZZY_THRESHOLD = 0.90
ALLOWED_KINDS = {"deliverable", "feature", "number", "decision", "constraint"}


def locate_quote(text: str, quote: str) -> tuple[int, int, bool] | None:
    """Return (start, end, is_fuzzy) in the ORIGINAL text, or None."""
    words = quote.split()
    if not words:
        return None

    # Exact, tolerant of differing whitespace/newlines between words.
    pattern = r"\s+".join(re.escape(w) for w in words)
    match = re.search(pattern, text)
    if match:
        return match.start(), match.end(), False

    # Fuzzy: slide a word window over the text (text is capped at 4000 chars).
    spans = [(m.start(), m.end(), m.group(0)) for m in re.finditer(r"\S+", text)]
    n = len(words)
    target = " ".join(words).casefold()
    best: tuple[float, int, int] | None = None
    for size in {max(1, n - 1), n, n + 1}:
        for i in range(0, len(spans) - size + 1):
            window = spans[i : i + size]
            candidate = " ".join(w[2] for w in window).casefold()
            ratio = SequenceMatcher(None, target, candidate).ratio()
            if ratio >= FUZZY_THRESHOLD and (best is None or ratio > best[0]):
                best = (ratio, window[0][0], window[-1][1])
    if best:
        return best[1], best[2], True
    return None


def _rule_polarity(item: EvidenceItem) -> Polarity:
    if any(f.type == "negation" for f in item.flags):
        return Polarity.excluded
    return item.polarity


def _overlaps(item: EvidenceItem, start: int, end: int) -> bool:
    if item.start is None or item.end is None:
        return False
    return item.start < end and start < item.end


def _flag(item: EvidenceItem, kind: str, message: str) -> None:
    item.flags.append(ReviewFlag(type=kind, message=message))  # type: ignore[arg-type]
    item.status = Status.unclear
    item.reason = "The quote exists, but its meaning is uncertain and needs a person to review it."


def merge_ai_proposals(text: str, items: list[EvidenceItem], proposals: list[dict[str, Any]]) -> tuple[list[EvidenceItem], dict[str, int]]:
    result = list(items)
    stats = {"proposed": len(proposals), "added": 0, "reconciled": 0, "fuzzy": 0, "rejected": 0, "duplicate": 0}
    ai_items: list[EvidenceItem] = []
    taken_spans: list[tuple[int, int]] = []
    next_index = len(result) + 1

    for proposal in proposals:
        quote = str(proposal.get("quote", "")).strip()
        label = str(proposal.get("label", "")).strip()
        if not quote or not label:
            stats["rejected"] += 1
            continue
        found = locate_quote(text, quote)
        if found is None:  # Gate 1: no verifiable evidence => not shown as a fact
            stats["rejected"] += 1
            continue
        start, end, fuzzy = found
        ai_polarity = str(proposal.get("polarity", "required")).lower()
        ai_condition = (proposal.get("condition") or "").strip() or None
        real_quote = text[start:end]

        overlapping = [i for i in result if i.kind not in {"missing"} and _overlaps(i, start, end)]
        rule_hits = [i for i in overlapping if i not in ai_items]

        if rule_hits:
            # The rules already found this span: compare instead of duplicating.
            stats["reconciled"] += 1
            for existing in rule_hits:
                if existing.kind == "vague":
                    continue
                rules_says = _rule_polarity(existing)
                if ai_polarity in {"required", "excluded"} and ai_polarity != rules_says.value:
                    existing.suggested_reading = Polarity(ai_polarity)
                    _flag(
                        existing,
                        "ai_review",
                        f"AI and rules disagree: the AI reads this as {ai_polarity}, the rules read it as {rules_says.value}. A person must decide.",
                    )
                    existing.questions.append(
                        _make_question(
                            f"ai-polarity-{existing.id}",
                            f"Is “{existing.label}” wanted or not wanted? Your request says “{real_quote}”.",
                            "Two independent readings of the same words disagree.",
                            "Client to decide",
                            3,
                        )
                    )
                elif ai_polarity == "undecided" and existing.status == Status.confirmed:
                    _flag(existing, "ai_review", "The AI found the client undecided about this item. A person must review it.")
                if ai_condition and not existing.condition:
                    existing.condition = ai_condition
                    _flag(existing, "condition", f"AI detected a condition the rules missed: “{ai_condition}”.")
                    existing.questions.append(
                        _make_question(
                            f"ai-condition-{existing.id}",
                            f"Is “{existing.label}” definitely in scope, or only “{ai_condition}”?",
                            "Hedged wording cannot be planned as a firm requirement.",
                            "Client to decide",
                            2,
                        )
                    )
            continue

        if any(s < end and start < e for s, e in taken_spans):
            stats["duplicate"] += 1
            continue
        taken_spans.append((start, end))

        kind = str(proposal.get("category", "decision")).lower()
        kind = kind if kind in ALLOWED_KINDS else "decision"
        key = proposal.get("key") or re.sub(r"[^a-z0-9]+", "_", label.casefold()).strip("_")
        polarity = {"excluded": Polarity.excluded, "undecided": Polarity.undecided}.get(ai_polarity, Polarity.required)

        item = _item(
            index=next_index,
            key=str(key),
            label=label,
            kind=kind,
            quote=real_quote,
            start=start,
            end=end,
            polarity=polarity,
            status=Status.unclear,
            reason="AI proposal; quote verified by Gate 1. A reviewer must confirm the interpretation.",
        )
        item.flags.append(
            ReviewFlag(type="ai_review", message="Proposed by the AI and not covered by a deterministic rule. Review its meaning before confirming it.")
        )
        if fuzzy:
            stats["fuzzy"] += 1
            item.flags.append(
                ReviewFlag(type="fuzzy", message=f"The AI's quote did not match exactly; matched to “{real_quote}” in the request. Check it.")
            )
        if polarity != Polarity.required:
            item.suggested_reading = polarity
        if ai_condition:
            item.condition = ai_condition
            item.flags.append(ReviewFlag(type="condition", message=f"AI detected a condition: “{ai_condition}”."))
        item.questions.append(
            _make_question(
                f"ai-{item.id}",
                f"Is “{label}” required, not wanted, or optional?",
                "This item came from an AI reading of the request and was not confirmed by a rule.",
                "Client to decide",
                2,
            )
        )
        result.append(item)
        ai_items.append(item)
        next_index += 1
        stats["added"] += 1

    _apply_interpretation_gates(text, result)

    # Rules negation vs AI "required" on AI-origin items (worked example 2 in the plan).
    for item in ai_items:
        if item.polarity == Polarity.required and any(f.type == "negation" for f in item.flags):
            _flag(item, "ai_review", "AI and rules disagree: the AI marked this required, but the request contains a negation cue. Suggested reading: excluded.")

    result, _, _ = _validate_quotes(text, result)

    for item in result:
        item.flags = list({(f.type, f.message): f for f in item.flags}.values())
        item.questions = list({q.key: q for q in item.questions}.values())

    result.sort(key=lambda i: (i.kind == "missing", i.start if i.start is not None else 10**9, i.id))
    for index, item in enumerate(result, start=1):
        previous_id = item.id
        item.id = f"item-{index:03d}"
        for q in item.questions:
            if q.key.endswith(previous_id) and q.key.startswith(("negation-", "condition-", "tension-", "ai-", "ai-polarity-", "ai-condition-")):
                q.key = q.key[: -len(previous_id)] + item.id
    return result, stats
