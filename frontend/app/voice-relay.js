// WebSocket relay for the Voice Live call. The browser cannot reach the backend directly (the
// backend has internal-only ingress), so the public frontend relays the audio stream:
//
//   Browser  <--WS /voice/stream-->  Frontend (this)  <--WS /api/voice/stream-->  Backend
//
// The relay is deliberately thin: it enriches only the FIRST browser frame with the server-side
// stance/mood (which live in the express session, never in client JS), then pipes every frame
// verbatim in both directions. The coaching system prompt is composed in the backend and never
// passes through the browser.
import { WebSocketServer, WebSocket } from 'ws';
import { config } from './config.js';

function backendWsUrl() {
  // API_BASE_URL is http(s)://<backend>; the WS path is /api/voice/stream.
  return `${config.apiBaseUrl.replace(/^http/, 'ws')}/api/voice/stream`;
}

export function attachVoiceRelay(server, sessionParser) {
  const wss = new WebSocketServer({ noServer: true });

  server.on('upgrade', (req, socket, head) => {
    let pathname;
    try {
      pathname = new URL(req.url, 'http://localhost').pathname;
    } catch {
      socket.destroy();
      return;
    }
    if (pathname !== '/voice/stream') return; // let other upgrade handlers (if any) deal with it

    // Run the same session middleware so we can read stance/mood for this user.
    sessionParser(req, {}, () => {
      if (!req.session || !req.session.stance) {
        socket.destroy();
        return;
      }
      wss.handleUpgrade(req, socket, head, (browserWs) => {
        bridge(browserWs, req.session);
      });
    });
  });
}

function bridge(browserWs, sess) {
  const backendWs = new WebSocket(backendWsUrl());

  let backendOpen = false;
  let configSent = false;
  const pending = [];

  function flush() {
    if (!backendOpen) return;
    while (pending.length) backendWs.send(pending.shift());
  }

  function closeBoth() {
    try { browserWs.close(); } catch { /* noop */ }
    try { backendWs.close(); } catch { /* noop */ }
  }

  backendWs.on('open', () => {
    backendOpen = true;
    flush();
  });

  // Backend → browser: pipe verbatim (JSON text frames).
  backendWs.on('message', (data) => {
    if (browserWs.readyState === WebSocket.OPEN) browserWs.send(data.toString());
  });
  backendWs.on('close', closeBoth);
  backendWs.on('error', () => {
    if (browserWs.readyState === WebSocket.OPEN) {
      browserWs.send(JSON.stringify({ type: 'error', message: 'Voice service is unavailable.' }));
    }
    closeBoth();
  });

  // Browser → backend. The first frame ("start") is replaced with the config the backend expects,
  // injecting stance/mood from the session. Everything after is forwarded as-is.
  browserWs.on('message', (raw) => {
    if (!configSent) {
      configSent = true;
      let start = {};
      try { start = JSON.parse(raw.toString()); } catch { /* ignore */ }
      pending.push(JSON.stringify({
        stance: sess.stance,
        mood: sess.mood || 'balanced',
        counterpart: start.counterpart,
        objective: start.objective,
      }));
    } else {
      pending.push(raw.toString());
    }
    flush();
  });
  browserWs.on('close', closeBoth);
  browserWs.on('error', closeBoth);
}
