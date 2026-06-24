// Provisions Azure AI Foundry (account + project + model deployment) — hand-authored and
// KEYLESS (disableLocalAuth: true), aligned with the subscription's enforced security policy.
//
// Why not the AVM pattern module here: avm/ptn/ai-ml/ai-foundry's standard agent setup creates
// BYO resource *connections* that list account keys. That is fundamentally incompatible with a
// subscription that enforces keyless auth (disableLocalAuth=true via Azure Policy) — the
// key-listing step fails. We therefore hand-author the keyless-compatible core resources using
// the verified foundry-samples skeleton. See specs/002-foundry-infrastructure/research.md (D3).
//
// Resource types/api versions are taken from microsoft-foundry/foundry-samples
// (40-basic-agent-setup).

metadata description = 'Azure AI Foundry account/project/model deployment — keyless.'

@description('Foundry (AIServices) account name.')
param accountName string

@description('Foundry project name.')
param projectName string

@description('Project display name.')
param projectDisplayName string = 'Executive Coaching Project'

@description('Azure region.')
param location string

@description('Model deployment name (e.g. gpt-4o).')
param modelName string = 'gpt-4o'

@description('Model version.')
param modelVersion string = '2024-11-20'

@description('Model deployment SKU name.')
param modelSkuName string = 'GlobalStandard'

@description('Model deployment capacity (TPM, in thousands).')
param modelCapacity int = 30

@description('Also deploy a realtime model for Voice Live.')
param deployVoiceLive bool = false

@description('Voice Live realtime model name.')
param voiceModelName string = 'gpt-realtime'

@description('Voice Live realtime model version.')
param voiceModelVersion string = '2025-08-28'

@description('Voice Live realtime model capacity (TPM, in thousands).')
param voiceModelCapacity int = 1

@description('Resource tags.')
param tags object = {}

// AI Foundry account. disableLocalAuth: true — keyless only (Constitution VII), which this
// subscription also enforces by policy. The app authenticates with its managed identity.
resource account 'Microsoft.CognitiveServices/accounts@2025-04-01-preview' = {
  name: accountName
  location: location
  tags: tags
  sku: {
    name: 'S0'
  }
  kind: 'AIServices'
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    allowProjectManagement: true
    customSubDomainName: toLower(accountName)
    publicNetworkAccess: 'Enabled'
    disableLocalAuth: true
  }
}

// Model deployment (the coaching agent's model).
resource modelDeployment 'Microsoft.CognitiveServices/accounts/deployments@2024-10-01' = {
  parent: account
  name: modelName
  sku: {
    name: modelSkuName
    capacity: modelCapacity
  }
  properties: {
    model: {
      name: modelName
      format: 'OpenAI'
      version: modelVersion
    }
  }
}

// Foundry project (development/isolation boundary; hosts the single coaching agent).
resource project 'Microsoft.CognitiveServices/accounts/projects@2025-04-01-preview' = {
  parent: account
  name: projectName
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    displayName: projectDisplayName
    description: 'Single coaching agent for the Executive Coaching POC.'
  }
}

// Optional realtime model for Voice Live (spoken role-play / conversation prep).
// Cognitive Services serialises deployment creation on an account, so this is chained
// after the chat model deployment via dependsOn.
resource voiceDeployment 'Microsoft.CognitiveServices/accounts/deployments@2024-10-01' = if (deployVoiceLive) {
  parent: account
  name: voiceModelName
  sku: {
    name: 'GlobalStandard'
    capacity: voiceModelCapacity
  }
  properties: {
    model: {
      name: voiceModelName
      format: 'OpenAI'
      version: voiceModelVersion
    }
  }
  dependsOn: [
    modelDeployment
  ]
}

@description('Foundry (AIServices) account name.')
output accountName string = account.name

@description('Foundry account resource id.')
output accountResourceId string = account.id

@description('Foundry account endpoint host.')
output accountEndpoint string = account.properties.endpoint

@description('Foundry project name.')
output projectName string = project.name

@description('Constructed Foundry project endpoint for Agent Framework (FOUNDRY_PROJECT_ENDPOINT).')
output projectEndpoint string = 'https://${account.name}.services.ai.azure.com/api/projects/${project.name}'

@description('Deployed Voice Live realtime model name (empty if not deployed).')
output voiceModelDeployment string = deployVoiceLive ? voiceModelName : ''
