# Contract — WorkIQProvider (the swap boundary)

The single seam through which all workplace signals are read. The mock reads a fixture; a real
Work-IQ connector is a drop-in replacement (SC-006). No other component reads signals directly
(FR-017).

## Interface

```python
class WorkIQProvider(Protocol):
    def get_week_profile(self, user_id: str) -> WeekProfile | None:
        """Return the user's week profile, or None if unavailable."""
```

## WeekProfile shape (FR-018)

| Field | Type | Constraint |
|-------|------|------------|
| meeting_count | int | >= 0 |
| meeting_fragmentation | float | 0.0–1.0 |
| focus_blocks_60min_plus | int | >= 0 |
| time_balance | dict[str, float] | values 0.0–1.0, sum ≈ 1.0 |
| recurring_attendees | list[str] | may be empty |
| after_hours_load | float | 0.0–1.0 |
| accepted_vs_declined_ratio | float | 0.0–1.0 |

## Behaviour

- **MockWorkIQProvider** loads `backend/src/signals/fixtures/week_profile.json`.
- Returning `None` MUST be valid; the agent degrades gracefully and coaches without signals
  (FR-020).
- The provider MUST NOT be bypassed; swapping the implementation MUST require no agent/UI
  changes (SC-006).

## Contract tests

- Mock returns a `WeekProfile` containing all required fields with valid ranges.
- `time_balance` values sum to ≈ 1.0 (±0.01).
- An alternative provider implementing the same Protocol is accepted with no caller changes.
- `None` path: agent layer builds a valid prompt with no signal context.
