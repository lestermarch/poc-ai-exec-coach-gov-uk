// Cosmos DB (serverless, keyless) for durable coaching memory — sessions, actions, messages.
// Deployed to the existing rg; the app identity (002) gets the Cosmos SQL data-plane role.
// Keyless: disableLocalAuth = true (matches the subscription policy); the backend authenticates
// with its managed identity.

metadata description = 'Cosmos DB for durable coaching sessions/actions/messages (keyless).'

targetScope = 'resourceGroup'

@description('Base name used to derive resource names.')
param baseName string = 'execcoach'

@description('Azure region.')
param location string = resourceGroup().location

@description('Principal id of the app user-assigned managed identity (from 002).')
param appIdentityPrincipalId string

@description('SQL database name.')
param databaseName string = 'execcoach'

@description('Resource tags.')
param tags object = {
  workload: 'exec-coach-poc'
}

var accountName = 'cos${baseName}${take(uniqueString(resourceGroup().id), 6)}'

resource account 'Microsoft.DocumentDB/databaseAccounts@2024-11-15' = {
  name: accountName
  location: location
  tags: tags
  kind: 'GlobalDocumentDB'
  properties: {
    databaseAccountOfferType: 'Standard'
    disableLocalAuth: true
    // Data-plane auth is keyless/AAD-only (disableLocalAuth above), so access always requires the
    // app's managed-identity SQL role — even over the public endpoint. The Container Apps
    // environment is not VNet-integrated, so it reaches Cosmos over the public endpoint; this MUST
    // stay Enabled for the POC. NOTE: a subscription policy may flip this back to Disabled; if the
    // backend starts returning Cosmos "Forbidden ... public internet" errors, re-apply with:
    //   az cosmosdb update -g <rg> -n <account> --public-network-access ENABLED
    publicNetworkAccess: 'Enabled'
    capabilities: [
      { name: 'EnableServerless' }
    ]
    consistencyPolicy: {
      defaultConsistencyLevel: 'Session'
    }
    locations: [
      {
        locationName: location
        failoverPriority: 0
        isZoneRedundant: false
      }
    ]
  }
}

resource database 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases@2024-11-15' = {
  parent: account
  name: databaseName
  properties: {
    resource: {
      id: databaseName
    }
  }
}

var containers = [
  'sessions'
  'actions'
  'messages'
]

resource sqlContainers 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2024-11-15' = [
  for c in containers: {
    parent: database
    name: c
    properties: {
      resource: {
        id: c
        partitionKey: {
          paths: [
            '/user_id'
          ]
          kind: 'Hash'
        }
      }
    }
  }
]

// Cosmos data-plane access is governed by SQL role assignments (NOT standard Azure RBAC).
// Grant the app identity the built-in Data Contributor role at the account scope.
var dataContributorRoleId = '00000000-0000-0000-0000-000000000002'

resource dataRole 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2024-11-15' = {
  parent: account
  name: guid(account.id, appIdentityPrincipalId, dataContributorRoleId)
  properties: {
    roleDefinitionId: '${account.id}/sqlRoleDefinitions/${dataContributorRoleId}'
    principalId: appIdentityPrincipalId
    scope: account.id
  }
}

@description('Cosmos account endpoint (COSMOS_ENDPOINT).')
output cosmosEndpoint string = account.properties.documentEndpoint

@description('Cosmos database name.')
output cosmosDatabase string = databaseName
