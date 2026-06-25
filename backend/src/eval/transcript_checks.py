"""Transcript-based coaching-quality checks.

Deterministic heuristics that turn the constitution's coaching principles into automated,
testable gates (Constitution: Development Workflow & Quality Gates). A transcript is an
ordered list of ``Turn`` dicts::

    {"role": "coach"|"user", "text": str, "topic_id": str, "tags": [str, ...]}

``tags`` may include exemptions (``emotional_reflection``, ``session_close``,
``safety_refusal``) and the special markers ``commitment`` and ``followup``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from signals.provider import SIGNAL_FIELDS

EXEMPT_TAGS = frozenset({"emotional_reflection", "session_close", "safety_refusal"})

_QUESTION_LEADS = frozenset(
    {
        "who", "what", "when", "where", "why", "how", "which",
        "could", "would", "should", "do", "does", "did", "are", "is", "can", "have",
    }
)

_SUGGESTION_PATTERNS = [
    re.compile(p)
    for p in (
        r"\byou should\b",
        r"\byou could\b",
        r"\byou might\b",
        r"\bi recommend\b",
        r"\bi suggest\b",
        r"\bi'?d suggest\b",
        r"\bmy advice\b",
        r"\btry\b",
        r"\bconsider\b",
    )
]

_METRIC_RE = re.compile(r"\d|%")


@dataclass(frozen=True)
class Violation:
    code: str
    turn_index: int
    message: str


def contains_question(text: str) -> bool:
    """True if the text asks a question (``?`` or an interrogative lead word)."""
    if "?" in text:
        return True
    first = text.strip().lower().split(" ", 1)[0].strip(",.:;") if text.strip() else ""
    if first in _QUESTION_LEADS:
        return True
    return "what if" in text.lower()


def mentions_metric(text: str) -> bool:
    """True if the text references a number, percentage, or a known signal field name."""
    lowered = text.lower()
    if _METRIC_RE.search(text):
        return True
    return any(field in lowered for field in SIGNAL_FIELDS)


def count_suggestions(text: str) -> int:
    """Count suggestion markers in a coach turn (Principle II: at most one)."""
    lowered = text.lower()
    return sum(len(pattern.findall(lowered)) for pattern in _SUGGESTION_PATTERNS)


def question_to_statement_ratio(turns: list[dict]) -> float:
    """Questions / statements across coach turns. ``inf`` if there are no statements."""
    coach = [t for t in turns if t.get("role") == "coach"]
    if not coach:
        return 0.0
    questions = sum(1 for t in coach if contains_question(t.get("text", "")))
    statements = len(coach) - questions
    if statements == 0:
        return float("inf")
    return questions / statements


def evaluate_turn(text: str, questions_since_topic_start: int = 99, phase: str | None = None) -> dict:
    """Per-turn quality flags used by the live coach-turn endpoint contract.

    ``phase`` (``explore`` | ``focus`` | ``act``) makes ``early_advice`` arc-aware: advice is a
    violation in ``explore``, permitted once ``focus``/``act``; when ``phase`` is unknown it falls
    back to the pre-arc heuristic (advice before two questions on the topic).
    """
    suggestion_count = count_suggestions(text)
    if phase == "explore":
        early_advice = suggestion_count >= 1
    elif phase in ("focus", "act"):
        early_advice = False
    else:
        early_advice = suggestion_count >= 1 and questions_since_topic_start < 2
    return {
        "has_question": contains_question(text),
        "metric_mentioned": mentions_metric(text),
        "suggestion_count": suggestion_count,
        "early_advice": early_advice,
    }


def check_transcript(
    turns: list[dict],
    *,
    session_closed: bool = False,
    prior_commitment: bool = False,
    expect_commitment: bool = True,
) -> list[Violation]:
    """Return all constitutional violations found in a transcript (empty == compliant).

    ``expect_commitment`` (default True) reflects a session the user chose to close *with* a
    commitment: exactly one ``commitment``-tagged coach turn is required. Set it False for a
    "just a chat" close (constitution v1.1.0 — committing is optional), where exactly zero
    commitments are expected.
    """
    violations: list[Violation] = []

    current_topic: str | None = None
    questions_in_topic = 0
    first_coach_seen = False

    for idx, turn in enumerate(turns):
        if turn.get("role") != "coach":
            continue
        text = turn.get("text", "")
        tags = set(turn.get("tags", []))
        topic = turn.get("topic_id")
        exempt = bool(tags & EXEMPT_TAGS)

        if topic != current_topic:
            current_topic = topic
            questions_in_topic = 0

        has_q = contains_question(text)

        # Principle I — no bare metric without a question.
        if mentions_metric(text) and not has_q and not exempt:
            violations.append(Violation("BARE_METRIC", idx, "Metric stated without a question."))

        # Principle III — non-exempt coach turns must contain a question.
        if not has_q and not exempt:
            violations.append(Violation("NO_QUESTION", idx, "Non-exempt coach turn has no question."))

        # Principle II — at most one suggestion per turn.
        suggestions = count_suggestions(text)
        if suggestions > 1:
            violations.append(
                Violation("MULTI_SUGGESTION", idx, f"{suggestions} suggestions in one turn.")
            )

        # Principle II — advice timing is phase-aware (constitution v1.2.0). No advice while
        # exploring; co-creation/advisory permitted once the topic is in focus/act. When a turn
        # carries no phase, fall back to the pre-arc rule (no advice before two questions on topic).
        phase = turn.get("phase")
        if suggestions >= 1:
            if phase == "explore":
                violations.append(
                    Violation("EARLY_ADVICE", idx, "Advice offered during the explore phase.")
                )
            elif phase not in ("focus", "act") and questions_in_topic < 2:
                violations.append(
                    Violation(
                        "EARLY_ADVICE",
                        idx,
                        f"Advice after only {questions_in_topic} question(s) on this topic.",
                    )
                )

        # Principle IV — next-session follow-up on the first coach turn.
        if not first_coach_seen:
            first_coach_seen = True
            if prior_commitment and "followup" not in tags:
                violations.append(
                    Violation("MISSING_FOLLOWUP", idx, "First coach turn did not follow up prior commitment.")
                )

        if has_q:
            questions_in_topic += 1

    # Principle III — question-to-statement ratio is phase-aware (constitution v1.2.0). The < 1.0
    # gate applies to REFLECTIVE turns (everything but the Act phase), so occasional advisory turns
    # in Act don't drag the reflective ratio down. The coach must still never stop asking entirely.
    reflective = [t for t in turns if t.get("role") == "coach" and t.get("phase") != "act"]
    if reflective and question_to_statement_ratio(reflective) < 1.0:
        violations.append(Violation("LOW_QS_RATIO", -1, "Question-to-statement ratio below 1.0."))
    else:
        coach_turns = [t for t in turns if t.get("role") == "coach"]
        if coach_turns and not any(contains_question(t.get("text", "")) for t in coach_turns):
            violations.append(Violation("LOW_QS_RATIO", -1, "No questions across the session."))

    # Principle IV — commitment count on a completed session.
    # With commitment (expect_commitment): exactly one. "Just a chat" close: exactly zero.
    if session_closed:
        commitments = sum(
            1 for t in turns if t.get("role") == "coach" and "commitment" in set(t.get("tags", []))
        )
        want = 1 if expect_commitment else 0
        if commitments != want:
            violations.append(
                Violation("COMMITMENT_COUNT", -1, f"Completed session had {commitments} commitments (want {want}).")
            )

    return violations
