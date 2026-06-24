# Phase 1 Data Model — Executive Coaching Agent (POC)

**Feature**: `001-exec-coach-poc` | **Date**: 2026-06-24

Conceptual data model derived from the spec's Key Entities. The POC favours simple in-memory /
thin-store representations; this model defines shape, validation, and relationships, not a
production schema.

---

## Entity overview

```mermaid
erDiagram
    USER ||--|| COACHING_MEMORY : has
    COACHING_MEMORY ||--o| COMMITMENT : "standing"
    COACHING_MEMORY ||--o{ STANCE_EVENT : "history"
    USER ||--o{ SESSION : runs
    SESSION ||--o{ TURN : contains
    SESSION ||--o| COMMITMENT : "closes-with"
    USER ||--|| WEEK_PROFILE : "context (mock)"
    WEEK_PROFILE ||--o{ CONVERSATION_HOOK : "surfaces"
    COACH_AGENT ||--o{ SESSION : drives
```

> **COACH_AGENT is a singleton**: there is exactly one agent configuration for the whole
> product. Stance, mood, capability, and modality are *inputs* to it, never separate agents.

---

## Entities

### CoachAgent (singleton)
The single coaching agent persona/config.

| Field | Type | Notes |
|-------|------|-------|
| agent_id | string | One value for the product; asserted singleton in code |
| base_prompt | string | Encodes the four optimisation principles as hard rules |
| capabilities | string[] | scenario, role-play, feedback, strategic, insight, prep, mentoring |

**Rules**: MUST be one instance (Principle V). Text and voice use the same `agent_id`.

### Stance (enumeration + prompt fragment)
A coaching *move*, not an agent.

| Value | Move | UX affordance |
|-------|------|---------------|
| stoic | separate control from non-control | "Steady me" |
| listener | validate emotion before action | "Just listen" |
| strategist | treat problems as solvable; push to action | "Challenge me" |
| mentor | ask more than tell | "Help me think" |

**Rules**: changing stance MUST NOT change agent or thread (FR-009/FR-010).

### Mood (enumeration)
From the week check-in; modulates stance.

| Value | Effect (summary) |
|-------|------------------|
| overloaded | steadier, fewer asks, protect focus |
| balanced | neutral baseline |
| isolated | more connection-oriented questions |

### User
The senior civil servant (synthetic for the POC).

| Field | Type | Notes |
|-------|------|-------|
| user_id | string | Demo/synthetic identity |
| display_name | string | Optional |

**Rules**: per-user data isolation (FR-016).

### CoachingMemory / Thread
Durable per-user coaching state.

| Field | Type | Notes |
|-------|------|-------|
| user_id | string | FK → User (1:1) |
| thread_id | string | Foundry Agent Service thread |
| standing_commitment | Commitment? | The open commitment to follow up next session |
| stance_history | StanceEvent[] | Audit of stance changes |

**Rules**: one per user; holds only synthetic/demo content; supports a reset/clear operation
(FR-013, FR-016, FR-016a, Principle VII).

### Commitment
One small, specific, user-owned action.

| Field | Type | Notes |
|-------|------|-------|
| commitment_id | string | |
| user_id | string | FK → User |
| text | string | Small + specific; user-owned phrasing |
| created_session_id | string | Session that captured it |
| status | enum | open \| followed_up |

**Rules**: exactly one captured per **completed** session (FR-014); followed up at the start
of the next session (FR-015).

### Session
A bounded coaching interaction with an explicit close.

| Field | Type | Notes |
|-------|------|-------|
| session_id | string | |
| user_id | string | FK → User |
| stance | Stance | Active stance (may change mid-session) |
| mood | Mood | From week check-in |
| modality | enum | text \| voice |
| opened_hook | ConversationHook? | If launched from a tile |
| state | enum | active \| closed |
| closed_reason | enum? | user_end \| coach_wrapup |

**Rules**: a commitment is only required when `state = closed` via an explicit close
(user_end or coach_wrapup); abandoned sessions are exempt (Constitution IV).

### Turn
One message in a session (used by the eval harness).

| Field | Type | Notes |
|-------|------|-------|
| turn_index | int | Order within session |
| role | enum | user \| coach |
| text | string | |
| topic_id | string | For advice-gating "current topic" scope |
| tags | string[] | emotional_reflection \| session_close \| safety_refusal \| commitment \| followup |

**Rules**: drives Principles I–IV checks; `tags` mark exemptions and special turns.

### WeekProfile (Work-IQ signal)
Structured weekly signal context (mocked).

| Field | Type | Notes |
|-------|------|-------|
| meeting_count | int | |
| meeting_fragmentation | float (0–1) | |
| focus_blocks_60min_plus | int | |
| time_balance | object | e.g. {meetings, focus, admin} fractions summing ~1 |
| recurring_attendees | string[] | |
| after_hours_load | float (0–1) | |
| accepted_vs_declined_ratio | float (0–1) | |

**Rules**: obtained only via the provider boundary; may be `null` (agent degrades gracefully,
FR-020). At least the fields above MUST be present in the mock (FR-018).

### ConversationHook (Tile)
A dashboard entry point that opens the coach pre-loaded with a signal.

| Field | Type | Notes |
|-------|------|-------|
| key | enum | meetings \| focus_blocks \| time_balance \| briefing |
| source | string | Derived from WeekProfile (briefing too — not a report) |
| opening_question | string | Reflective question used when opened |

**Rules**: a hook, never a static readout; "briefing" is a hook derived from the same profile
(FR-022).

---

## Validation rules (cross-entity)

- A `Commitment` cannot exist without a closing `Session` (FR-014).
- `CoachingMemory.standing_commitment`, if present, MUST be referenced by the first coach turn
  of the next session (FR-015 / eval `followup`).
- `WeekProfile` access MUST go through `WorkIQProvider` (FR-017); no direct fixture reads
  elsewhere.
- All sessions for a user share one `thread_id` (FR-013, Principle V).
