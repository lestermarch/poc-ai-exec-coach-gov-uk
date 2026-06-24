// Executive Coaching Agent — Foundry infrastructure entry point (resource-group scoped).
//
// Provisions: a user-assigned managed identity, Azure AI Foundry (account + project + model
// deployment, KEYLESS), and least-privilege RBAC for the identity.
//
// Verify:  az bicep build --file infra/main.bicep
//          az deployment group validate -g <rg> -f infra/main.bicep -p infra/main.bicepparam
//
// No keys are output or stored (Constitution VII); the account is keyless (disableLocalAuth),
// which this subscription also enforces by policy. Default region Sweden Central (model
// availability); region is allow-listed — UK West is intentionally excluded.

targetScope = 'resourceGroup'

metadata description = 'Azure AI Foundry platform for the Executive Coaching Agent POC (keyless).'

@description('Base name used to derive all resource names (3-16 chars, lowercase/digits).')
@minLength(3)
@maxLength(16)
param baseName string = 'execcoach'

@description('Deployment region. Allow-listed to Foundry-supported regions; default Sweden Central.')
@allowed([
  'swedencentral'
  'uksouth'
])
param location string = 'swedencentral'

@description('Model deployment name.')
param modelName string = 'gpt-4o'

@description('Model version.')
param modelVersion string = '2024-11-20'

@description('Model deployment SKU name.')
param modelSkuName string = 'GlobalStandard'

@description('Model deployment capacity (TPM, thousands).')
param modelCapacity int = 30

@description('Grant the app identity the Voice Live role (Cognitive Services User) too.')
param enableVoiceLive bool = false

@description('Deploy a realtime model (gpt-realtime) for Voice Live.')
param deployVoiceLive bool = false

@description('Resource tags applied to all resources.')
param tags object = {
  workload: 'exec-coach-poc'
  dataClassification: 'demo-no-real-data'
}

// Globally-unique-ish account name (customSubDomainName must be globally unique).
var accountName = 'ai${baseName}${take(uniqueString(resourceGroup().id), 6)}'
var projectName = '${baseName}-proj'

module identity 'modules/identity.bicep' = {
  name: 'app-identity'
  params: {
    name: 'id-${baseName}'
    location: location
    tags: tags
  }
}

module foundry 'modules/foundry.bicep' = {
  name: 'foundry'
  params: {
    accountName: accountName
    projectName: projectName
    location: location
    modelName: modelName
    modelVersion: modelVersion
    modelSkuName: modelSkuName
    modelCapacity: modelCapacity
    deployVoiceLive: deployVoiceLive
    tags: tags
  }
}

module rbac 'modules/rbac.bicep' = {
  name: 'app-rbac'
  params: {
    foundryAccountName: foundry.outputs.accountName
    principalId: identity.outputs.principalId
    enableVoiceLive: enableVoiceLive
  }
}

@description('Foundry project endpoint for the app (FOUNDRY_PROJECT_ENDPOINT).')
output foundryProjectEndpoint string = foundry.outputs.projectEndpoint

@description('Foundry (AIServices) account name.')
output foundryAccountName string = foundry.outputs.accountName

@description('Foundry project name.')
output foundryProjectName string = foundry.outputs.projectName

@description('Voice Live realtime model deployment name (empty if not deployed).')
output voiceModelDeployment string = foundry.outputs.voiceModelDeployment

@description('App managed-identity principal id (no secrets are emitted).')
output appIdentityPrincipalId string = identity.outputs.principalId

@description('App managed-identity client id (for token requests, AZURE_CLIENT_ID).')
output appIdentityClientId string = identity.outputs.clientId
