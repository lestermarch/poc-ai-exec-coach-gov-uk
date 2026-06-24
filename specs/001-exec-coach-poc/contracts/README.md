# Contracts — Executive Coaching Agent (POC)

Interface contracts for the POC. These are platform-agnostic descriptions (the swap boundary
and the BFF surface), not framework-specific schemas. Files in this directory:

- `workiq-provider.md` — the Work-IQ signal boundary (the swappable seam).
- `coach-turn.md` — sending a message to the one coaching agent and the invariants on replies.
- `session.md` — start / end-session (commitment) / reset-memory.
- `voice-live.md` — the one role-play / conversation-prep voice flow.

**Cross-cutting invariants** (enforced by prompt + the transcript-eval harness) apply to every
coach reply:

- I. No bare metric — any metric is subordinated to a reflective question.
- II. ≤1 suggestion/turn; none before ≥2 questions since the current topic began; info/options
  close with an ownership-returning question.
- III. 100% of non-exempt coach turns contain a question; session Q:S ratio ≥ 1.0.
- IV. Completed sessions capture exactly one commitment; next session follows up.
- V. One agent identity across text and voice; one thread per user.
