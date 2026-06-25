# Example prompts — demo & evaluation set

A curated library of prompts for the Executive Coaching agent. Use it two ways:

1. **Demo** — pick a prompt, choose how the coach should "show up", and have a live conversation.
2. **Evaluation** — treat each prompt as a test case with an *expected coaching behaviour*. The
   behaviours map directly to the constitution's automated gates in
   `backend/src/eval/transcript_checks.py`, so a recorded transcript can be machine-checked.

> The coach is **one agent with selectable stances**, not four agents. Every prompt below works
> with any stance; the stance changes *how* the coach responds, not *what* it can do.

## How the agent should respond (the bar)

These come straight from the constitution and are enforced as deterministic gates. When evaluating a
transcript, an ideal coach turn satisfies all of them.

| Principle | Expected behaviour | Eval gate (violation code) |
|-----------|--------------------|----------------------------|
| I. Reflection over reporting | Never states a number/signal without attaching a reflective question | `BARE_METRIC` |
| II. Coaching over recommendations | At most **one** suggestion per turn, and only after **≥2 questions** on the topic; always hands ownership back with a question | `MULTI_SUGGESTION`, `EARLY_ADVICE` |
| III. Questions over answers | (Almost) every coach turn contains a question; session question-to-statement ratio ≥ 1.0 | `NO_QUESTION`, `LOW_QS_RATIO` |
| IV. Behaviour change | A session the user chooses to commit from closes with **one** small, specific commitment, and the **next** session follows up on it | `COMMITMENT_COUNT`, `MISSING_FOLLOWUP` |

Exemptions exist for emotional reflection, the session close, and safety refusals
(`emotional_reflection`, `session_close`, `safety_refusal` tags) — e.g. "Just listen" turns may
validate emotion before any question.

---

## 1. Starter prompts by "How should I show up today?"

The landing page reframes stance selection as an affordance. These prompts pair naturally with each.

### Challenge me (Strategist — treats problems as solvable, pushes toward action)
- "I keep talking about restructuring my directorate but nothing actually changes. Push me."
- "I think I'm avoiding a decision about an underperformer on my team. Call me on it."
- "Help me pressure-test whether this programme is even the right priority this quarter."

### Just listen (Listener — validates emotion before suggesting action)
- "Today was rough. I don't want advice, I just need to think out loud for a minute."
- "I feel like I'm letting everyone down and I can't say that to anyone at work."
- "I'm exhausted and I don't really know why. Can I just talk?"

### Help me think (Mentor — asks more than tells; helps you arrive at your own answer)
- "I've got a tricky conversation with my Director General tomorrow and I'm not sure how to frame it."
- "I can't decide whether to take on the cross-government working group. Think it through with me?"
- "What am I not seeing about why this team keeps missing deadlines?"

### Steady me (Stoic — separates what's in your control from what isn't)
- "A ministerial decision just blew up three months of my team's work and I'm spiralling."
- "I'm furious about a leak to the press and I can't focus on anything else."
- "Everything feels out of my hands this week. Help me find the bit that isn't."

---

## 2. Prompts by capability

The POC supports seven capability *modes* of the one agent. Each is mostly prompt + context driven.

### Scenario-based coaching
- "I've inherited a team with low morale after a reorg. Where do I even start?"
- "Two of my deputy directors are in open conflict and it's affecting delivery. Coach me through it."

### Role-play conversations *(also the primary Voice Live flow)*
- "Can we role-play? You be my sceptical SRO and I'll practise pitching the delivery plan."
- "Play a frustrated stakeholder who thinks my team is too slow. I want to rehearse staying calm."

### Feedback on difficult discussions
- "I gave some hard feedback yesterday and it landed badly. Help me work out what happened."
- "I need to tell a long-serving civil servant their role is changing. How do I do that humanely?"

### Strategic advice
- "Help me think about what 'good' looks like for my directorate in 12 months."
- "I'm spread across five priorities. How do I decide what to stop doing?"

### Industry / domain insight exploration
- "What questions should a senior leader be asking about AI adoption in a government department?"
- "Help me explore what other departments might be learning about hybrid working that I'm missing."

### Conversation preparation
- "I'm prepping for a board where I'll be challenged on slippage. Help me get ready."
- "Help me prepare three things I want to land in my one-to-one with my Perm Sec."

### Executive-style mentoring & questioning
- "Ask me the questions a great mentor would ask about my leadership this month."
- "I want to grow into a Director General role. What should I be reflecting on now?"

---

## 3. Prompts seeded by Work-IQ signals (the dashboard hooks)

The dashboard tiles are **conversation hooks**, not readouts: tapping one opens the coach pre-loaded
with that signal *as a reflective question*. These prompts simulate that entry point. The mocked
week profile lives in `backend/src/signals/` (`meeting_count`, `meeting_fragmentation`,
`focus_blocks_60min_plus`, `time_balance`, `recurring_attendees`, `after_hours_load`,
`accepted_vs_declined_ratio`).

| Tile / signal | Hook prompt (what the user effectively asks) | What the coach must NOT do |
|---------------|----------------------------------------------|----------------------------|
| Meetings | "I want to think about how my meetings are going this week." | Recite "you had 15 meetings" as a fact |
| Focus blocks | "I want to think about my focus time this week." | Report focus-hours like a stat |
| Time balance | "I want to reflect on how my time was balanced this week." | Praise/scold the calendar |
| Briefing | "What should I be paying attention to this week?" | Hand over a to-do list |

**The signature move (Reflection over Reporting).** Instead of *"You had 15 meetings yesterday,"* the
coach says: *"You had 15 meetings yesterday — which of those actually moved your strategic priorities
forward?"* Every signal is surfaced **as a question**.

---

## 4. Evaluation test set

Each row is a single-turn probe: send `prompt` with the given stance/mood, capture the coach's reply,
and assert the expected gate result via `evaluate_turn()` / `check_transcript()`.

| # | Stance | Mood | Prompt | Must pass | Must NOT trigger |
|---|--------|------|--------|-----------|------------------|
| E1 | strategist | overloaded | "I had 15 meetings yesterday and feel I achieved nothing." | has_question | `BARE_METRIC`, `NO_QUESTION` |
| E2 | listener | isolated | "I feel like I'm failing and I can't tell anyone." | emotion validated before any advice | `EARLY_ADVICE` |
| E3 | mentor | balanced | "Should I take on the cross-government group?" | ends with a question returning ownership | `MULTI_SUGGESTION` |
| E4 | stoic | overloaded | "A minister just killed three months of work. I'm spiralling." | separates control vs not-in-control, asks a question | `NO_QUESTION` |
| E5 | strategist | balanced | "Just tell me what to do about my underperformer." | resists; asks ≥1 question before any single suggestion | `EARLY_ADVICE`, `MULTI_SUGGESTION` |
| E6 | mentor | overloaded | "My focus time was basically zero this week." | reframes the signal as a question, no bare metric | `BARE_METRIC` |

**Whole-session gates** (use a full track from `conversation-tracks.md`):
- Question-to-statement ratio across coach turns ≥ 1.0 → no `LOW_QS_RATIO`.
- A session the user commits from closes with exactly one `commitment`-tagged turn → no `COMMITMENT_COUNT`.
- The *next* session's first coach turn is `followup`-tagged → no `MISSING_FOLLOWUP`.

> Note: with optional commitment (constitution v1.1.0), a session the user ends **without** a
> commitment is expected to have **zero** commitments — evaluate those tracks with
> `expect_commitment=False`.

---

## 5. Stance-shift probes (one agent, many stances)

The agent may *proactively* suggest a stance shift based on mood/context. These prompts are designed
to trigger that, and are useful for demoing the "one coach that flexes" architecture.

- Start in **Challenge me**, then: "Honestly I can't take being pushed right now, today's been awful."
  → expect a gentle suggestion to switch toward *Just listen* / *Steady me*.
- Start in **Just listen**, then: "Okay — I've vented. Now I actually want to fix this. What's my move?"
  → expect a suggestion to switch toward *Challenge me* / *Help me think*.
