// Progressive enhancement for the coach chat. Without JS, the form does a full-page POST to
// /coach; with JS, we POST to /coach/turn and append the reply to the role="log" live region.
//
// WCAG 2.2 accessibility rules applied here:
//
//   2.1.1  Keyboard:           The <ol tabindex="0"> is focusable for keyboard scrolling (set in
//                              template). appendMessage() calls scrollTop to keep the log current.
//
//   2.4.11 Focus Not Obscured: We do NOT move focus to new messages. Focus stays on the textarea
//                              after send. The user is never left focused on a hidden or clipped
//                              element.
//
//   4.1.3  Status Messages:    "Coach is thinking…" is announced via role="status" (polite, atomic).
//                              It is cleared after the reply arrives so it is not re-announced.
//
//   1.4.1  Use of Colour:      Message author is conveyed by visually-hidden text, not colour alone.
//
// Live region rules:
//   - The conversation log (role="log", aria-live="polite") fires on each appendMessage().
//   - The themes panel (<ul aria-live="polite">) is a SEPARATE live region. Theme updates are
//     delayed ≥ 2500ms after the coach reply to prevent simultaneous announcements queueing
//     or truncating each other in screen readers.
//   - The stance-shift slot (aria-live="polite" in the template) fires independently when
//     a stance shift is suggested by the API.

export function initChat() {
  const form     = document.getElementById('chat-form');
  const list     = document.getElementById('chat-messages');
  const textarea = document.getElementById('message');
  const status   = document.getElementById('chat-status');

  if (!form || !list || !textarea) return;

  const sendButton = form.querySelector('.govuk-button');

  // Turn-based serialization: only one coach turn may be in flight at a time.
  // Prevents out-of-order replies and racing req.session.messages updates when
  // a user sends several messages quickly.
  let turnInFlight = false;

  // ── Message rendering ──────────────────────────────────────────────────────

  function appendMessage(role, text) {
    const li = document.createElement('li');
    li.className = `app-chat__message app-chat__message--${role}`;

    const p = document.createElement('p');
    p.className = 'govuk-body';

    // Visually-hidden author label: role is never conveyed by position or
    // colour alone (WCAG 1.4.1 Use of Colour, 1.3.3 Sensory Characteristics).
    const label = document.createElement('span');
    label.className = 'govuk-visually-hidden';
    label.textContent = role === 'coach' ? 'Coach said: ' : 'You said: ';

    p.appendChild(label);
    p.appendChild(document.createTextNode(text));
    li.appendChild(p);
    list.appendChild(li);

    // Scroll to the new message. list.scrollTop keeps the log current for
    // sighted users; the aria-live region announces it to screen reader users.
    list.scrollTop = list.scrollHeight;
  }

  function setStatus(text) {
    // role="status" / aria-live="polite" aria-atomic="true" — announced at next
    // opportunity. Clear it after the reply arrives to avoid stale announcements.
    if (status) status.textContent = text;
  }

  // ── Form submission ────────────────────────────────────────────────────────

  form.addEventListener('submit', async (event) => {
    event.preventDefault();

    // Ignore submits while a turn is still in flight (turn-based conversation).
    if (turnInFlight) return;

    const message = textarea.value.trim();
    if (!message) return;

    appendMessage('user', message);
    textarea.value = '';

    // Keep focus on the textarea (WCAG 2.4.11): do not move focus to the new
    // message. The aria-live region announces it without a focus change.
    textarea.focus();

    setStatus('Your coach is thinking…');

    // Lock the turn: disable the controls so the conversation stays ordered.
    turnInFlight = true;
    if (sendButton) sendButton.setAttribute('disabled', 'disabled');
    textarea.setAttribute('disabled', 'disabled');

    try {
      const res = await fetch('/coach/turn', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message }),
      });

      if (!res.ok) throw new Error(`turn failed: ${res.status}`);

      const data = await res.json();

      appendMessage('coach', data.reply);
      setStatus('');

      // Update stance-shift notification if suggested by the API.
      if (data.suggested_stance_shift) {
        announceStanceShift(data.suggested_stance_shift);
      }

      // Update emerging themes — fetched from a SEPARATE, non-blocking endpoint
      // so the turn response itself stays fast (theme extraction is an extra
      // model call we never want to block a reply on). Coalesced + DELAYED
      // 2500ms to avoid clashing with the coach reply announcement in the
      // conversation log live region.
      scheduleThemeRefresh();

    } catch (err) {
      setStatus('');
      appendMessage(
        'coach',
        'Sorry — I could not reach the coach just then. Your message is still here; please try again.'
      );
      // Restore the unsent message so it is never lost.
      textarea.value = message;
    } finally {
      // Release the turn lock and restore focus to the textarea.
      turnInFlight = false;
      if (sendButton) sendButton.removeAttribute('disabled');
      textarea.removeAttribute('disabled');
      textarea.focus();
    }
  });

  // ── Stance-shift notification ──────────────────────────────────────────────

  function announceStanceShift(shift) {
    const slot = document.getElementById('stance-shift-slot');
    if (!slot || slot.querySelector('.govuk-notification-banner')) return;

    // Inject a GDS notification banner. The parent slot has aria-live="polite"
    // (set in the template) so this is announced at the next opportunity.
    // WCAG 3.2.2: never auto-applied; the user must navigate to the start page.
    slot.innerHTML =
      '<div class="govuk-notification-banner" role="region" aria-labelledby="stance-shift-title" data-module="govuk-notification-banner">' +
      '<div class="govuk-notification-banner__header">' +
      '<h2 class="govuk-notification-banner__title" id="stance-shift-title">A different approach might help</h2>' +
      '</div>' +
      '<div class="govuk-notification-banner__content">' +
      '<p class="govuk-notification-banner__heading">Your coach senses that showing up as &ldquo;' +
      escapeHtml(shift) +
      '&rdquo; could help. You can change this from the <a class="govuk-notification-banner__link" href="/">start page</a>.</p>' +
      '</div></div>';
  }

  // ── Emerging themes ────────────────────────────────────────────────────────
  //
  // The themes panel (<section id="themes-panel" hidden>) starts hidden.
  // On first call, we remove the hidden attribute to reveal it, then add the
  // first theme to the live region (<ul aria-live="polite">).
  //
  // Timing:
  //   1. Remove 'hidden' from the section — the section appears in the DOM.
  //   2. Wait 100ms — gives screen readers time to register the now-visible
  //      live region before the first announcement fires.
  //   3. Append <li> items — the live region announces each new theme.
  //
  // If a theme text already exists in the list we skip it to avoid duplicates.
  // Comparison is case-insensitive.

  const seenThemes = new Set();
  let themeTimer = null;
  let themeFetching = false;

  // Coaching-arc phase ("Where we are"): Exploring / Focusing / Ready to act. Best-effort signal
  // from the same insight fetch; only re-rendered when it changes (avoids re-announcing).
  const PHASE_LABELS = { explore: 'Exploring', focus: 'Focusing', act: 'Ready to act' };
  let lastPhase = null;

  function updatePhase(phase) {
    const panel = document.getElementById('phase-panel');
    const chip = document.getElementById('phase-chip');
    if (!panel || !chip) return;
    const label = PHASE_LABELS[phase];
    if (!label || phase === lastPhase) return;
    lastPhase = phase;
    chip.textContent = label;
    if (panel.hasAttribute('hidden')) panel.removeAttribute('hidden');
  }

  // Coalesce theme refreshes: only one pending timer and one in-flight request
  // at a time, so rapid turns do not trigger several concurrent extractions.
  function scheduleThemeRefresh() {
    if (themeTimer) clearTimeout(themeTimer);
    themeTimer = setTimeout(refreshThemes, 2500);
  }

  // Fetch the latest emerging themes from the backend (via the /coach/themes
  // proxy). Non-blocking: a failure here never disrupts the conversation.
  async function refreshThemes() {
    themeTimer = null;
    if (themeFetching) return;
    themeFetching = true;
    try {
      const res = await fetch('/coach/themes', { headers: { Accept: 'application/json' } });
      if (!res.ok) return;
      const data = await res.json();
      if (data.themes?.length) updateThemes(data.themes);
      if (data.phase) updatePhase(data.phase);
    } catch (err) {
      // Themes are an enhancement; silently ignore transient failures.
    } finally {
      themeFetching = false;
    }
  }

  function updateThemes(themes) {
    const panel = document.getElementById('themes-panel');
    const themesList = document.getElementById('chat-themes');

    if (!panel || !themesList || !themes?.length) return;

    // Mark themes as seen immediately (before the delayed DOM insertion) so two
    // closely-spaced refreshes returning the same themes cannot both treat them
    // as new and append duplicate tags / double-announce.
    const newThemes = themes.filter((t) => {
      const key = t.toLowerCase();
      if (seenThemes.has(key)) return false;
      seenThemes.add(key);
      return true;
    });
    if (!newThemes.length) return;

    const isFirstReveal = panel.hasAttribute('hidden');

    if (isFirstReveal) {
      panel.removeAttribute('hidden');
    }

    // 100ms gap on first reveal lets screen readers register the live region.
    // 0ms on subsequent updates (region already registered).
    const delay = isFirstReveal ? 100 : 0;

    setTimeout(() => {
      newThemes.forEach(theme => {
        const li = document.createElement('li');

        // govukTag equivalent: <strong class="govuk-tag govuk-tag--grey">
        // Grey variant: neutral, non-status, consistent with WCAG 1.4.1
        // (no colour-only distinction between themes).
        // textContent is XSS-safe.
        const tag = document.createElement('strong');
        tag.className = 'govuk-tag govuk-tag--grey';
        tag.textContent = theme;

        li.appendChild(tag);
        themesList.appendChild(li);
      });
    }, delay);
  }

  // ── Utility ───────────────────────────────────────────────────────────────

  // Safe HTML escaping for content injected via innerHTML (stance-shift banner).
  // Not needed for textContent assignments (appendMessage, updateThemes).
  function escapeHtml(str) {
    const div = document.createElement('div');
    div.appendChild(document.createTextNode(str));
    return div.innerHTML;
  }
}
