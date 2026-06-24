// Azure Container Registry for the coaching app images, plus AcrPull for the app identity.
// Deployed first; images are pushed via `az acr build`; then hosting.bicep deploys the apps.

metadata description = 'Container registry + AcrPull for the Executive Coaching app.'

targetScope = 'resourceGroup'

@description('Base name used to derive resource names.')
param baseName string = 'execcoach'

@description('Azure region.')
param location string = resourceGroup().location

@description('Principal id of the app user-assigned managed identity (from 002).')
param appIdentityPrincipalId string

@description('Resource tags.')
param tags object = {
  workload: 'exec-coach-poc'
}

var acrName = 'acr${baseName}${take(uniqueString(resourceGroup().id), 6)}'

resource acr 'Microsoft.ContainerRegistry/registries@2023-11-01-preview' = {
  name: acrName
  location: location
  tags: tags
  sku: {
    name: 'Basic'
  }
  properties: {
    adminUserEnabled: false
  }
}

// AcrPull for the app identity (the container apps pull images using the managed identity).
var acrPullRoleId = '7f951dda-4ed3-4680-a7ca-43fe172d538d'

resource acrPull 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(acr.id, appIdentityPrincipalId, acrPullRoleId)
  scope: acr
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', acrPullRoleId)
    principalId: appIdentityPrincipalId
    principalType: 'ServicePrincipal'
  }
}

@description('ACR name (for az acr build).')
output acrName string = acr.name

@description('ACR login server.')
output acrLoginServer string = acr.properties.loginServer
