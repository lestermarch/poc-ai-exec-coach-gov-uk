import { Router } from 'express';
import { api } from '../middleware/api-client.js';

const router = Router();

router.get('/', async (req, res, next) => {
  if (!req.session.stance) return res.redirect('/');
  try {
    const { actions } = await api.listActions();
    res.render('commitments.njk', { currentPage: 'commitments', actions: actions || [] });
  } catch (err) {
    next(err);
  }
});

router.post('/:id/done', async (req, res, next) => {
  try {
    await api.markActionDone(req.params.id);
    res.redirect('/commitments');
  } catch (err) {
    if (err.status === 404) return res.redirect('/commitments');
    next(err);
  }
});

export default router;
