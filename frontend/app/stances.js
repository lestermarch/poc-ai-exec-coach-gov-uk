// Map the user-facing "How should I show up today?" affordances to the backend stance enum.
// The frontend shows the friendly label; the backend agent receives the stance value.
export const STANCE_FROM_AFFORDANCE = {
  challenge: 'strategist',
  listen: 'listener',
  think: 'mentor',
  steady: 'stoic',
};

export const STANCE_LABEL = {
  challenge: 'Challenge me',
  listen: 'Just listen',
  think: 'Help me think',
  steady: 'Steady me',
};

export const MOOD_LABEL = {
  overloaded: 'Overloaded',
  balanced: 'Balanced',
  isolated: 'Isolated',
};
