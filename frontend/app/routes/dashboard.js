import { Router } from 'express';
import { api } from '../middleware/api-client.js';
import { config } from '../config.js';

const router = Router();

// Turn the (mocked) week profile into reflective HOOKS: the question is dominant, the number is a
// de-emphasised hint. Never a bare readout (Constitution: reflection over reporting).
function buildHooks(profile) {
  if (!profile || profile.available === false) {
    return [
      {
        key: 'briefing',
        question: 'What should we pay attention to this week?',
        hint: 'No workplace signals available — start where it matters to you.',
      },
    ];
  }
  const focus = profile.focus_blocks_60min_plus;
  const meetingPct = Math.round((profile.time_balance?.meetings ?? 0) * 100);
  return [
    {
      key: 'meetings',
      question:
        'Your week was heavily meeting-led — which of those actually moved your priorities forward?',
      hint: `Based on your calendar: ${profile.meeting_count} meetings, often fragmented`,
    },
    {
      key: 'focus_blocks',
      question: 'You had little protected focus time — what is getting in the way of deep work?',
      hint: `${focus} block${focus === 1 ? '' : 's'} of 60 minutes or more this week`,
    },
    {
      key: 'time_balance',
      question: 'Most of your time went to meetings — is that where your attention should be?',
      hint: `About ${meetingPct}% of your tracked time was in meetings`,
    },
    {
      key: 'briefing',
      question: 'Stepping back, what is the one thing you most want to change next week?',
      hint: 'A moment to set an intention for the week ahead',
    },
  ];
}

router.get('/', async (req, res, next) => {
  if (!req.session.stance) return res.redirect('/');
  try {
    const profile = await api.weekProfile(config.demoUserId);
    let openCommitments = [];
    try {
      const { actions } = await api.listActions();
      openCommitments = (actions || []).filter((a) => a.status === 'open').slice(0, 4);
    } catch {
      openCommitments = [];
    }
    res.render('dashboard.njk', {
      currentPage: 'dashboard',
      hooks: buildHooks(profile),
      openCommitments,
    });
  } catch (err) {
    next(err);
  }
});

export default router;
