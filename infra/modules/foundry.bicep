// Provisions Azure AI Foundry (account + project + model deployment + Agent Service capability
// hosts + associated thread/vector/storage resources) via the pinned AVM pattern module.
//
// Pinned: avm/ptn/ai-ml/ai-foundry:0.7.0 (no floating versions — FR-003).
// Resource model + decisions: specs/002-foundry-infrastructure/research.md (D2).

metadata description = 'Azure AI Foundry account/project/agent service via AVM pattern module.'

@description('Base name used to derive resource names.')
param baseName string

@description('Azure region.')
param location string

@description('Project display name.')
param projectDisplayName string = 'Executive Coaching Project'

@description('Model deployment name (e.g. gpt-4o).')
param modelName string = 'gpt-4o'

@description('Model version.')
param modelVersion string = '2024-11-20'

@description('Model deployment SKU name.')
param modelSkuName string = 'GlobalStandard'

@description('Model deployment capacity (TPM, in thousands).')
param modelCapacity int = 30

@description('''
Disable local (API key) auth. Ideal value is true (Constitution VII), but the Agent Service
capability host currently requires false (platform limitation, mid-2026). See plan Complexity
Tracking. Default false to keep Agent Service functional with compensating controls.
''')
param disableLocalAuth bool = false

@description('Provision Agent Service capability hosts + associated resources (Storage, Cosmos, AI Search).')
param enableAgentService bool = true

@description('Resource tags.')
param tags object = {}

module aiFoundry 'br/public:avm/ptn/ai-ml/ai-foundry:0.7.0' = {
  name: 'avm-ai-foundry'
  params: {
    baseName: baseName
    location: location
    tags: tags
    includeAssociatedResources: enableAgentService
    aiModelDeployments: [
      {
        name: modelName
        model: {
          format: 'OpenAI'
          name: modelName
          version: modelVersion
        }
        sku: {
          name: modelSkuName
          capacity: modelCapacity
        }
      }
    ]
    aiFoundryConfiguration: {
      allowProjectManagement: true
      disableLocalAuth: disableLocalAuth
      createCapabilityHosts: enableAgentService
      project: {
        name: '${baseName}-project'
        displayName: projectDisplayName
      }
    }
  }
}

@description('Foundry (AIServices) account name.')
output accountName string = aiFoundry.outputs.aiServicesName

@description('Foundry account resource id.')
output accountResourceId string = resourceId('Microsoft.CognitiveServices/accounts', aiFoundry.outputs.aiServicesName)

@description('Foundry project name.')
output projectName string = aiFoundry.outputs.aiProjectName
