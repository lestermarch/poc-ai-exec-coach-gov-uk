# Feature Specification: Coaching Agent — Definition, Tooling & Live Interfaces (POC)

**Feature Branch**: `003-coaching-agent`

**Created**: 2026-06-24

**Status**: Draft

**Input**: User description: "Define and deploy the single coaching agent to Foundry Agent Service: gpt-4o model, base coaching instructions with stance modulation, a Work-IQ function tool backed by the mock provider, per-user conversation threads for memory, live text chat, and a Voice Live spoken role-play interface"

## Overview

Realise the single coaching agent (behaviour defined in feature `001`) as a **live agent on the
Azure AI Foundry platform** (provisioned in feature `002`). This feature delivers: the deployed
agent definition (model + base coaching instructions), the **Work-IQ tool** the agent calls for a
user's week signals (mocked for the POC, behind the existing provider boundary), **per-user
memory** via persistent conversation threads, the **live text chat** path, and a **Voice Live**
spoken role-play / conversation-prep interface. The offline mode (feature `001`) must keep working
unchanged.

This feature completes the runtime that `002`'s US3 began. Boundaries:
- **001** = product behaviour, coaching principles, offline-capable design.
- **002** = Foundry platform (IaC), identity, RBAC, model deployments.
- **003** = the live agent: definition, tool, memory threads, chat + voice interfaces.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A deployed agent that coaches from my week, live (Priority: P1)

The single coaching agent is deployed to Foundry with the gpt-4o model and base coaching
instructions. When a user talks to it, it calls the Work-IQ tool to ground itself in their week
signals and reflects them back as questions — live, not offline-mocked.

**Why this priority**: This is the headline of the feature — a real, deployed agent that coaches.
Without it nothing else here matters.

**Independent Test**: Deploy the agent; send a coaching message for a demo user; confirm the
agent invokes the Work-IQ tool, receives the mocked week profile, and replies with a reflective,
question-led turn (no bare metrics).

**Acceptance Scenarios**:

1. **Given** the agent is deployed, **When** a user sends a coaching message, **Then** the agent
   calls the Work-IQ tool and grounds its reply in the returned week signals.
2. **Given** a reply that references a signal, **When** it is inspected, **Then** the signal is
   subordinated to a reflective question (consistent with `001` Principle I).
3. **Given** the agent runs against Foundry, **When** authentication occurs, **Then** it uses the
   managed identity (no keys).

---

### User Story 2 - The agent remembers me across the conversation (Priority: P1)

Each user has a persistent conversation thread, so the agent remembers earlier turns within and
across sessions, and can follow up on a prior commitment.

**Why this priority**: Persistent memory is core to coaching (`001` Principle IV) and is what makes
this an agent rather than a stateless chatbot.

**Independent Test**: Send two turns in one conversation; confirm the second reply reflects the
first. End a session capturing a commitment; start a new session for the same user; confirm the
opening turn follows up the commitment.

**Acceptance Scenarios**:

1. **Given** a user's conversation, **When** they send a second turn, **Then** the agent's reply
   reflects context from the first turn (shared thread).
2. **Given** the same user returns, **When** a new session starts, **Then** the same per-user
   thread is reused and a prior commitment is followed up.
3. **Given** two different users, **When** each talks to the agent, **Then** their threads and
   memory are isolated.

---

### User Story 3 - Work-IQ as a swappable tool (Priority: P1)

The agent obtains week signals through a **Work-IQ tool** whose implementation is the existing
mock provider. Swapping in a real Work-IQ connector later must not change the agent or the
interfaces.

**Why this priority**: Tenant/data restrictions mean Work-IQ is mocked now; the tool boundary is
what makes the demo honest and future-proof (`001` Principle VI).

**Independent Test**: Confirm the agent's tool call routes through the provider boundary to the
mock fixture; replace the provider with an alternative implementation and confirm no agent/
interface code changes are needed.

**Acceptance Scenarios**:

1. **Given** the agent calls the Work-IQ tool, **When** the tool executes, **Then** it returns the
   mocked week profile via the existing provider interface.
2. **Given** an alternative provider implementation, **When** it is substituted, **Then** the
   agent and interfaces are unchanged.
3. **Given** the provider returns no data, **When** the agent runs, **Then** it coaches gracefully
   without inventing metrics.

---

### User Story 4 - Rehearse out loud (Voice Live) (Priority: P2)

A user starts a spoken session and rehearses a difficult conversation: the agent voices a
counterpart, then debriefs as coach — with short turns, one question at a time, tolerating silence
and graceful interruption.

**Why this priority**: The flagship added modality. High demo value; the text path (US1–US3) is the
MVP and stands alone.

**Independent Test**: Start the voice interface; confirm a spoken session is established with the
coaching instructions and the role-play→debrief behaviour; confirm short single-question turns and
barge-in handling.

**Acceptance Scenarios**:

1. **Given** the voice interface, **When** a session starts, **Then** it connects using the managed
   identity and the coaching voice instructions.
2. **Given** the role-play ends, **When** the agent debriefs, **Then** it returns to coach persona
   with reflective questions.
3. **Given** the user interrupts, **When** they speak, **Then** the agent yields gracefully (barge-
   in) and asks one question at a time.

---

### User Story 5 - One agent, stances preserved live (Priority: P1)

The deployed agent is a single agent; stance and mood modulate its behaviour per turn (delivered as
per-turn context), never by deploying separate agents.

**Why this priority**: The locked architecture (`001` Principle V) must survive the move to a live,
deployed agent.

**Independent Test**: Send turns with different selected stances; confirm the style changes while
the same deployed agent and the same per-user thread are used.

**Acceptance Scenarios**:

1. **Given** a selected stance and mood, **When** a turn runs, **Then** the agent adapts its style
   accordingly within the same deployed agent.
2. **Given** a stance change mid-conversation, **When** the next turn runs, **Then** the thread and
   memory are unbroken.

---

### Edge Cases

- **Tool failure / no signals**: the agent coaches without inventing metrics (graceful degrade).
- **Foundry unavailable / not configured**: the app falls back to the offline mode (`001`) with no
  errors.
- **Run timeout**: tool outputs must be returned within the platform's run window; long tool work
  must not strand a turn.
- **Voice interruption mid-sentence**: the agent stops and listens.
- **Identity lacks the data-plane role**: a clear auth error is surfaced (no silent key fallback).
- **Per-user isolation**: one user's thread/commitments never surface to another.

## Requirements *(mandatory)*

### Functional Requirements

**Agent definition & deployment**

- **FR-001**: The system MUST define the single coaching agent with the gpt-4o model and base
  coaching instructions encoding the `001` optimisation principles.
- **FR-002**: The agent definition MUST be deployable to Foundry repeatably (re-running creates or
  updates a versioned definition), via code (not manual portal steps).
- **FR-003**: There MUST be exactly one agent identity; stance/mood are per-turn modulation, never
  separate agents (`001` Principle V).

**Work-IQ tool**

- **FR-004**: The agent MUST obtain week signals through a Work-IQ **tool** whose implementation is
  the existing `WorkIQProvider` (mock for the POC).
- **FR-005**: The tool boundary MUST be swappable for a real Work-IQ connector with no change to the
  agent definition or the interfaces.
- **FR-006**: The agent MUST coach gracefully when the tool returns no data.

**Memory / threads**

- **FR-007**: The system MUST maintain one persistent conversation thread per user for memory,
  reused across turns and sessions.
- **FR-008**: A session close MUST capture exactly one commitment, and the next session MUST follow
  it up (`001` Principle IV).
- **FR-009**: Per-user memory MUST be isolated across users.

**Interfaces**

- **FR-010**: The system MUST provide a live text chat path that uses the deployed agent, the tool,
  and the per-user thread.
- **FR-011**: The system MUST provide a Voice Live spoken interface for the role-play /
  conversation-prep flow, using the coaching instructions and the voice turn rules (short turns, one
  question, tolerate silence, graceful interruption).
- **FR-012**: All Foundry/Voice access MUST authenticate via managed identity; no keys in code,
  config, outputs, or the repo.

**Compatibility**

- **FR-013**: When Foundry is not configured, the app MUST fall back to the offline mode (`001`)
  with no behaviour change and all `001`/`002` offline tests still passing.
- **FR-014**: Importing the live-agent wiring MUST NOT require the Foundry/Voice SDKs or a live
  environment to be present (lazy import), so the offline test suite still runs.

### Key Entities *(include if feature involves data)*

- **Agent Definition**: model + base coaching instructions + the Work-IQ tool schema; one,
  versioned, deployed to Foundry.
- **Work-IQ Tool**: a function the agent calls; implemented by `WorkIQProvider` (mock now).
- **Conversation Thread**: per-user persistent memory handle.
- **Commitment**: one small, user-owned action captured at session close; followed up next session.
- **Voice Session**: a spoken role-play/debrief session with the coaching instructions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The agent deploys to Foundry from code, repeatably, with no manual portal steps.
- **SC-002**: A live coaching turn invokes the Work-IQ tool and returns a reflective, question-led
  reply with no bare-metric statements.
- **SC-003**: A second turn in a conversation demonstrably uses memory from the first; a returning
  user's session follows up the prior commitment.
- **SC-004**: Substituting the Work-IQ provider implementation requires no change to the agent
  definition or interfaces.
- **SC-005**: The Voice Live interface establishes a spoken session with the coaching instructions
  and role-play→debrief behaviour.
- **SC-006**: With Foundry unconfigured, all `001`/`002` offline tests still pass.
- **SC-007**: No keys appear anywhere; all access is via managed identity.

## Assumptions

- The Foundry platform from `002` (account, project, gpt-4o, identity, roles) is deployed and the
  running identity holds the Foundry data-plane role.
- For local verification, a developer may temporarily hold the same data-plane role on the account.
- Per-user memory holds only synthetic/demo content; a reset path exists (from `001`).
- Voice Live is the managed speech-to-speech service; full audio is exercised via a client with a
  microphone, while automated checks cover session establishment and configuration.
- Stance/mood modulation is delivered to the single deployed agent as per-turn context, preserving
  one-agent architecture.
