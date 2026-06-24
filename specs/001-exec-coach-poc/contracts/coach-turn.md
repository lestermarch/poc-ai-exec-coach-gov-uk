# Contract — Coach Turn

Send a user message to the **one** coaching agent and receive a coach reply. Same contract for
text and (transcribed) voice.

## Request

`POST /api/coach/turn`

```json
{
  "user_id": "demo-user-1",
  "session_id": "sess-123",
  "stance": "strategist",          // stoic | listener | strategist | mentor
  "mood": "overloaded",            // overloaded | balanced | isolated
  "message": "I'm drowning in meetings.",
  "opened_hook": "meetings"         // optional: meetings | focus_blocks | time_balance | briefing
}
```

## Response

```json
{
  "session_id": "sess-123",
  "stance": "strategist",
  "reply": "…reflective coach turn ending in a question…",
  "tags": [],                       // emotional_reflection | session_close | safety_refusal | commitment | followup
  "suggested_stance_shift": null,   // e.g. "listener" if distress detected
  "quality": { "has_question": true, "metric_mentioned": false, "suggestion_count": 0 }
}
```

## Invariants (checked by the eval harness)

- If `quality.metric_mentioned` is true, `quality.has_question` MUST be true (Principle I).
- `quality.suggestion_count` <= 1, and 0 unless ≥2 questions have been asked since the current
  topic began (Principle II).
- For non-exempt replies (`tags` without an exemption), `quality.has_question` MUST be true
  (Principle III).
- A `suggested_stance_shift` MUST NOT change `session_id`/thread — only the next turn's stance
  layer (Principle V, FR-010).

## Behaviour

- The agent reasons from the user's `WeekProfile` (via the provider) and `opened_hook` context.
- Stance/mood compose the system prompt per `research.md` R3; the base coaching rules are
  invariant across stances.
