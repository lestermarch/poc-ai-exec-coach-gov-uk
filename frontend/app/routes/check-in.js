import { Router } from 'express';
import { api } from '../middleware/api-client.js';
import { config } from '../config.js';

const router = Router();

router.get('/', (req, res) => {
  res.render('check-in.njk', { currentPage: 'check-in', stance: req.session.stance });
});

// Mood chosen -> start a session and go to the coach.
router.post('/', async (req, res, next) => {
  try {
    req.session.mood = req.body.mood || 'balanced';
    const start = await api.startSession(config.demoUserId, req.session.stance, req.session.mood);
    req.session.sessionId = start.session_id;
    req.session.followup = start.followup || null;
    res.redirect('/coach');
  } catch (err) {
    next(err);
  }
});

export default router;
