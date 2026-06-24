"""Integration test: a full demo transcript satisfies the constitutional gates.

Proves SC-001, SC-002, SC-003, SC-004 (and the commitment/follow-up loop) on a single
end-to-end conversation that opens with a follow-up and closes with one commitment.
"""

from eval.transcript_checks import check_transcript, question_to_statement_ratio

DEMO_TRANSCRIPT = [
    # Session opens by following up the prior commitment (Principle IV).
    {"role": "coach",
     "text": "Last time you committed to protecting a focus morning — how did that go?",
     "topic_id": "followup", "tags": ["followup"]},
    {"role": "user", "text": "Honestly, it slipped. Meetings took over again.", "topic_id": "followup"},
    # Reflection over reporting: a metric, always tied to a question (Principle I).
    {"role": "coach",
     "text": "You had 38 meetings last week — which of those actually moved your priorities forward?",
     "topic_id": "meetings"},
    {"role": "user", "text": "Maybe a third of them, if I'm honest.", "topic_id": "meetings"},
    {"role": "coach",
     "text": "If two-thirds didn't move things, what makes them hard to step back from?",
     "topic_id": "meetings"},
    {"role": "user", "text": "I worry people expect me there.", "topic_id": "meetings"},
    # Advice only after two questions, single suggestion, closes with ownership (Principle II).
    {"role": "coach",
     "text": "One thing you could do is decline a single recurring meeting as a test. What feels doable?",
     "topic_id": "meetings"},
    {"role": "user", "text": "I could drop the Friday sync.", "topic_id": "meetings"},
    # Close with exactly one commitment (Principle IV); exempt from the question rule.
    {"role": "coach",
     "text": "Your commitment: decline the Friday sync this week and protect that hour for focus.",
     "topic_id": "meetings", "tags": ["commitment", "session_close"]},
]


def test_demo_transcript_has_no_violations():
    violations = check_transcript(DEMO_TRANSCRIPT, session_closed=True, prior_commitment=True)
    assert violations == [], f"unexpected violations: {violations}"


def test_demo_transcript_ratio_at_least_one():
    assert question_to_statement_ratio(DEMO_TRANSCRIPT) >= 1.0
