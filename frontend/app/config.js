// Configuration from environment (no secrets committed).
export const config = {
  port: process.env.PORT || 3000,
  // The FastAPI backend BFF (feature 003). The frontend talks ONLY to this.
  apiBaseUrl: process.env.API_BASE_URL || 'http://localhost:8000',
  sessionSecret: process.env.SESSION_SECRET || 'dev-only-not-a-secret',
  // Single demo user for the POC.
  demoUserId: process.env.DEMO_USER_ID || 'demo-user-1',
  // Shown in the service navigation.
  serviceName: process.env.SERVICE_NAME || 'Executive Coaching',
};
