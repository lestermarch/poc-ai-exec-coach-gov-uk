import { Router } from 'express';
import { api } from '../middleware/api-client.js';

const router = Router();

function fmtDate(epoch) {
  if (!epoch) return '';
  try {
    return new Date(epoch * 1000).toLocaleString('en-GB', {
      day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit',
    });
  } catch {
    return '';
  }
}

router.get('/', async (req, res, next) => {
  if (!req.session.stance) return res.redirect('/');
  try {
    const { sessions } = await api.listSessions();
    const rows = (sessions || []).map((s) => ({ ...s, when: fmtDate(s.created_at) }));
    res.render('sessions.njk', { currentPage: 'sessions', sessions: rows });
  } catch (err) {
    next(err);
  }
});

router.get('/:id', async (req, res, next) => {
  if (!req.session.stance) return res.redirect('/');
  try {
    const detail = await api.getSession(req.params.id);
    res.render('session-detail.njk', {
      currentPage: 'sessions',
      session: { ...detail, when: fmtDate(detail.created_at) },
    });
  } catch (err) {
    if (err.status === 404) return res.redirect('/sessions');
    next(err);
  }
});

export default router;
