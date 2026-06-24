// Example parameters: Sweden Central, public networking, demo (no real data).
using './main.bicep'

param baseName = 'execcoach'
param location = 'swedencentral'
param modelName = 'gpt-4o'
param modelVersion = '2024-11-20'
param modelCapacity = 30
param enableVoiceLive = true
param enableAgentService = true
// disableLocalAuth stays false: required by the Agent Service capability host (documented
// exception with compensating controls — see infra/README.md and the plan).
param disableLocalAuth = false
