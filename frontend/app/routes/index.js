import { Router } from 'express';
import { STANCE_FROM_AFFORDANCE, STANCE_LABEL } from '../stances.js';

const router = Router();

// Landing: the stance picker ("How should I show up today?").
router.get('/', (req, res) => {
  res.render('landing.njk', { currentPage: '' });
});

// The stance form posts here, then we go to the week check-in.
router.post('/', (req, res) => {
  const affordance = STANCE_FROM_AFFORDANCE[req.body.stance] ? req.body.stance : 'think';
  req.session.stance = STANCE_FROM_AFFORDANCE[affordance]; // backend enum value
  req.session.stanceLabel = STANCE_LABEL[affordance]; // friendly label for display
  res.redirect('/check-in');
});

export default router;
