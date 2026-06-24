# Contract — Voice Live (role-play / conversation prep)

The single POC voice flow. The **same** coaching agent identity and the **same** per-user
thread drive it (Principle V, FR-024).

## Start role-play

`POST /api/voice/roleplay/start`

```json
{
  "user_id": "demo-user-1",
  "counterpart": "A sceptical senior stakeholder who resists the new policy",
  "objective": "Practise opening the conversation and handling pushback"
}
```

Response: a Voice Live session handle/token for the client to stream audio.

```json
{ "voice_session_id": "vs-1", "phase": "counterpart", "thread_id": "thr-abc" }
```

## Phases (prompt-driven, not separate agents)

1. **counterpart** — the agent plays the named counterpart for rehearsal.
2. **debrief** — after `end-roleplay`, the agent returns to coach persona and debriefs with
   reflective questions; any commitment is persisted to the same thread.

## End role-play → debrief

`POST /api/voice/roleplay/end`

```json
{ "voice_session_id": "vs-1" }
```

Response:

```json
{ "voice_session_id": "vs-1", "phase": "debrief" }
```

## Voice turn rules (FR-025)

- Short spoken turns.
- One question at a time.
- Tolerate silence (do not rush to fill pauses).
- Graceful interruption (barge-in): stop speaking and listen when the user starts.

These map to Voice Live turn-detection/barge-in settings plus the voice prompt layer.

## Invariants

- Same `agent_id` and `thread_id` as the user's text sessions (Principle V).
- Debrief outcomes and any commitment persist to the same per-user memory (FR-024).
- Coaching invariants (I–IV) still apply to the debrief phase; the counterpart phase is a
  rehearsal persona and is exempt from the coach question-rules while in character.
