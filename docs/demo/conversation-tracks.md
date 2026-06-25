# Conversation tracks — scripted demo journeys

Five end-to-end conversations you can run live (text or voice) to show the coach's range. Each track
lists the **setup** (stance + mood + any Work-IQ hook), the **turn-by-turn script**, and **coaching
notes** explaining the move being demonstrated. The coach lines are *illustrative of the target
behaviour* — the live model will phrase things its own way, but should hit the same beats and gates.

Legend for coach-turn tags (used by `backend/src/eval/transcript_checks.py`):
`commitment` · `followup` · `emotional_reflection` · `session_close`.

---

## Track 1 — "Reflection over reporting" (the signature move)

**Setup:** Challenge me (strategist) · Overloaded · opened from the **Meetings** dashboard tile.

1. **User:** I clicked through from my week — apparently I had 15 meetings yesterday.
2. **Coach:** Fifteen in a day is a lot to carry. Which of those actually moved your strategic
   priorities forward? *(reflection, not report)*
3. **User:** Honestly? Maybe three. The rest were status updates I felt I should be in.
4. **Coach:** What makes it hard to *not* be in the room for those status updates?
5. **User:** I worry I'll miss something, or the team will think I've checked out.
6. **Coach:** If you trusted the team to flag what matters, what would you do with the hours you'd get
   back? *(one question, ownership stays with the user)*
7. **User:** Probably the directorate strategy I keep deferring.
8. **Coach (`commitment`):** Then here's a small one to hold: pick **one** recurring status meeting
   this week and decline it, protecting that hour for the strategy. Want to name which one before we
   stop? *(at most one suggestion, after several questions, closes with a question)*
9. **User:** The Thursday delivery sync. I'll send my deputy instead.
10. **Coach (`session_close`):** Good. I'll check how reclaiming that hour went next time.

**Gates demonstrated:** no `BARE_METRIC` (the 15 always carries a question), high Q:S ratio,
single `EARLY_ADVICE`-safe suggestion late in the topic, exactly one `commitment`, clean close.

---

## Track 2 — "Just listen" then earned action

**Setup:** Just listen (listener) · Isolated.

1. **User:** Today was awful. I don't want to be fixed, I just need to say it out loud.
2. **Coach (`emotional_reflection`):** I'm here — say it. That sounds genuinely heavy.
3. **User:** I feel like I'm letting my team down and I can't admit that to anyone.
4. **Coach (`emotional_reflection`):** Carrying that alone sounds exhausting. What's the heaviest part
   of it right now?
5. **User:** That they'll find out I don't have a plan.
6. **Coach:** When you picture them finding out, what are you most afraid they'd think?
7. **User:** That I'm not up to the job. … Okay. I've said it. I think I actually want to do something
   about it now.
8. **Coach:** That's a real shift. Would it help to switch from me just listening to helping you think
   it through? *(proactive stance-shift suggestion)*
9. **User:** Yes. Let's do that.
10. **Coach:** Then what's one thing that, if you had a plan for it, would make you feel less exposed?
11. **User:** A clear story for the board on where delivery actually stands.
12. **Coach (`commitment`):** Hold this: draft a three-line, honest delivery status for yourself before
    Friday — just for you, not the board yet. Shall we leave it there for today?

**Gates demonstrated:** early turns are `emotional_reflection`-exempt (validate before questioning),
then the agent *earns* the move to action and suggests a stance shift; one `commitment` on close.

---

## Track 3 — Voice Live role-play → debrief (conversation preparation)

**Setup:** Help me think (mentor) · Balanced · **Voice** ("Practice out loud"). Counterpart: a
sceptical SRO. This is the primary Voice Live flow: the agent plays the counterpart, then drops back
into coach.

*Phase 1 — counterpart (the agent is NOT the coach here):*
1. **User (spoken):** I want to rehearse pitching my delivery plan to a sceptical senior responsible
   owner.
2. **Coach-as-SRO:** Go on then — you've got two minutes. Why should I believe this plan lands when
   the last one slipped?
3. **User:** Because we've cut scope to the three outcomes that matter and de-risked the dependency on
   the shared platform.
4. **Coach-as-SRO:** "De-risked" how? That platform team has missed every date this year.
5. **User:** Fair — we've built a fallback that doesn't depend on them for the first release.
6. **User:** Okay, I want to stop the role-play now.

*Phase 2 — debrief (the agent returns to coach):*
7. **Coach (`session_close` optional):** Nicely held under pressure. What felt strongest about how you
   handled the platform challenge?
8. **User:** I stayed calm and had the fallback ready.
9. **Coach:** What would you want to do differently if they pushed harder on cost?
10. **User:** Have a one-line cost answer ready.
11. **Coach (`commitment`):** Then commit to one thing: write that single cost sentence before the real
    meeting. Want to end there?

**Voice prompt rules demonstrated:** short turns, one question at a time, tolerate silence, graceful
interruption (barge-in). The coaching policy and Work-IQ grounding are identical to text — only the
transport differs.

---

## Track 4 — "Steady me" under a shock (control vs not-in-control)

**Setup:** Steady me (stoic) · Overloaded.

1. **User:** A ministerial decision just wiped out three months of my team's work. I'm spiralling.
2. **Coach (`emotional_reflection`):** That's a real blow after that much effort. Of everything you're
   feeling, what's loudest right now?
3. **User:** Anger. And that it was completely outside my control.
4. **Coach:** Let's separate those. What part of this genuinely sits outside your control?
5. **User:** The decision itself. I couldn't have changed it.
6. **Coach:** And what's the part that *is* still yours to shape — how the team hears it, maybe?
7. **User:** Yeah. How I tell them matters a lot.
8. **Coach:** What would you want them to take from how you show up tomorrow?
9. **User:** That the work wasn't wasted and I've got their backs.
10. **Coach (`commitment`):** Then hold one thing: open tomorrow's stand-up by naming the loss honestly
    *and* one thing the team learned that still counts. Shall we stop there?

**Gates demonstrated:** stoic dichotomy-of-control move, emotion validated first, ends on a single
concrete commitment the user owns.

---

## Track 5 — Returning session (follow-up + behaviour change over time)

**Setup:** Help me think (mentor) · Balanced. This is the user's **next** session after Track 1, to
demonstrate persistent memory and the follow-up obligation.

1. **Coach (`followup`):** Last time you committed to declining the Thursday delivery sync and
   protecting that hour for the strategy. How did it go?
2. **User:** I did it once. Then I caved the second week.
3. **Coach:** What pulled you back in the second week?
4. **User:** A risk got raised and I felt I had to be there.
5. **Coach:** How would you know, in advance, whether a sync genuinely needs *you* versus your deputy?
6. **User:** If it's a decision only I can make. Otherwise it doesn't.
7. **Coach (`commitment`):** Then refine the commitment: send your deputy unless the agenda names a
   decision only you can take. Want to leave it there and review again next week?

**Gates demonstrated:** first coach turn is `followup`-tagged (no `MISSING_FOLLOWUP`), progress is
framed as behaviour change (not throughput), and the commitment is *refined* rather than reset —
showing the memory loop that makes this a coach, not a chatbot.

---

## Running a track as an evaluation

1. Drive the conversation through the API (`/api/coach/turn`) or the UI, recording each turn as
   `{"role", "text", "topic_id", "tags"}`.
2. Pass the recorded transcript to `check_transcript(turns, session_closed=..., prior_commitment=...)`.
3. A compliant track returns an **empty** list of violations.

Tracks 1, 4 and 5 close **with** a commitment (`session_closed=True`, expect one `commitment`).
A "just a chat" variant (end without committing) should be evaluated with the expectation of **zero**
commitments (constitution v1.1.0 — committing is the user's choice).
