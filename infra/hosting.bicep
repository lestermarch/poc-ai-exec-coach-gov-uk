// Container Apps hosting for the Executive Coaching app: a backend (FastAPI) with the app managed
// identity attached for keyless Foundry access, and a public frontend (Express/GDS) that talks to
// the backend over internal ingress. Deploy AFTER registry.bicep + `az acr build`.

metadata description = 'Azure Container Apps hosting for the Executive Coaching app.'

targetScope = 'resourceGroup'

@description('Base name used to derive resource names.')
param baseName string = 'execcoach'

@description('Azure region.')
param location string = resourceGroup().location

@description('Name of the existing user-assigned managed identity (from 002).')
param appIdentityName string

@description('ACR login server (from registry.bicep output).')
param acrLoginServer string

@description('Backend image (e.g. <acr>/exec-coach-backend:latest).')
param backendImage string

@description('Frontend image (e.g. <acr>/exec-coach-frontend:latest).')
param frontendImage string

@description('Foundry project endpoint for the backend (live agent). Empty = offline echo.')
param foundryProjectEndpoint string

@description('Foundry account-root endpoint for Voice Live.')
param foundryVoiceLiveEndpoint string = ''

@description('Chat model deployment name.')
param foundryAgentModel string = 'gpt-4o'

@description('Voice Live realtime model name.')
param foundryVoiceModel string = 'gpt-realtime'

@description('Cosmos DB endpoint for durable memory (empty = in-memory store).')
param cosmosEndpoint string = ''

@description('Cosmos DB database name.')
param cosmosDatabase string = 'execcoach'

@description('Session secret for the frontend (server-side session).')
@secure()
param sessionSecret string

@description('Resource tags.')
param tags object = {
  workload: 'exec-coach-poc'
}

resource appIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' existing = {
  name: appIdentityName
}

resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'log-${baseName}'
  location: location
  tags: tags
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
  }
}

resource env 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: 'cae-${baseName}'
  location: location
  tags: tags
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logAnalytics.properties.customerId
        sharedKey: logAnalytics.listKeys().primarySharedKey
      }
    }
  }
}

// --- Backend (FastAPI) — internal ingress; managed identity for keyless Foundry ---
resource backend 'Microsoft.App/containerApps@2024-03-01' = {
  name: 'ca-${baseName}-backend'
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${appIdentity.id}': {}
    }
  }
  properties: {
    managedEnvironmentId: env.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: false
        targetPort: 8000
        transport: 'auto'
      }
      registries: [
        {
          server: acrLoginServer
          identity: appIdentity.id
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'backend'
          image: backendImage
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          env: [
            { name: 'FOUNDRY_PROJECT_ENDPOINT', value: foundryProjectEndpoint }
            { name: 'FOUNDRY_AGENT_MODEL', value: foundryAgentModel }
            { name: 'FOUNDRY_VOICE_LIVE_ENDPOINT', value: foundryVoiceLiveEndpoint }
            { name: 'FOUNDRY_VOICE_MODEL', value: foundryVoiceModel }
            // The container authenticates to Foundry + Cosmos with this user-assigned identity.
            { name: 'AZURE_CLIENT_ID', value: appIdentity.properties.clientId }
            { name: 'COSMOS_ENDPOINT', value: cosmosEndpoint }
            { name: 'COSMOS_DATABASE', value: cosmosDatabase }
          ]
        }
      ]
      scale: {
        minReplicas: 1
        maxReplicas: 2
      }
    }
  }
}

// --- Frontend (Express/GDS) — public ingress; talks to the backend internally ---
resource frontend 'Microsoft.App/containerApps@2024-03-01' = {
  name: 'ca-${baseName}-frontend'
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${appIdentity.id}': {}
    }
  }
  properties: {
    managedEnvironmentId: env.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true
        targetPort: 3000
        transport: 'auto'
      }
      registries: [
        {
          server: acrLoginServer
          identity: appIdentity.id
        }
      ]
      secrets: [
        {
          name: 'session-secret'
          value: sessionSecret
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'frontend'
          image: frontendImage
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          env: [
            { name: 'API_BASE_URL', value: 'https://${backend.properties.configuration.ingress.fqdn}' }
            { name: 'SESSION_SECRET', secretRef: 'session-secret' }
            { name: 'SERVICE_NAME', value: 'Executive Coaching' }
            { name: 'PORT', value: '3000' }
          ]
        }
      ]
      scale: {
        minReplicas: 1
        maxReplicas: 2
      }
    }
  }
}

@description('Public URL of the frontend.')
output frontendUrl string = 'https://${frontend.properties.configuration.ingress.fqdn}'

@description('Internal backend FQDN.')
output backendFqdn string = backend.properties.configuration.ingress.fqdn
