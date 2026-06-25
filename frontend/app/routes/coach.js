import { Router } from 'express';
import { api } from '../middleware/api-client.js';
import { config } from '../config.js';

const router = Router();

// Map a dashboard hook key to a reflective opening message the coach reflects back.
const HOOK_OPENERS = {
  meetings: 'I want to think about how my meetings are going this week.',
  focus_blocks: 'I want to think about my focus time this week.',
  time_balance: 'I want to reflect on how my time was balanced this week.',
  briefing: 'What should I be paying attention to this week?',
};

function ensureSession(req, res) {
  if (!req.session.stance || !req.session.mood || !req.session.sessionId) {
    res.redirect('/');
    return false;
  }
  return true;
}

router.get('/', async (req, res, next) => {
  if (!req.session.stance) return res.redirect('/');
  try {
    // If we arrived without a started session (e.g. from a hook), start one.
    if (!req.session.sessionId) {
      if (!req.session.mood) req.session.mood = 'balanced';
      const start = await api.startSession(config.demoUserId, req.session.stance, req.session.mood);
      req.session.sessionId = start.session_id;
      req.session.followup = start.followup || null;
    }

    const messages = req.session.messages || [];
    const hook = req.query.hook;
    let openingFromHook = null;

    // A hook opens the coach pre-loaded with that signal as a reflective turn.
    if (hook && HOOK_OPENERS[hook] && !req.session.hookConsumed) {
      const turn = await api.coachTurn({
        userId: config.demoUserId,
        sessionId: req.session.sessionId,
        stance: req.session.stance,
        mood: req.session.mood,
        message: HOOK_OPENERS[hook],
        openedHook: hook,
      });
      messages.push({ role: 'coach', text: turn.reply });
      req.session.messages = messages;
      req.session.hookConsumed = true;
      openingFromHook = hook;
    }

    res.render('coach.njk', {
      currentPage: 'coach',
      mode: 'text',
      stance: req.session.stance,
      mood: req.session.mood,
      messages,
      followup: req.session.followup,
      openingFromHook,
      commitment: req.session.commitment || null,
      sessionEnded: req.session.sessionEnded || false,
    });

    // One-time confirmation: clear so it does not reappear on the next reload.
    req.session.commitment = null;
    req.session.sessionEnded = false;
  } catch (err) {
    next(err);
  }
});

// No-JS fallback: full-page POST of a chat turn. JS enhancement posts to /coach/turn (JSON).
router.post('/', async (req, res, next) => {
  if (!ensureSession(req, res)) return;
  try {
    const message = (req.body.message || '').trim();
    const messages = req.session.messages || [];
    if (message) {
      messages.push({ role: 'user', text: message });
      const turn = await api.coachTurn({
        userId: config.demoUserId,
        sessionId: req.session.sessionId,
        stance: req.session.stance,
        mood: req.session.mood,
        message,
      });
      messages.push({ role: 'coach', text: turn.reply, suggestedShift: turn.suggested_stance_shift });
      req.session.messages = messages;
      req.session.suggestedShift = turn.suggested_stance_shift || null;
    }
    res.redirect('/coach');
  } catch (err) {
    next(err);
  }
});

// JS-enhanced turn: returns JSON for the chat module to append to the live region.
router.post('/turn', async (req, res, next) => {
  if (!req.session.sessionId) return res.status(409).json({ error: 'no session' });
  try {
    const message = (req.body.message || '').trim();
    if (!message) return res.status(400).json({ error: 'empty message' });
    const messages = req.session.messages || [];
    messages.push({ role: 'user', text: message });
    const turn = await api.coachTurn({
      userId: config.demoUserId,
      sessionId: req.session.sessionId,
      stance: req.session.stance,
      mood: req.session.mood,
      message,
    });
    messages.push({ role: 'coach', text: turn.reply });
    req.session.messages = messages;
    res.json({
      reply: turn.reply,
      suggested_stance_shift: turn.suggested_stance_shift || null,
    });
  } catch (err) {
    next(err);
  }
});

// Emerging themes for the live session — fetched separately by chat.js so the
// turn response stays fast. Returns up to 4 short theme phrases.
router.get('/themes', async (req, res, next) => {
  if (!req.session.sessionId) return res.status(409).json({ error: 'no session' });
  try {
    const data = await api.getSessionThemes(req.session.sessionId);
    res.json({ themes: data.themes || [], phase: data.phase || null });
  } catch (err) {
    next(err);
  }
});

// End the session. Two affordances post here:
//   end_action = "with_commitment"    -> capture and show a commitment (default)
//   end_action = "without_commitment" -> just close; no commitment is created
router.post('/end', async (req, res, next) => {
  if (!ensureSession(req, res)) return;
  try {
    const captureCommitment = req.body.end_action !== 'without_commitment';
    const result = await api.endSession({
      userId: config.demoUserId,
      sessionId: req.session.sessionId,
      stance: req.session.stance,
      mood: req.session.mood,
      captureCommitment,
    });
    // Carry a one-time confirmation through the redirect, then clear the live
    // conversation so the next /coach visit starts a fresh session.
    req.session.commitment = result.captured_commitment ? result.commitment : null;
    req.session.sessionEnded = true;
    req.session.sessionId = null;
    req.session.messages = null;
    req.session.followup = null;
    req.session.hookConsumed = false;
    req.session.suggestedShift = null;
    res.redirect('/coach');
  } catch (err) {
    next(err);
  }
});

export default router;
