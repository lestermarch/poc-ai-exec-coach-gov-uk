# Contract — Session lifecycle & memory

Bounds a coaching interaction and manages per-user durable memory.

## Start session

`POST /api/session/start`

```json
{ "user_id": "demo-user-1", "stance": "mentor", "mood": "balanced", "modality": "text" }
```

Response:

```json
{
  "session_id": "sess-123",
  "thread_id": "thr-abc",            // same thread reused across sessions (FR-013)
  "followup": {                       // present iff a prior standing commitment exists (FR-015)
    "commitment_id": "cmt-9",
    "text": "Block two 60-min focus slots before Wednesday."
  }
}
```

On start, if a standing commitment exists, the **first coach turn MUST follow it up** before
new topics (eval `followup`).

## End session (capture commitment)

`POST /api/session/end`

```json
{ "session_id": "sess-123" }
```

Response:

```json
{
  "session_id": "sess-123",
  "state": "closed",
  "closed_reason": "user_end",       // user_end | coach_wrapup
  "commitment": {                      // exactly one (FR-014)
    "commitment_id": "cmt-10",
    "text": "Decline one recurring meeting this week and protect that hour."
  }
}
```

Exactly **one** small, specific, user-owned commitment is captured and persisted to the user's
memory as the new standing commitment.

## Reset memory (demo hygiene)

`POST /api/session/reset`

```json
{ "user_id": "demo-user-1" }
```

Deletes/replaces the user's thread and clears the local mapping and standing commitment
(FR-016a, Principle VII). MUST only ever affect the named user (FR-016).

## Invariants

- All sessions for a user share one `thread_id` (Principle V, FR-013).
- Commitments are per-user and never visible to other users (FR-016).
- Abandoned sessions (no explicit end) do not capture commitments (Constitution IV).
