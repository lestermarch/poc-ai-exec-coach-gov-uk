// Least-privilege RBAC for the coaching app's managed identity on the Foundry account.
// The data-plane role uses GUID 64702f94-c441-49e6-a78b-ef80e0188fee. Microsoft is renaming
// this role to 'Foundry User'; in many tenants it still surfaces as 'Azure AI Developer' (same
// GUID). Either way it grants the app the Foundry project data-plane access it needs.
// Voice Live additionally requires 'Cognitive Services User'.
// Ref: learn.microsoft.com/azure/ai-foundry/concepts/rbac-foundry.

metadata description = 'Role assignments granting the app identity least-privilege Foundry access.'

@description('Name of the existing Foundry (AIServices) account to scope role assignments to.')
param foundryAccountName string

@description('Principal id of the app managed identity.')
param principalId string

@description('Also grant Cognitive Services User (required by the Voice Live API).')
param enableVoiceLive bool = false

// Built-in role definition ids (stable GUIDs).
var foundryUserRoleId = '64702f94-c441-49e6-a78b-ef80e0188fee' // Foundry User / Azure AI Developer (tenant-dependent name)
var cognitiveServicesUserRoleId = 'a97b65f3-24c7-4388-baec-2e87135dc908' // Cognitive Services User

resource foundryAccount 'Microsoft.CognitiveServices/accounts@2025-04-01-preview' existing = {
  name: foundryAccountName
}

resource foundryUser 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(foundryAccount.id, principalId, foundryUserRoleId)
  scope: foundryAccount
  properties: {
    roleDefinitionId: subscriptionResourceId(
      'Microsoft.Authorization/roleDefinitions',
      foundryUserRoleId
    )
    principalId: principalId
    principalType: 'ServicePrincipal'
  }
}

resource cognitiveServicesUser 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (enableVoiceLive) {
  name: guid(foundryAccount.id, principalId, cognitiveServicesUserRoleId)
  scope: foundryAccount
  properties: {
    roleDefinitionId: subscriptionResourceId(
      'Microsoft.Authorization/roleDefinitions',
      cognitiveServicesUserRoleId
    )
    principalId: principalId
    principalType: 'ServicePrincipal'
  }
}
