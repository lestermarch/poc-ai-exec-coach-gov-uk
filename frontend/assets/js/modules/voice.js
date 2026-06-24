// Voice Live call interface. Fetches a session plan from the server, then (where supported) opens
// the Azure Voice Live WebSocket from the browser for audio. Accessibility (WCAG 2.2):
// - status changes go through role="status" aria-live region (#voice-status)
// - on start, focus moves to the End button; on stop, focus returns to Start
// - Start/End toggle `hidden` + `aria-hidden` together
//
// NOTE: Full duplex audio (mic capture + playback) is the browser's responsibility. This module
// establishes the session and manages accessible UI state; audio streaming wiring is marked TODO
// where it needs the Web Audio / MediaStream plumbing for a specific demo environment.
export function initVoice() {
  const startBtn = document.getElementById('btn-start-call');
  const endBtn = document.getElementById('btn-end-call');
  const status = document.getElementById('voice-status');
  const transcript = document.getElementById('voice-transcript');
  const counterpart = document.getElementById('counterpart');
  if (!startBtn || !endBtn || !status) return;

  let active = false;

  function setStatus(text) {
    status.textContent = text;
  }

  function show(el, visible) {
    if (visible) {
      el.removeAttribute('hidden');
      el.removeAttribute('aria-hidden');
    } else {
      el.setAttribute('hidden', 'hidden');
      el.setAttribute('aria-hidden', 'true');
    }
  }

  function addTranscript(text) {
    if (!transcript) return;
    const li = document.createElement('li');
    li.className = 'govuk-body';
    li.textContent = text;
    transcript.appendChild(li);
  }

  startBtn.addEventListener('click', async () => {
    setStatus('Connecting…');
    try {
      const res = await fetch('/voice/plan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ counterpart: counterpart ? counterpart.value : undefined }),
      });
      if (!res.ok) throw new Error(`plan failed: ${res.status}`);
      const plan = await res.json();

      active = true;
      show(startBtn, false);
      show(endBtn, true);
      endBtn.focus(); // move focus so keyboard users know the call state
      setStatus('Call in progress. The coach is playing your counterpart. Speak when ready.');
      addTranscript(`Practising with: ${counterpart ? counterpart.value : 'a counterpart'} (voice: ${plan.voice_name || 'default'}).`);

      // TODO: open the Azure Voice Live WebSocket using `plan` and stream microphone audio.
      // The session instructions stay server-side; only connection essentials are returned here.
    } catch (err) {
      setStatus('Sorry — the voice service is unavailable. You can still coach by text chat.');
    }
  });

  endBtn.addEventListener('click', () => {
    if (!active) return;
    active = false;
    show(endBtn, false);
    show(startBtn, true);
    startBtn.focus();
    setStatus('Call ended.');
    addTranscript('Call ended. Returning to the coach to debrief.');
  });
}
