// Voice Live call — real browser audio over the app WebSocket relay.
//
// Pipeline:
//   mic --getUserMedia--> ScriptProcessor --downsample 24kHz + PCM16 + base64--> WS /voice/stream
//   WS /voice/stream --PCM16 base64 deltas--> Web Audio playback queue --> speakers
//
// Accessibility (WCAG 2.2):
// - status changes go through role="status" aria-live (#voice-status)
// - on start, focus moves to End; on stop, focus returns to Start
// - Start/End/Debrief toggle `hidden` + `aria-hidden` together
// - transcript is a role="log" live region
//
// ScriptProcessorNode is deprecated but universally supported and keeps all code in this bundle
// (no separate AudioWorklet module to serve). Fine for a POC; swap for an AudioWorklet later.

const TARGET_RATE = 24000; // Voice Live PCM16 mono sample rate (input and output)

export function initVoice() {
  const startBtn = document.getElementById('btn-start-call');
  const endBtn = document.getElementById('btn-end-call');
  const debriefBtn = document.getElementById('btn-debrief');
  const status = document.getElementById('voice-status');
  const transcript = document.getElementById('voice-transcript');
  const counterpart = document.getElementById('counterpart');
  const objective = document.getElementById('objective');
  if (!startBtn || !endBtn || !status) return;

  let ws = null;
  let micStream = null;
  let inputCtx = null;
  let processor = null;
  let outputCtx = null;
  let playhead = 0;
  const activeSources = new Set();

  // Transcript ordering: coach audio-transcript arrives as a stream of deltas (grouped by item_id),
  // while the user's transcription completes only AFTER they finish speaking. To keep the log in
  // order we (a) group coach deltas by item_id so one utterance never splits across bubbles, and
  // (b) drop a "You: …" placeholder the moment the user starts speaking, filled in when the
  // transcription arrives.
  const lineByItem = new Map();
  const pendingUserLines = [];

  // ── UI helpers ──────────────────────────────────────────────────────────────
  function setStatus(text) { status.textContent = text; }

  function show(el, visible) {
    if (!el) return;
    if (visible) { el.removeAttribute('hidden'); el.removeAttribute('aria-hidden'); }
    else { el.setAttribute('hidden', 'hidden'); el.setAttribute('aria-hidden', 'true'); }
  }

  function makeLine(role, text) {
    const li = document.createElement('li');
    li.className = `app-transcript__item app-transcript__item--${role}`;
    const label = document.createElement('span');
    label.className = 'govuk-!-font-weight-bold';
    label.textContent = role === 'coach' ? 'Coach: ' : 'You: ';
    const body = document.createElement('span');
    body.className = 'govuk-body';
    body.textContent = text || '';
    li.appendChild(label);
    li.appendChild(body);
    transcript.appendChild(li);
    return { li, body };
  }

  // Insert an in-order placeholder when the user starts talking (transcription lands later).
  function addUserPlaceholder() {
    if (!transcript) return;
    pendingUserLines.push(makeLine('user', '…'));
  }

  function addCoachDelta(itemId, text) {
    if (!transcript || !text) return;
    const key = itemId || 'coach-current';
    let line = lineByItem.get(key);
    if (!line) { line = makeLine('coach', ''); lineByItem.set(key, line); }
    line.body.textContent += text;
  }

  function addUserFinal(itemId, text) {
    if (!transcript || !text) return;
    let line = (itemId && lineByItem.get(itemId)) || pendingUserLines.shift();
    if (!line) line = makeLine('user', '');
    line.body.textContent = text;
    if (itemId) lineByItem.set(itemId, line);
  }

  // ── Audio encode/decode ─────────────────────────────────────────────────────
  function downsample(float32, inRate) {
    if (inRate === TARGET_RATE) return float32;
    const ratio = inRate / TARGET_RATE;
    const outLen = Math.floor(float32.length / ratio);
    const out = new Float32Array(outLen);
    for (let i = 0; i < outLen; i++) out[i] = float32[Math.floor(i * ratio)];
    return out;
  }

  function floatToBase64PCM16(float32) {
    const bytes = new Uint8Array(float32.length * 2);
    const view = new DataView(bytes.buffer);
    for (let i = 0; i < float32.length; i++) {
      const s = Math.max(-1, Math.min(1, float32[i]));
      view.setInt16(i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
    }
    let bin = '';
    for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
    return btoa(bin);
  }

  function base64PCM16ToFloat32(b64) {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const int16 = new Int16Array(bytes.buffer);
    const out = new Float32Array(int16.length);
    for (let i = 0; i < int16.length; i++) out[i] = int16[i] / 0x8000;
    return out;
  }

  // ── Playback queue (sequential, barge-in aware) ─────────────────────────────
  function playChunk(float32) {
    if (!outputCtx) return;
    const buffer = outputCtx.createBuffer(1, float32.length, TARGET_RATE);
    buffer.copyToChannel(float32, 0);
    const src = outputCtx.createBufferSource();
    src.buffer = buffer;
    src.connect(outputCtx.destination);
    const now = outputCtx.currentTime;
    if (playhead < now) playhead = now;
    src.start(playhead);
    playhead += buffer.duration;
    activeSources.add(src);
    src.onended = () => activeSources.delete(src);
  }

  function flushPlayback() {
    for (const s of activeSources) { try { s.stop(); } catch { /* noop */ } }
    activeSources.clear();
    playhead = 0;
  }

  // ── Server frames ───────────────────────────────────────────────────────────
  function onServerFrame(msg) {
    switch (msg.type) {
      case 'ready':
        setStatus('Connected. The coach is playing your counterpart — speak when ready.');
        break;
      case 'audio':
        playChunk(base64PCM16ToFloat32(msg.audio));
        break;
      case 'transcript':
        if (msg.role === 'coach') addCoachDelta(msg.item_id, msg.text);
        else addUserFinal(msg.item_id, msg.text);
        break;
      case 'speech_started':
        flushPlayback(); // user interrupted — stop the coach mid-sentence (barge-in)
        addUserPlaceholder(); // drop an in-order "You: …" line; filled when transcription lands
        break;
      case 'phase':
        if (msg.phase === 'debrief') {
          setStatus('Debrief — the coach is reflecting with you now.');
          show(debriefBtn, false);
        }
        break;
      case 'error':
        setStatus('Sorry — the voice service had a problem. You can still coach by text chat.');
        stopCall();
        break;
      case 'done':
        stopCall();
        break;
      default:
        break;
    }
  }

  // ── Start / stop ────────────────────────────────────────────────────────────
  async function startCall() {
    setStatus('Requesting microphone…');
    try {
      micStream = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
      });
    } catch {
      setStatus('Microphone access is needed for a voice call. You can still coach by text chat.');
      return;
    }

    setStatus('Connecting…');

    // Create + resume the audio contexts NOW, within the click-initiated async flow, so they are
    // not left suspended by the browser autoplay policy (a suspended context never fires
    // onaudioprocess, so no mic audio would be sent, and no assistant audio would play).
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    inputCtx = new AudioCtx();
    outputCtx = new AudioCtx();
    try { await inputCtx.resume(); } catch { /* noop */ }
    try { await outputCtx.resume(); } catch { /* noop */ }

    const proto = location.protocol === 'https:' ? 'wss' : 'ws';
    ws = new WebSocket(`${proto}://${location.host}/voice/stream`);

    ws.onopen = () => {
      ws.send(JSON.stringify({
        type: 'start',
        counterpart: counterpart ? counterpart.value : undefined,
        objective: objective ? objective.value : undefined,
      }));

      // Capture graph: mic → processor (outputs silence so there is no feedback).
      const source = inputCtx.createMediaStreamSource(micStream);
      processor = inputCtx.createScriptProcessor(4096, 1, 1);
      processor.onaudioprocess = (e) => {
        if (!ws || ws.readyState !== WebSocket.OPEN) return;
        const input = e.inputBuffer.getChannelData(0);
        const down = downsample(input, inputCtx.sampleRate);
        ws.send(JSON.stringify({ type: 'audio', audio: floatToBase64PCM16(down) }));
      };
      source.connect(processor);
      processor.connect(inputCtx.destination);

      show(startBtn, false);
      show(endBtn, true);
      show(debriefBtn, true);
      endBtn.focus();
    };

    ws.onmessage = (event) => {
      try { onServerFrame(JSON.parse(event.data)); } catch { /* ignore malformed */ }
    };
    ws.onerror = () => setStatus('Connection problem. You can still coach by text chat.');
    ws.onclose = () => stopCall();
  }

  function stopCall() {
    if (processor) { try { processor.disconnect(); } catch { /* noop */ } processor = null; }
    if (inputCtx) { try { inputCtx.close(); } catch { /* noop */ } inputCtx = null; }
    if (outputCtx) { try { outputCtx.close(); } catch { /* noop */ } outputCtx = null; }
    flushPlayback();
    if (micStream) { micStream.getTracks().forEach((t) => t.stop()); micStream = null; }
    if (ws) {
      try { if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ type: 'stop' })); } catch { /* noop */ }
      try { ws.close(); } catch { /* noop */ }
      ws = null;
    }
    lineByItem.clear();
    pendingUserLines.length = 0;
    show(endBtn, false);
    show(debriefBtn, false);
    show(startBtn, true);
    startBtn.focus();
    if (status.textContent.indexOf('problem') === -1) setStatus('Call ended.');
  }

  startBtn.addEventListener('click', startCall);
  endBtn.addEventListener('click', stopCall);
  if (debriefBtn) {
    debriefBtn.addEventListener('click', () => {
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: 'debrief' }));
        setStatus('Switching to debrief…');
      }
    });
  }
}
