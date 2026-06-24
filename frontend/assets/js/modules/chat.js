// Progressive enhancement for the coach chat. Without JS, the form does a full-page POST to
// /coach; with JS, we POST to /coach/turn and append the reply to the role="log" live region.
//
// Accessibility rules (WCAG 2.2):
// - Do NOT move focus to the new message; the aria-live="polite" log announces it.
// - Keep focus on the textarea so the user can keep typing.
// - Announce "coach is thinking" via a status region.
export function initChat() {
  const form = document.getElementById('chat-form');
  const list = document.getElementById('chat-messages');
  const textarea = document.getElementById('message');
  const status = document.getElementById('chat-status');
  if (!form || !list || !textarea) return;

  function appendMessage(role, text) {
    const li = document.createElement('li');
    li.className = `app-chat__message app-chat__message--${role}`;
    const p = document.createElement('p');
    p.className = 'govuk-body';
    const label = document.createElement('span');
    label.className = 'govuk-visually-hidden';
    label.textContent = role === 'coach' ? 'Coach said: ' : 'You said: ';
    p.appendChild(label);
    p.appendChild(document.createTextNode(text));
    li.appendChild(p);
    list.appendChild(li);
    list.scrollTop = list.scrollHeight;
  }

  function setStatus(text) {
    if (status) status.textContent = text;
  }

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const message = textarea.value.trim();
    if (!message) return;

    appendMessage('user', message);
    textarea.value = '';
    textarea.focus();
    setStatus('Your coach is thinking…');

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
      if (data.suggested_stance_shift) {
        announceStanceShift(data.suggested_stance_shift);
      }
    } catch (err) {
      setStatus('');
      appendMessage(
        'coach',
        'Sorry — I could not reach the coach just then. Your message is still here; please try again.'
      );
      // Restore the message so it is never lost.
      textarea.value = message;
    }
  });

  function announceStanceShift(shift) {
    const slot = document.getElementById('stance-shift-slot');
    if (!slot || slot.querySelector('.govuk-notification-banner')) return;
    slot.innerHTML =
      '<div class="govuk-notification-banner" role="region" aria-labelledby="stance-shift-title" data-module="govuk-notification-banner">' +
      '<div class="govuk-notification-banner__header"><h2 class="govuk-notification-banner__title" id="stance-shift-title">A different approach might help</h2></div>' +
      '<div class="govuk-notification-banner__content"><p class="govuk-notification-banner__heading">Your coach senses that showing up as &ldquo;' +
      shift +
      '&rdquo; could help. You can change this from the <a class="govuk-notification-banner__link" href="/">start page</a>.</p></div></div>';
  }
}
