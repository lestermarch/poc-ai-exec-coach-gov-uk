import { Router } from 'express';
import { api } from '../middleware/api-client.js';
import { config } from '../config.js';

const router = Router();

router.get('/', (req, res) => {
  if (!req.session.stance) return res.redirect('/');
  // One coach: the voice page lives under the "Coach" nav item, in voice mode.
  res.render('voice.njk', { currentPage: 'coach', mode: 'voice' });
});

// Proxy the Voice Live session PLAN. We forward only what the browser needs to open the WebSocket;
// the coaching system instructions stay server-side (not exposed in page source).
router.post('/plan', async (req, res, next) => {
  if (!req.session.sessionId) return res.status(409).json({ error: 'no session' });
  try {
    const plan = await api.voicePlan({
      userId: config.demoUserId,
      stance: req.session.stance,
      mood: req.session.mood,
      counterpart: req.body.counterpart || 'a challenging but fair senior stakeholder',
      objective: req.body.objective || 'Opening the conversation and handling pushback.',
    });
    // Forward connection essentials only; keep the system prompt server-side.
    res.json({
      voice_session_id: plan.voice_session_id,
      phase: plan.phase,
      model: plan.model,
      voice_name: plan.config?.voice_name,
    });
  } catch (err) {
    next(err);
  }
});

export default router;
