// User-assigned managed identity for the coaching application.
// The app uses this identity to authenticate to Foundry with NO keys (Constitution VII).

metadata description = 'User-assigned managed identity for the Executive Coaching app.'

@description('Name of the user-assigned managed identity.')
param name string

@description('Azure region.')
param location string

@description('Resource tags.')
param tags object = {}

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: name
  location: location
  tags: tags
}

@description('Principal (object) id of the managed identity, for role assignments.')
output principalId string = identity.properties.principalId

@description('Resource id of the managed identity.')
output resourceId string = identity.id

@description('Client id of the managed identity, for the app to request tokens.')
output clientId string = identity.properties.clientId
