// Populate the message textarea from an example-prompt button (it triggers an action, not a link).
export function initPromptButtons() {
  const buttons = document.querySelectorAll('.app-chat__prompt-btn');
  const textarea = document.getElementById('message');
  if (!buttons.length || !textarea) return;

  buttons.forEach((btn) => {
    btn.addEventListener('click', () => {
      textarea.value = btn.getAttribute('data-prompt') || '';
      textarea.focus();
    });
  });
}
