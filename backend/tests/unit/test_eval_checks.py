"""Unit tests for the transcript-evaluation harness (Principles I-IV)."""

from eval.transcript_checks import (
    check_transcript,
    contains_question,
    count_suggestions,
    evaluate_turn,
    mentions_metric,
    question_to_statement_ratio,
)


def test_contains_question():
    assert contains_question("What moved your priorities forward?")
    assert contains_question("How are you?")
    assert contains_question("Could you say more")  # interrogative lead, no '?'
    assert not contains_question("You had a busy week.")


def test_mentions_metric():
    assert mentions_metric("You had 38 meetings.")
    assert mentions_metric("Your after_hours_load is high.")  # signal field name
    assert mentions_metric("That is 80% of your week.")
    assert not mentions_metric("You spent a lot of time in meetings.")


def test_count_suggestions_word_boundaries():
    assert count_suggestions("You should rest.") == 1
    assert count_suggestions("What will you try this week?") == 1
    assert count_suggestions("Tell me about your industry insight.") == 0  # not 'try'
    assert count_suggestions("You should delegate and you could decline.") == 2


def test_ratio():
    turns = [
        {"role": "coach", "text": "What matters most?"},
        {"role": "coach", "text": "You seem stretched."},
    ]
    assert question_to_statement_ratio(turns) == 1.0


# --- check_transcript scenarios ---------------------------------------------------------

def test_bare_metric_flagged():
    turns = [{"role": "coach", "text": "You had 38 meetings.", "topic_id": "t1"}]
    codes = {v.code for v in check_transcript(turns)}
    assert "BARE_METRIC" in codes
    assert "NO_QUESTION" in codes


def test_metric_with_question_is_clean_for_metric_rule():
    turns = [
        {"role": "coach", "text": "You had 38 meetings — which moved your priorities?", "topic_id": "t1"},
        {"role": "coach", "text": "And what would you protect next week?", "topic_id": "t1"},
    ]
    codes = {v.code for v in check_transcript(turns)}
    assert "BARE_METRIC" not in codes


def test_emotional_reflection_exempt_from_question_rule():
    turns = [
        {"role": "coach", "text": "That sounds really heavy.", "topic_id": "t1",
         "tags": ["emotional_reflection"]},
        {"role": "coach", "text": "What feels most pressing?", "topic_id": "t1"},
    ]
    codes = {v.code for v in check_transcript(turns)}
    assert "NO_QUESTION" not in codes


def test_multi_suggestion_flagged():
    turns = [
        {"role": "coach", "text": "What's on your mind?", "topic_id": "t1"},
        {"role": "coach", "text": "How does that sit with you?", "topic_id": "t1"},
        {"role": "coach", "text": "You should delegate and you could decline. What fits?", "topic_id": "t1"},
    ]
    codes = {v.code for v in check_transcript(turns)}
    assert "MULTI_SUGGESTION" in codes


def test_early_advice_flagged():
    turns = [
        {"role": "coach", "text": "You should just decline them. What do you think?", "topic_id": "t1"},
    ]
    codes = {v.code for v in check_transcript(turns)}
    assert "EARLY_ADVICE" in codes


def test_advice_after_two_questions_is_clean():
    turns = [
        {"role": "coach", "text": "What's draining you most?", "topic_id": "t1"},
        {"role": "coach", "text": "And how would lighter weeks feel?", "topic_id": "t1"},
        {"role": "coach", "text": "One thing you could do is protect a morning. What feels right?", "topic_id": "t1"},
    ]
    codes = {v.code for v in check_transcript(turns)}
    assert "EARLY_ADVICE" not in codes
    assert "MULTI_SUGGESTION" not in codes


def test_low_ratio_flagged():
    turns = [
        {"role": "coach", "text": "You seem busy.", "topic_id": "t1", "tags": ["emotional_reflection"]},
        {"role": "coach", "text": "It has been a lot.", "topic_id": "t1", "tags": ["emotional_reflection"]},
    ]
    codes = {v.code for v in check_transcript(turns)}
    assert "LOW_QS_RATIO" in codes


def test_commitment_count_enforced_on_closed_session():
    no_commit = [{"role": "coach", "text": "What will you do?", "topic_id": "t1"}]
    codes = {v.code for v in check_transcript(no_commit, session_closed=True)}
    assert "COMMITMENT_COUNT" in codes

    one_commit = [
        {"role": "coach", "text": "What will you do?", "topic_id": "t1"},
        {"role": "coach", "text": "Your commitment: decline one recurring meeting.", "topic_id": "t1",
         "tags": ["commitment", "session_close"]},
    ]
    codes = {v.code for v in check_transcript(one_commit, session_closed=True)}
    assert "COMMITMENT_COUNT" not in codes


def test_optional_commitment_close_expects_zero():
    # "Just a chat" close (constitution v1.1.0): no commitment is the compliant outcome.
    no_commit = [
        {"role": "coach", "text": "What feels most important right now?", "topic_id": "t1"},
        {"role": "coach", "text": "Thanks for talking it through.", "topic_id": "t1",
         "tags": ["session_close"]},
    ]
    codes = {v.code for v in check_transcript(no_commit, session_closed=True, expect_commitment=False)}
    assert "COMMITMENT_COUNT" not in codes

    # A commitment present when none was expected is itself the violation.
    one_commit = [
        {"role": "coach", "text": "What will you do?", "topic_id": "t1"},
        {"role": "coach", "text": "Your commitment: decline one meeting.", "topic_id": "t1",
         "tags": ["commitment", "session_close"]},
    ]
    codes = {v.code for v in check_transcript(one_commit, session_closed=True, expect_commitment=False)}
    assert "COMMITMENT_COUNT" in codes


def test_missing_followup_flagged():
    turns = [{"role": "coach", "text": "What's new this week?", "topic_id": "t1"}]
    codes = {v.code for v in check_transcript(turns, prior_commitment=True)}
    assert "MISSING_FOLLOWUP" in codes

    with_followup = [
        {"role": "coach", "text": "Last week you said you'd protect a morning — how did it go?",
         "topic_id": "t1", "tags": ["followup"]},
    ]
    codes = {v.code for v in check_transcript(with_followup, prior_commitment=True)}
    assert "MISSING_FOLLOWUP" not in codes


# --- phase-aware gates (constitution v1.2.0) ---------------------------------------------

def test_early_advice_phase_aware():
    # Advice while exploring is a violation, even with no prior questions tracked.
    explore = [{"role": "coach", "text": "You should delegate that.", "topic_id": "t1",
                "phase": "explore"}]
    assert "EARLY_ADVICE" in {v.code for v in check_transcript(explore)}

    # The same advice once focused/acting is permitted (co-create / advisory).
    for phase in ("focus", "act"):
        focused = [{"role": "coach", "text": "One option you could try is delegating it — how does "
                    "that sit with you?", "topic_id": "t1", "phase": phase}]
        assert "EARLY_ADVICE" not in {v.code for v in check_transcript(focused)}


def test_early_advice_fallback_without_phase():
    # No phase tag -> pre-arc rule (advice before two questions on topic) still applies.
    turns = [{"role": "coach", "text": "You should delegate.", "topic_id": "t1"}]
    assert "EARLY_ADVICE" in {v.code for v in check_transcript(turns)}


def test_ratio_relaxes_in_act_phase():
    # An advisory Act statement does not drag the reflective ratio below 1.0...
    turns = [
        {"role": "coach", "text": "What makes this hard?", "phase": "explore"},
        {"role": "coach", "text": "Which of those matters most?", "phase": "focus"},
        {"role": "coach", "text": "One option worth considering is declining it.", "phase": "act"},
    ]
    assert "LOW_QS_RATIO" not in {v.code for v in check_transcript(turns)}

    # ...but a session with no questions at all is still flagged.
    silent = [
        {"role": "coach", "text": "Delegate that task.", "phase": "act"},
        {"role": "coach", "text": "Protect your mornings.", "phase": "act"},
    ]
    assert "LOW_QS_RATIO" in {v.code for v in check_transcript(silent)}


def test_evaluate_turn_phase_aware():
    assert evaluate_turn("You should rest.", phase="explore")["early_advice"] is True
    assert evaluate_turn("You should rest.", phase="focus")["early_advice"] is False
    # Fallback (no phase) keeps the pre-arc heuristic.
    assert evaluate_turn("You should rest.", questions_since_topic_start=0)["early_advice"] is True
    assert evaluate_turn("You should rest.", questions_since_topic_start=5)["early_advice"] is False
