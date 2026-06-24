import { initAll } from 'govuk-frontend';
import { initChat } from './modules/chat.js';
import { initPromptButtons } from './modules/prompt-buttons.js';
import { initVoice } from './modules/voice.js';

// GOV.UK Frontend components (service navigation, buttons, etc.)
initAll();

// Progressive enhancements (each no-ops if its page elements are absent).
initPromptButtons();
initChat();
initVoice();
