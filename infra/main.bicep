// Executive Coaching Agent — Foundry infrastructure entry point (resource-group scoped).
//
// Provisions: a user-assigned managed identity, Azure AI Foundry (account/project/model/
// Agent Service via AVM), and least-privilege RBAC for the identity.
//
// Verify:  az bicep build --file infra/main.bicep
//          az deployment group validate -g <rg> -f infra/main.bicep -p infra/main.bicepparam
//
// No keys are output or stored (Constitution VII). Default region Sweden Central (model
// availability); region is allow-listed — UK West is intentionally excluded.

targetScope = 'resourceGroup'

metadata description = 'Azure AI Foundry platform for the Executive Coaching Agent POC.'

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

@description('Model deployment capacity (TPM, thousands).')
param modelCapacity int = 30

@description('Grant the app identity the Voice Live role (Cognitive Services User) too.')
param enableVoiceLive bool = false

@description('Provision Agent Service capability hosts + associated resources.')
param enableAgentService bool = true

@description('''
Disable local (key) auth. Ideal is true; Agent Service capability hosts currently require false
(documented exception — see plan Complexity Tracking).
''')
param disableLocalAuth bool = false

@description('Resource tags applied to all resources.')
param tags object = {
  workload: 'exec-coach-poc'
  dataClassification: 'demo-no-real-data'
}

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
    baseName: baseName
    location: location
    modelName: modelName
    modelVersion: modelVersion
    modelCapacity: modelCapacity
    enableAgentService: enableAgentService
    disableLocalAuth: disableLocalAuth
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
output foundryAccountName string = foundry.outputs.accountName

@description('Foundry project name.')
output foundryProjectName string = foundry.outputs.projectName

@description('App managed-identity principal id (no secrets are emitted).')
output appIdentityPrincipalId string = identity.outputs.principalId

@description('App managed-identity client id (for token requests).')
output appIdentityClientId string = identity.outputs.clientId
