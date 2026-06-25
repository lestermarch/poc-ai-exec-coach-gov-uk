// Thin wrapper around the FastAPI backend (feature 003). This is the ONLY place that calls the
// BFF. The frontend holds no keys and never calls Foundry directly.
import { config } from '../config.js';

async function call(path, { method = 'GET', body, query } = {}) {
  let url = `${config.apiBaseUrl}${path}`;
  if (query) {
    const qs = new URLSearchParams(query).toString();
    url += `?${qs}`;
  }
  const res = await fetch(url, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    const text = await res.text().catch(() => '');
    const err = new Error(`Backend ${method} ${path} failed: ${res.status} ${text}`);
    err.status = res.status;
    throw err;
  }
  return res.json();
}

export const api = {
  startSession: (userId, stance, mood) =>
    call('/api/session/start', { method: 'POST', body: { user_id: userId, stance, mood } }),

  coachTurn: ({ userId, sessionId, stance, mood, message, openedHook }) =>
    call('/api/coach/turn', {
      method: 'POST',
      body: {
        user_id: userId,
        session_id: sessionId,
        stance,
        mood,
        message,
        opened_hook: openedHook || null,
      },
    }),

  endSession: ({ userId, sessionId, stance, mood, captureCommitment = true }) =>
    call('/api/session/end', {
      method: 'POST',
      body: {
        user_id: userId,
        session_id: sessionId,
        stance,
        mood,
        capture_commitment: captureCommitment,
      },
    }),

  resetSession: (userId) =>
    call('/api/session/reset', { method: 'POST', body: { user_id: userId } }),

  listSessions: () => call('/api/sessions'),

  getSession: (sessionId) => call(`/api/sessions/${encodeURIComponent(sessionId)}`),

  getSessionThemes: (sessionId) =>
    call(`/api/sessions/${encodeURIComponent(sessionId)}/themes`),

  listActions: () => call('/api/actions'),

  markActionDone: (actionId) =>
    call(`/api/actions/${encodeURIComponent(actionId)}/done`, { method: 'POST' }),

  weekProfile: (userId) =>
    call('/api/signals/week-profile', { query: { user_id: userId } }),

  // Returns the Voice Live session plan. The system instructions stay server-side; only what the
  // browser needs to open the WebSocket is forwarded by the voice route.
  voicePlan: ({ userId, stance, mood, counterpart, objective }) =>
    call('/api/voice/roleplay/plan', {
      method: 'POST',
      body: { user_id: userId, stance, mood, counterpart, objective },
    }),
};
