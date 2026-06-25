import express from 'express';
import session from 'express-session';
import nunjucks from 'nunjucks';
import { fileURLToPath } from 'url';
import { dirname, resolve } from 'path';

import { config } from './config.js';
import { attachVoiceRelay } from './voice-relay.js';
import indexRoutes from './routes/index.js';
import checkInRoutes from './routes/check-in.js';
import coachRoutes from './routes/coach.js';
import dashboardRoutes from './routes/dashboard.js';
import voiceRoutes from './routes/voice.js';
import sessionsRoutes from './routes/sessions.js';
import commitmentsRoutes from './routes/commitments.js';

const __dirname = dirname(fileURLToPath(import.meta.url));
const projectRoot = resolve(__dirname, '..');

const app = express();

// --- Nunjucks (with the govuk-frontend macros on the search path) ---
const env = nunjucks.configure(
  [resolve(projectRoot, 'app/views'), resolve(projectRoot, 'node_modules/govuk-frontend/dist')],
  { autoescape: true, express: app, watch: false }
);
env.addGlobal('serviceName', config.serviceName);
app.set('view engine', 'njk');

// --- Static assets ---
// GOV.UK Frontend fonts/images.
app.use(
  '/assets',
  express.static(resolve(projectRoot, 'node_modules/govuk-frontend/dist/govuk/assets'))
);
// Our compiled CSS/JS.
app.use('/public', express.static(resolve(projectRoot, 'public')));

// --- Body parsing + server-side session (functional cookie; no cookie banner needed) ---
app.use(express.urlencoded({ extended: true }));
app.use(express.json());
const sessionParser = session({
  secret: config.sessionSecret,
  resave: false,
  saveUninitialized: true,
  cookie: { httpOnly: true, sameSite: 'lax' },
});
app.use(sessionParser);

// Make common template vars available.
app.use((req, res, next) => {
  res.locals.serviceName = config.serviceName;
  res.locals.stance = req.session.stance;
  res.locals.stanceLabel = req.session.stanceLabel;
  res.locals.mood = req.session.mood;
  next();
});

// --- Routes ---
app.use('/', indexRoutes);
app.use('/check-in', checkInRoutes);
app.use('/coach', coachRoutes);
app.use('/dashboard', dashboardRoutes);
app.use('/voice', voiceRoutes);
app.use('/sessions', sessionsRoutes);
app.use('/commitments', commitmentsRoutes);

// --- GOV.UK-styled error handler ---
app.use((err, req, res, next) => {
  // eslint-disable-next-line no-console
  console.error(err);
  res.status(err.status || 500).render('error.njk', {
    currentPage: '',
    message:
      'There is a problem with the service. Your message has not been lost — please try again.',
  });
});

const server = app.listen(config.port, () => {
  // eslint-disable-next-line no-console
  console.log(`Executive Coaching frontend on http://localhost:${config.port}`);
});

// Attach the Voice Live WebSocket relay to the same HTTP server (path: /voice/stream).
attachVoiceRelay(server, sessionParser);

export default app;
