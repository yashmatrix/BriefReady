from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from .schemas import (
    ClientQuestion,
    EvidenceItem,
    Polarity,
    ProjectType,
    ReviewFlag,
    Status,
)


@dataclass(frozen=True)
class PatternSpec:
    key: str
    label: str
    regex: re.Pattern[str]
    kind: str


MONTH = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|"
    r"aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
)
WEEKDAY = r"(?:mon|tues|wednes|thurs|fri|satur|sun)day"
DATE_RE = re.compile(
    rf"\b(?:"
    rf"\d{{1,2}}(?:st|nd|rd|th)?\s+{MONTH}(?:\s+\d{{4}})?|"
    rf"(?:end of|early|mid)\s+{MONTH}|"
    rf"{MONTH}\s+\d{{1,2}}(?!\s*-?\s*(?:pages?|screens?|products?|rounds?|revisions?|words?))(?:,?\s+\d{{4}})?|"
    rf"(?:next|this)\s+(?:week|month|{WEEKDAY})|"
    rf"by\s+{WEEKDAY}|tomorrow|"
    rf"\d{{1,2}}[/-]\d{{1,2}}(?:[/-]\d{{2,4}})?"
    rf")\b",
    re.IGNORECASE,
)
BUDGET_RE = re.compile(
    r"(?:₹|\b(?:rs\.?|inr)\s*|\$)\s?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\s?(?:k|lakhs?)?",
    re.IGNORECASE,
)
PAGES_RE = re.compile(
    r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|single)\s*[- ]\s*(?:pages?|screens?)\b",
    re.IGNORECASE,
)
REVISIONS_RE = re.compile(
    r"\b(?:\d+|one|two|three|four|five|unlimited)\s+(?:rounds? of )?(?:revisions?|rounds?)\b",
    re.IGNORECASE,
)
PRODUCTS_RE = re.compile(r"\b\d+\s+products?\b", re.IGNORECASE)
PAYMENT_METHOD_RE = re.compile(
    r"\b(?:cash on delivery|cod|upi|bank transfer|whatsapp orders?|razorpay|stripe|paypal|payu)"
    r"(?:\s*(?:,|and|or|&)\s*(?:cash on delivery|cod|upi|bank transfer|whatsapp orders?|razorpay|stripe|paypal|payu))*\b",
    re.IGNORECASE,
)
SUPPLY_RE = re.compile(
    r"\b(?:i|we)(?:'ll| will)?\s+(?:provide|supply|send|give|share|deliver)\b[^.!?\n]*",
    re.IGNORECASE,
)
URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)

NEGATION_RE = re.compile(
    r"\b(?:not|no|don't|dont|do not|won't|can't|shouldn't|isn't|aren't|drop|remove|doesn't|does not|never|without|skip|exclude|excluding|instead of|no need for|nahi|nahin|mat|bina)\b",
    re.IGNORECASE,
)
CONDITION_RE = re.compile(
    r"\b(?:if|unless|maybe|might|perhaps|optional|depends|only when|for now|we will see|could|possibly|not sure|unsure|considering|(?:i|we) may|agar|shayad)\b",
    re.IGNORECASE,
)

TOP_SPECS = [
    PatternSpec("online_store", "Online store", re.compile(r"\b(?:online store|e-?commerce (?:store|site|website)|online shop)\b", re.I), "deliverable"),
    PatternSpec("website", "Website", re.compile(r"\b(?:web ?site|landing page|web ?app)\b", re.I), "deliverable"),
    PatternSpec("mobile_app", "Mobile app", re.compile(r"\b(?:mobile app|android app|ios app|app)\b", re.I), "deliverable"),
    PatternSpec("logo", "Logo design", re.compile(r"\blogo\b", re.I), "deliverable"),
    PatternSpec("graphics", "Poster / graphics", re.compile(r"\b(?:poster|brochure|banner|flyer)\b", re.I), "deliverable"),
    PatternSpec("written_content", "Written content", re.compile(r"\b(?:blog posts?|articles?|copywriting)\b", re.I), "deliverable"),
]
FEATURE_SPECS = [
    PatternSpec("payment_gateway", "Payment gateway", re.compile(r"\b(?:payment gateways?|online payments?|payments?|checkout)\b", re.I), "feature"),
    PatternSpec("login", "User login", re.compile(r"\b(?:log ?in|sign ?up|user accounts?)\b", re.I), "feature"),
    PatternSpec("blog", "Blog", re.compile(r"\bblog\b", re.I), "feature"),
    PatternSpec("contact_form", "Contact form", re.compile(r"\bcontact form\b", re.I), "feature"),
    PatternSpec("admin_panel", "Admin panel", re.compile(r"\b(?:admin panel|dashboard|cms)\b", re.I), "feature"),
    PatternSpec("search", "Search", re.compile(r"\bsearch\b", re.I), "feature"),
    PatternSpec("booking", "Booking", re.compile(r"\b(?:bookings?|appointments?)\b", re.I), "feature"),
    PatternSpec("chat", "Chat", re.compile(r"\bchat(?:bot)?\b", re.I), "feature"),
    PatternSpec("newsletter", "Newsletter", re.compile(r"\bnewsletter\b", re.I), "feature"),
    PatternSpec("multilingual", "Multilingual", re.compile(r"\bmulti-?lingual\b", re.I), "feature"),
    PatternSpec("shopping_cart", "Shopping cart", re.compile(r"\bcart\b", re.I), "feature"),
]
NUMBER_SPECS = [
    PatternSpec("deadline", "Deadline", DATE_RE, "number"),
    PatternSpec("pages", "Pages", PAGES_RE, "number"),
    PatternSpec("budget", "Budget", BUDGET_RE, "number"),
    PatternSpec("revisions", "Revisions", REVISIONS_RE, "number"),
    PatternSpec("products", "Products", PRODUCTS_RE, "number"),
]

VAGUE_SPECS: list[tuple[str, re.Pattern[str], str, str, str, int]] = [
    (
        "style",
        re.compile(r"\b(?:modern|clean|simple|minimal|nice|beautiful|attractive|professional|premium|creative|user-friendly|badhiya|mast|sundar|achha|accha)\b", re.I),
        "Do you have 2–3 reference sites or examples you like?",
        "“Modern” means different things to different people",
        "Share 2–3 links",
        2,
    ),
    (
        "deadline",
        re.compile(r"\b(?:quickly|quick|fast|asap|soon|urgent|jaldi|jldi|turant|fatafat)\b", re.I),
        "What is the deadline date?",
        "“Quickly” cannot be planned or priced",
        "A fixed date",
        3,
    ),
    (
        "budget",
        re.compile(r"\b(?:cheap|affordable|low[- ]cost|sasta|saste)\b", re.I),
        "What is your budget range?",
        "“Cheap” cannot be priced",
        "A fixed range",
        3,
    ),
    (
        "scope",
        re.compile(r"\b(?:etc|and so on|a few|several|various|basic)\b", re.I),
        "Can you list exactly what is included?",
        "Open-ended wording hides scope",
        "A numbered list",
        2,
    ),
]

COMMON_DEADLINE = (
    "deadline",
    "Deadline",
    DATE_RE,
    "What is the deadline date?",
    "Work cannot be planned without a date",
    "A fixed date, agreed in writing",
    3,
)
COMMON_BUDGET = (
    "budget",
    "Budget",
    BUDGET_RE,
    "What is your budget range?",
    "Prevents a mismatch on price",
    "A fixed range",
    2,
)
COMMON_REVISIONS = (
    "revisions",
    "Revision rounds",
    REVISIONS_RE,
    "How many rounds of revisions are included?",
    "Unlimited revisions become unpaid hours",
    "2 rounds",
    2,
)
COMMON_DONE = (
    "done",
    "Definition of done",
    re.compile(r"\b(?:sign.?off|accept(?:ed|ance)?|definition of done|handover)\b", re.I),
    "How will we both know the work is finished?",
    "Avoids late disputes",
    "Client sign-off on a checklist",
    2,
)

CHECKLISTS: dict[ProjectType, list[tuple]] = {
    ProjectType.website: [
        ("pages", "Pages needed", re.compile(r"\bpages?\b", re.I), "Which pages do you need?", "Page count drives scope", "Home, About, Services, Contact", 3),
        ("features", "Features", re.compile(r"\b(?:form|login|store|blog|booking|search|chat|cart|payment)\b", re.I), "What should the site do besides display information?", "Features are the biggest scope driver", "Contact form only", 2),
        ("content", "Content owner", re.compile(r"\b(?:content|copy|text|images?|photos?|logo)\b", re.I), "Who will supply the text, images and logo?", "Late content delays delivery", "Client supplies all content", 3),
        COMMON_DEADLINE,
        COMMON_BUDGET,
        ("hosting", "Domain and hosting", re.compile(r"\b(?:domain|hosting)\b", re.I), "Who buys and manages the domain and hosting?", "Affects launch and ongoing cost", "Client owns the accounts", 1),
        COMMON_REVISIONS,
        COMMON_DONE,
    ],
    ProjectType.app: [
        ("platform", "Platforms", re.compile(r"\b(?:ios|android|web)\b", re.I), "Which platforms: Android, iOS, web?", "Each platform multiplies the work", "Android first", 3),
        ("features", "Core features", re.compile(r"\b(?:login|booking|chat|payment|search|notification)\b", re.I), "List the 3–5 must-have features.", "Features drive scope", "The top 3 only", 3),
        ("backend", "Backend and data", re.compile(r"\b(?:backend|api|database)\b", re.I), "Is there an existing backend or API?", "Changes the build plan", "New backend", 2),
        ("design", "Design source", re.compile(r"\b(?:figma|mockup|wireframe|design)\b", re.I), "Do you have designs or wireframes?", "Design work is separate scope", "Designer supplies screens", 2),
        COMMON_DEADLINE,
        COMMON_BUDGET,
        COMMON_REVISIONS,
        COMMON_DONE,
    ],
    ProjectType.design: [
        ("format", "Deliverable formats", re.compile(r"\b(?:logo|poster|banner|brochure|flyer|social)\b", re.I), "Which items exactly (logo, poster, banner…)?", "Defines the count of assets", "A numbered list", 3),
        ("brand", "Brand references", re.compile(r"\b(?:colou?rs?|brand|guideline|reference|style)\b", re.I), "Colours, brand guidelines or references?", "Avoids style guesswork", "Share 2–3 references", 3),
        ("files", "File formats", re.compile(r"\b(?:png|svg|pdf|source file|psd)\b", re.I), "Which file formats do you need?", "Source files cost extra", "PNG + PDF", 2),
        COMMON_DEADLINE,
        COMMON_BUDGET,
        COMMON_REVISIONS,
    ],
    ProjectType.content: [
        ("length", "Length", re.compile(r"\b\d+\s*words?\b", re.I), "How long should each piece be?", "Length sets effort", "800 words", 3),
        ("tone", "Tone", re.compile(r"\b(?:tone|voice|formal|casual)\b", re.I), "What tone should it have?", "Avoids rewrites", "Friendly and clear", 2),
        ("audience", "Audience", re.compile(r"\b(?:audience|readers?|customers?)\b", re.I), "Who is the audience?", "Shapes the writing", "Prospective customers", 3),
        ("sources", "Sources", re.compile(r"\b(?:sources?|research|references?)\b", re.I), "Do you provide sources or should I research?", "Research is separate effort", "Client provides notes", 2),
        COMMON_DEADLINE,
        COMMON_BUDGET,
        COMMON_REVISIONS,
    ],
}

EXTRA_STORE_CHECKS = [
    ("products", "Number of products", PRODUCTS_RE, "About how many products will the store have?", "Drives catalogue effort", "Up to 50", 2),
    ("photos", "Product photos", re.compile(r"\b(?:photos?|images?)\b", re.I), "Who supplies the product photos?", "Photos delay launches", "Client supplies photos", 2),
    ("paymethod", "How customers pay", PAYMENT_METHOD_RE, "Without an online payment gateway, how will customers pay (cash on delivery, bank transfer, UPI, WhatsApp orders)?", "A store needs a payment path", "Cash on delivery + bank transfer", 3),
]

TENSIONS = [
    (re.compile(r"^(?:simple|minimal|clean)$", re.I), "Simple vs. many features"),
    (re.compile(r"^(?:cheap|affordable|low[- ]cost)$", re.I), "Cheap vs. many features"),
    (re.compile(r"^(?:quickly|quick|fast|asap)$", re.I), "Fast vs. complex"),
]

ANSWER_PATTERNS: dict[str, re.Pattern[str]] = {
    "deadline": DATE_RE,
    "pages": PAGES_RE,
    "budget": BUDGET_RE,
    "revisions": REVISIONS_RE,
    "products": PRODUCTS_RE,
    "paymethod": PAYMENT_METHOD_RE,
    "content": SUPPLY_RE,
    "photos": SUPPLY_RE,
    "style": URL_RE,
    "platform": re.compile(r"\b(?:android|ios|web)\b", re.I),
    "backend": re.compile(r"\b(?:existing backend|new backend|api|database)\b", re.I),
    "design": re.compile(r"\b(?:figma|mockup|wireframe|design)\b", re.I),
    "length": re.compile(r"\b\d+\s*words?\b", re.I),
    "tone": re.compile(r"\b(?:formal|casual|friendly|professional|conversational)\b", re.I),
    "audience": re.compile(r"\b(?:customers?|readers?|students?|business owners?|developers?)\b", re.I),
    "sources": re.compile(r"\b(?:client provides|i will research|we will research|sources provided)\b", re.I),
    "hosting": re.compile(r"\b(?:domain|hosting|hosted)\b", re.I),
    "format": re.compile(r"\b(?:logo|poster|banner|brochure|flyer|social media)\b", re.I),
    "brand": re.compile(r"\b(?:brand guidelines|colou?rs?|references?)\b", re.I),
    "files": re.compile(r"\b(?:png|svg|pdf|psd|source files?)\b", re.I),
    "features": re.compile(r"\b(?:contact form|login|booking|chat|payment|search|notification|cart|blog)\b", re.I),
    "platforms": re.compile(r"\b(?:android|ios|web)\b", re.I),
}

ANSWER_LABELS = {
    "deadline": "Deadline",
    "pages": "Pages",
    "budget": "Budget",
    "revisions": "Revisions",
    "products": "Products",
    "paymethod": "Payment method",
    "content": "Content owner",
    "photos": "Product photos",
    "style": "Style references",
    "platform": "Platforms",
    "backend": "Backend and data",
    "design": "Design source",
    "length": "Length",
    "tone": "Tone",
    "audience": "Audience",
    "sources": "Sources",
    "hosting": "Domain and hosting",
    "format": "Deliverable formats",
    "brand": "Brand references",
    "files": "File formats",
    "features": "Features",
    "platforms": "Platforms",
}


def detect_project_type(text: str, selected: ProjectType) -> ProjectType:
    if selected != ProjectType.auto:
        return selected
    if re.search(r"\b(?:app|android|ios)\b", text, re.I):
        return ProjectType.app
    if re.search(r"\b(?:web ?site|site|store|shop|landing page)\b", text, re.I):
        return ProjectType.website
    if re.search(r"\b(?:logo|poster|banner|brochure|flyer|brand)\b", text, re.I):
        return ProjectType.design
    if re.search(r"\b(?:blog|article|copywriting|write)\b", text, re.I):
        return ProjectType.content
    return ProjectType.website


def _new_item_id(index: int) -> str:
    return f"item-{index:03d}"


def _sentence_bounds(text: str, position: int) -> tuple[int, int]:
    left = max(text.rfind(mark, 0, position) for mark in ".!?\n") + 1
    right_candidates = [text.find(mark, position) for mark in ".!?\n"]
    right_candidates = [p for p in right_candidates if p >= 0]
    right = min(right_candidates) + 1 if right_candidates else len(text)
    while left < len(text) and text[left].isspace():
        left += 1
    return left, right


def _clause_bounds(text: str, position: int, sentence_start: int, sentence_end: int) -> tuple[int, int]:
    left_candidates = [text.rfind(mark, sentence_start, position) for mark in ",;:"]
    left = max((candidate for candidate in left_candidates if candidate >= 0), default=sentence_start - 1) + 1
    right_candidates = [text.find(mark, position, sentence_end) for mark in ",;:"]
    right_candidates = [p for p in right_candidates if p >= 0]
    right = min(right_candidates) if right_candidates else sentence_end
    return left, right


def _normalize_value(value: str) -> str:
    value = value.casefold()
    replacements = {"one": "1", "single": "1", "two": "2", "three": "3", "four": "4", "five": "5"}
    for word, digit in replacements.items():
        value = re.sub(rf"\b{word}\b", digit, value)
    value = re.sub(r"(\d)(?:st|nd|rd|th)\b", r"\1", value)
    value = re.sub(r"\b(?:pages?|screens?|revisions?|rounds?(?: of)?|products?)\b", "", value)
    return re.sub(r"[^a-z0-9]", "", value)


def _make_question(key: str, text: str, why: str, suggested_default: str, priority: int) -> ClientQuestion:
    return ClientQuestion(
        key=key,
        text=text,
        why=why,
        suggested_default=suggested_default,
        priority=priority,
    )


def _item(
    *,
    index: int,
    key: str,
    label: str,
    kind: str,
    quote: str | None,
    start: int | None,
    end: int | None,
    status: Status = Status.confirmed,
    polarity: Polarity = Polarity.required,
    reason: str = "Quote verified; no review flag.",
    questions: list[ClientQuestion] | None = None,
    source: str = "Request",
) -> EvidenceItem:
    return EvidenceItem(
        id=_new_item_id(index),
        key=key,
        label=label,
        kind=kind,  # type: ignore[arg-type]
        status=status,
        polarity=polarity,
        quote=quote,
        start=start,
        end=end,
        source=source,
        reason=reason,
        questions=questions or [],
    )


def _add_regex_items(text: str, specs: Iterable[PatternSpec], items: list[EvidenceItem]) -> None:
    for spec in specs:
        for match in spec.regex.finditer(text):
            # Keep the first mention of repeated feature names; repeated numbers matter for conflict detection.
            if spec.kind != "number" and any(i.key == spec.key for i in items):
                continue
            if any(i.start == match.start() and i.end == match.end() for i in items):
                continue
            items.append(
                _item(
                    index=len(items) + 1,
                    key=spec.key,
                    label=f"{spec.label}: {match.group(0)}" if spec.kind == "number" else spec.label,
                    kind=spec.kind,
                    quote=match.group(0),
                    start=match.start(),
                    end=match.end(),
                )
            )


# Words that end the reach of an earlier "no / don't". A plain comma does not,
# so that every entry in "No blog, login or chat" is covered.
SCOPE_BREAK_RE = re.compile(
    r"[;:]|\b(?:but|however|actually|just|only|instead(?! of))\b|"
    r"(?:,|\band)\s*(?=(?:i|we|please|add|build|include|make|need|want)\b)",
    re.IGNORECASE,
)
TRAILING_NEGATION_RE = re.compile(
    r"^\s*(?:(?:is|are|will be|should be|must be)\s+)?"
    r"(?:not\b(?!\s+(?:have|include|look|use|require|sure))|no longer|isn't|aren't|nahi|nahin|mat\b|excluded|removed)",
    re.IGNORECASE,
)
POLITE_REQUEST_RE = re.compile(r"\b(?:can|could|would|will) you\b", re.IGNORECASE)
START_WORDS_RE = re.compile(r"\b(?:start(?:s|ing)?|begin(?:s|ning)?|kick[- ]?off)\b", re.IGNORECASE)
END_WORDS_RE = re.compile(r"\b(?:deliver\w*|launch\w*|deadline|due|finish\w*|complete\w*|ready|live|by)\b", re.IGNORECASE)


def _plain(text: str) -> str:
    """Straighten curly apostrophes. Length is unchanged, so offsets stay valid."""
    return text.replace("\u2019", "'").replace("\u2018", "'").replace("\u02bc", "'")


def _read_mention(text: str, start: int, end: int) -> tuple[str | None, str | None]:
    """Return (negation cue, uncertainty cue) for one mention of a requirement."""
    text = _plain(text)
    left, right = _sentence_bounds(text, start)
    sentence = text[left:right]
    before = SCOPE_BREAK_RE.split(text[left:start])[-1]
    before = re.sub(r"\bnot (?:sure|only)\b", "", before, flags=re.IGNORECASE)
    negation = NEGATION_RE.search(before) or TRAILING_NEGATION_RE.search(text[end:right])

    wording = POLITE_REQUEST_RE.sub("", sentence)
    condition = CONDITION_RE.search(wording)
    uncertain = condition.group(0) if condition else None
    if not uncertain and sentence.rstrip().endswith("?") and not POLITE_REQUEST_RE.search(sentence):
        uncertain = "?"
    return (negation.group(0).strip() if negation else None), uncertain


def _add_changed_mentions(text: str, items: list[EvidenceItem]) -> None:
    """Keep a later mention when it says something different from the first one."""
    for spec in TOP_SPECS + FEATURE_SPECS:
        seen: set[tuple[bool, bool]] = set()
        for match in spec.regex.finditer(text):
            negation, uncertain = _read_mention(text, match.start(), match.end())
            state = (bool(negation), bool(uncertain))
            if seen and state not in seen:
                items.append(
                    _item(index=len(items) + 1, key=spec.key, label=spec.label, kind=spec.kind,
                          quote=match.group(0), start=match.start(), end=match.end())
                )
            seen.add(state)


def _separate_start_dates(text: str, items: list[EvidenceItem]) -> None:
    """A date introduced by "start" or "begin" is not the delivery deadline."""
    previous_end = 0
    for item in sorted((i for i in items if i.key == "deadline" and i.kind == "number"), key=lambda i: i.start):
        left = max(_sentence_bounds(text, item.start)[0], previous_end)
        lead = text[left:item.start]
        last_start = max((m.end() for m in START_WORDS_RE.finditer(lead)), default=-1)
        last_end = max((m.end() for m in END_WORDS_RE.finditer(lead)), default=-1)
        if last_start > last_end:
            item.key, item.label = "start_date", f"Start date: {item.quote}"
        previous_end = item.end


def _date_parts(value: str) -> tuple[int, int, str] | None:
    """(day, month, year) for an exact date, or None if it cannot be read safely."""
    value = value.casefold()
    numeric = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?", value)
    if numeric:
        day, month = int(numeric[1]), int(numeric[2])
        # Both numbers up to 12 could be day/month or month/day.
        if day <= 12 or month > 12:
            return None
        return day, month, numeric[3][-2:] if numeric[3] else ""
    months = "jan feb mar apr may jun jul aug sep oct nov dec".split()
    day = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\b", value)
    month = re.search(rf"\b({'|'.join(months)})[a-z]*", value)
    year = re.search(r"\b\d{4}\b", value)
    if not (day and month):
        return None
    return int(day[1]), months.index(month[1]) + 1, year[0][-2:] if year else ""


def _distinct_values(key: str, group: list[EvidenceItem]) -> int:
    if key not in {"deadline", "start_date"}:
        return len({_normalize_value(i.quote or "") for i in group})
    parsed = [_date_parts(i.quote or "") for i in group]
    exact = {p[:2] for p in parsed if p}
    years = {p[2] for p in parsed if p and p[2]}
    other = {_normalize_value(i.quote or "") for i, p in zip(group, parsed) if not p}
    return len(exact) + len(other) + max(len(years) - 1, 0)


def _apply_interpretation_gates(text: str, items: list[EvidenceItem]) -> None:
    numeric_groups: dict[str, list[EvidenceItem]] = {}
    mentions: dict[str, list[tuple[EvidenceItem, bool, bool]]] = {}
    for item in items:
        if item.kind == "vague" or not item.quote or item.start is None:
            continue
        sentence_start, sentence_end = _sentence_bounds(text, item.start)
        sentence = text[sentence_start:sentence_end]
        negation, condition = _read_mention(text, item.start, item.end or item.start)
        if item.kind in {"deliverable", "feature"} and item.key:
            mentions.setdefault(item.key, []).append((item, bool(negation), bool(condition)))

        if negation and item.kind in {"deliverable", "feature"}:
            cue = negation
            item.status = Status.unclear
            item.flags.append(
                ReviewFlag(
                    type="negation",
                    message=(
                        f'The phrase is near the negation cue “{cue}” in the same clause: '
                        f'“{sentence.strip()}”. The intended polarity needs human review.'
                    ),
                )
            )
            # A rejected item is never left as "required"; a hedged rejection stays undecided.
            item.polarity = Polarity.undecided if condition else Polarity.excluded
            item.suggested_reading = None if condition else Polarity.excluded
            item.questions.append(
                _make_question(
                    f"negation-{item.id}",
                    f'Should “{item.label}” be excluded? Your request says “{sentence.strip()}”.',
                    "The wording may mean this item is not wanted.",
                    "Excluded",
                    3,
                )
            )

        if condition:
            item.status = Status.unclear
            item.condition = condition
            item.flags.append(
                ReviewFlag(
                    type="condition",
                    message=f'Conditional or hedged wording (“{condition}”): “{sentence.strip()}”.',
                )
            )
            item.questions.append(
                _make_question(
                    f"condition-{item.id}",
                    f'Is “{item.label}” definitely in scope, or is it still undecided?',
                    "Hedged wording cannot be planned as a firm requirement.",
                    "Client to decide",
                    2,
                )
            )

        if item.kind == "number" and item.key:
            numeric_groups.setdefault(item.key, []).append(item)

    for key, found in mentions.items():
        if len({(negated, hedged) for _, negated, hedged in found}) < 2:
            continue
        for item, _, _ in found:
            item.group_id = key
            item.suggested_reading = None  # the reviewer must pick one mention
            item.flags.append(
                ReviewFlag(type="conflict", message=f"The request says different things about “{item.label}”.")
            )
            item.questions.append(
                _make_question(f"conflict-{key}", f"Do you want “{item.label}” included or not?",
                               "The request says different things about it.", "Client to choose", 3)
            )

    for key, group in numeric_groups.items():
        if _distinct_values(key, group) > 1:
            quoted_values = [f'“{item.quote}”' for item in group]
            joined = " vs ".join(quoted_values)
            for item in group:
                item.status = Status.unclear
                item.flags.append(
                    ReviewFlag(
                        type="conflict",
                        message=f"Conflicting {key} values: {joined}. The tool will not choose one.",
                    )
                )
                item.group_id = key
                item.questions.append(
                    _make_question(
                        f"conflict-{key}",
                        f"Which {('date' if key == 'deadline' else key)} applies: {' or '.join(quoted_values)}?",
                        f"The request contains more than one {key} value.",
                        "Client to choose",
                        3,
                    )
                )

    non_negated_features = [i for i in items if i.kind == "feature" and not any(f.type == "negation" for f in i.flags)]
    if len(non_negated_features) >= 4:
        for item in items:
            if item.kind != "vague" or not item.quote:
                continue
            tension = next((description for regex, description in TENSIONS if regex.fullmatch(item.quote.strip())), None)
            if tension:
                item.status = Status.unclear
                item.flags.append(
                    ReviewFlag(type="tension", message=f"Known tension: {tension} ({len(non_negated_features)} separate features requested).")
                )
                item.questions.append(
                    _make_question(
                        f"tension-{item.id}",
                        f"What matters most: {tension.lower().replace(' vs. ', ' or ')}?",
                        "The request may be pulling in two directions.",
                        "Client to choose",
                        2,
                    )
                )

    for item in items:
        if item.flags:
            item.status = Status.unclear
            item.reason = "The quote exists, but its meaning is uncertain and needs a person to review it."


def _add_vague_items(text: str, items: list[EvidenceItem]) -> None:
    for key, regex, question, why, default, priority in VAGUE_SPECS:
        for match in regex.finditer(text):
            if any(i.start == match.start() and i.end == match.end() for i in items):
                continue
            items.append(
                _item(
                    index=len(items) + 1,
                    key=key,
                    label=f'Vague: “{match.group(0)}”',
                    kind="vague",
                    quote=match.group(0),
                    start=match.start(),
                    end=match.end(),
                    status=Status.unclear,
                    reason="Vague term; the request does not make it measurable.",
                    questions=[_make_question(key, question, why, default, priority)],
                )
            )


def _add_missing_items(text: str, project_type: ProjectType, items: list[EvidenceItem]) -> None:
    checklist = list(CHECKLISTS[project_type])
    is_store = bool(re.search(r"\b(?:store|shop|e-?commerce)\b", text, re.I)) and project_type == ProjectType.website
    if is_store:
        checklist.extend(EXTRA_STORE_CHECKS)

    for key, label, regex, question, why, default, priority in checklist:
        # A start date must not count as the deadline, so rely on the detected items.
        already_detected = key != "deadline" and bool(regex.search(text))
        already_keyed = any(item.key == key and item.kind == "number" for item in items)
        if key == "features":
            already_detected = already_detected or any(item.kind == "feature" for item in items)
        if key == "paymethod":
            gateway_is_present_and_positive = any(
                item.label == "Payment gateway" and not any(flag.type == "negation" for flag in item.flags)
                for item in items
            )
            already_detected = already_detected or gateway_is_present_and_positive
        if key in {"content", "photos"} and regex.search(text):
            # Merely mentioning content or photos is not the same as naming its owner.
            already_detected = bool(SUPPLY_RE.search(text))
        if already_detected or already_keyed:
            continue

        items.append(
            _item(
                index=len(items) + 1,
                key=key,
                label=label,
                kind="missing",
                quote=None,
                start=None,
                end=None,
                status=Status.missing,
                polarity=Polarity.undecided,
                reason="An important project decision is not settled by the request.",
                questions=[_make_question(key, question, why, default, priority)],
                source="Checklist",
            )
        )


def quote_is_verifiable(original: str, quote: str) -> bool:
    """Gate 1: a quote must be an exact substring after whitespace normalisation."""
    collapse = lambda value: re.sub(r"\s+", " ", value).strip()
    return bool(collapse(quote)) and collapse(quote) in collapse(original)


def _validate_quotes(text: str, items: list[EvidenceItem]) -> tuple[list[EvidenceItem], int, int]:
    kept: list[EvidenceItem] = []
    verified = 0
    checked = 0
    for item in items:
        if item.quote is None:
            kept.append(item)
            continue
        checked += 1
        if quote_is_verifiable(text, item.quote):
            verified += 1
            # Rule items already carry original offsets. If a caller supplied an item without offsets,
            # recover the first literal occurrence when available.
            if item.start is None:
                pos = text.find(item.quote)
                if pos >= 0:
                    item.start, item.end = pos, pos + len(item.quote)
            kept.append(item)
        else:
            # A claim without evidence is not displayed as a fact.
            continue
    return kept, verified, checked


def analyse_request(text: str, selected_type: ProjectType) -> tuple[ProjectType, list[EvidenceItem], str]:
    project_type = detect_project_type(text, selected_type)
    items: list[EvidenceItem] = []

    _add_regex_items(text, TOP_SPECS, items)
    _add_regex_items(text, FEATURE_SPECS, items)
    _add_changed_mentions(text, items)
    _add_regex_items(text, NUMBER_SPECS, items)
    _separate_start_dates(text, items)
    _add_vague_items(text, items)
    _apply_interpretation_gates(text, items)
    _add_missing_items(text, project_type, items)

    items.sort(key=lambda item: (item.kind == "missing", item.start if item.start is not None else 10**9, item.id))
    # Stable, compact IDs after ordering make the client/server payload easier to inspect.
    for index, item in enumerate(items, start=1):
        item.id = _new_item_id(index)
        for question in item.questions:
            # Question keys based on item ID must remain unique after sorting.
            if question.key.startswith(("negation-", "condition-", "tension-")):
                question.key = question.key.split("-", 1)[0] + f"-{item.id}"

    items, verified, checked = _validate_quotes(text, items)
    quote_gate = f"{verified}/{checked} quotes verified" if checked else "No quoted claims"
    return project_type, items, quote_gate


def score_items(items: list[EvidenceItem]):
    from .schemas import ClarityScore

    total = len(items)
    confirmed = sum(item.status == Status.confirmed for item in items)
    undecided = total - confirmed
    ratio = undecided / total if total else 0.0
    risk = "High" if ratio > 0.6 else "Medium" if ratio > 0.3 else "Low"
    conflicts = len({item.group_id for item in items if item.group_id})
    return ClarityScore(
        confirmed=confirmed,
        total=total,
        vague_terms=sum(item.kind == "vague" and item.status != Status.confirmed for item in items),
        conflicts=conflicts,
        flagged=sum(bool(item.flags) for item in items),
        undecided=undecided,
        risk=risk,
    )


def collect_questions(items: list[EvidenceItem]) -> list[ClientQuestion]:
    by_key: dict[str, ClientQuestion] = {}
    for item in items:
        if item.status == Status.confirmed:
            continue
        for question in item.questions:
            if question.key not in by_key:
                by_key[question.key] = question
    return sorted(by_key.values(), key=lambda question: (-question.priority, question.text.casefold()))


DEADLINE_CONTEXT_RE = re.compile(r"\b(?:deadline|launch\w*|due|go(?:es)? live|ready|finish\w*|complete\w*)\b", re.I)
FILLER_RE = re.compile(r"\b(?:it'?s|is|on|by|before|the|date|please|fine|ok|okay|yes|maybe|perhaps|either|or|and)\b|[\W_]", re.I)


def _answers(key: str, reply: str) -> list[re.Match[str]]:
    """Matches in the reply that are really about this question."""
    pattern = ANSWER_PATTERNS.get(key)
    found = []
    for match in pattern.finditer(_plain(reply)) if pattern else []:
        left, right = _sentence_bounds(reply, match.start())
        sentence = _plain(reply)[left:right]
        if key == "deadline":
            bare = not FILLER_RE.sub("", DATE_RE.sub("", sentence))
            if START_WORDS_RE.search(sentence) or not (bare or DEADLINE_CONTEXT_RE.search(sentence)):
                continue
        if key in {"content", "photos"}:
            wanted = r"photos?|images?" if key == "photos" else r"content|text|copy|images?|photos?|logo"
            if not re.search(rf"\b(?:{wanted})\b", match.group(0), re.I):
                continue
        found.append(match)
    return found


def _value(item: EvidenceItem) -> str:
    text = item.quote or item.label
    return f"{text} (excluded)" if item.polarity == Polarity.excluded else text


def apply_client_reply(
    original_text: str,
    project_type: ProjectType,
    items: list[EvidenceItem],
    reply_text: str,
):
    from copy import deepcopy
    from .schemas import ReplyChange

    updated = deepcopy(items)
    before_score = score_items(updated)
    before = {item.id: item.model_copy(deep=True) for item in updated}
    reply = reply_text.strip()
    answered = 0

    def from_reply(item: EvidenceItem, quote: str, status: Status, reason: str, flag: str | None = None) -> None:
        item.quote, item.start, item.end, item.source = quote, -1, -1, "Client reply"
        item.status, item.reason, item.team_note = status, reason, None
        item.flags = [ReviewFlag(type=flag, message=f"{reason} Reply: “{quote}”")] if flag else []
        if status == Status.confirmed:
            item.questions, item.suggested_reading, item.group_id, item.condition = [], None, None, None

    def add(key: str, label: str, kind: str, quote: str, reason: str, flag: str) -> EvidenceItem:
        number = len(before) + len(updated) + 1
        item = _item(index=number, key=key, label=label, kind=kind, quote=quote, start=-1, end=-1)
        item.id = f"reply-{number:03d}"
        from_reply(item, quote, Status.unclear, reason, flag)
        updated.append(item)
        return item

    # 1. Answers to checklist, number and vague-term questions.
    for key in list(dict.fromkeys(i.key for i in updated if i.key)):
        matches = _answers(key, reply)
        if not matches:
            continue
        group = [i for i in updated if i.key == key]
        open_items = [i for i in group if i.status != Status.confirmed]
        match = matches[0]
        quote = reply[match.start():match.end()]
        left, right = _sentence_bounds(reply, match.start())
        sentence = reply[left:right].strip()
        negation, uncertain = _read_mention(reply, match.start(), match.end())
        negation = negation or re.search(r"\b(?:no|not|nothing|none|never)\b", quote, re.I)
        several = _distinct_values(key, [_item(index=0, key=key, label="", kind="number",
                  quote=reply[m.start():m.end()], start=0, end=0) for m in matches]) > 1
        doubtful = bool(negation or uncertain or several)

        if not open_items:
            # A different value for something already confirmed is a conflict, not an overwrite.
            known = {_normalize_value(i.quote or "") for i in group}
            if key in {"deadline", "pages", "budget", "revisions", "products"} and _normalize_value(quote) not in known:
                reason = "The reply gives a different value from the confirmed one."
                for item in group:
                    item.status, item.group_id, item.reason = Status.unclear, key, reason
                    item.flags.append(ReviewFlag(type="conflict", message=f"{reason} Reply: “{sentence}”"))
                add(key, f"{ANSWER_LABELS[key]}: {quote}", "number", quote, reason, "conflict").group_id = key
            continue

        keep = next((i for i in open_items if i.kind == "missing"), open_items[0])
        if doubtful:
            from_reply(keep, sentence, Status.unclear, "The reply is hedged, negated or gives several values.", "condition")
            continue
        merged = {i.id for i in open_items if i is not keep}
        updated = [i for i in updated if i.id not in merged]
        from_reply(keep, quote, Status.confirmed, "Answered in the client reply.")
        keep.polarity = Polarity.required
        keep.kind = "number" if key in {"deadline", "pages", "budget", "revisions", "products"} else "decision"
        keep.label = f"{ANSWER_LABELS.get(key, key)}: {quote}"
        answered += 1

    # 2. Features the reply accepts, rejects or newly asks for.
    for spec in FEATURE_SPECS:
        match = spec.regex.search(_plain(reply))
        if not match:
            continue
        quote = reply[match.start():match.end()]
        negation, uncertain = _read_mention(reply, match.start(), match.end())
        left, right = _sentence_bounds(reply, match.start())
        sentence = reply[left:right].strip()
        wanted = Polarity.excluded if negation else Polarity.required
        existing = next((i for i in updated if i.key == spec.key), None)
        if existing is None:
            item = add(spec.key, spec.label, "feature", quote, "Mentioned for the first time in the reply.", "fuzzy")
            item.polarity = Polarity.undecided if uncertain else wanted
            item.suggested_reading = None if uncertain else wanted
        elif existing.status == Status.confirmed:
            if existing.polarity != wanted:
                from_reply(existing, sentence, Status.unclear, "The reply contradicts the confirmed reading.", "conflict")
        elif uncertain:
            from_reply(existing, sentence, Status.unclear, "The reply is still uncertain.", "condition")
        elif negation:
            from_reply(existing, sentence, Status.confirmed, "The client rejected this in the reply.")
            existing.polarity = Polarity.excluded
            answered += 1

    after_score = score_items(updated)
    changes: list[ReplyChange] = []
    for item in updated:
        old = before.get(item.id)
        if old and (_value(old), old.status) == (_value(item), item.status):
            continue
        changes.append(ReplyChange(item_id=item.id, label=item.label,
                                   before=old.status.value if old else "New", after=item.status.value,
                                   previous_value=_value(old) if old else None, new_value=_value(item)))
    for item_id, old in before.items():
        if not any(i.id == item_id for i in updated):
            changes.append(ReplyChange(item_id=item_id, label=old.label, before=old.status.value,
                                       after="Merged into answered item", previous_value=_value(old)))

    message = f"Confirmed {answered} answer(s); {len(changes)} item change(s)." if changes else "Nothing in this reply changed the review."
    return updated, before_score, after_score, changes, answered, message
