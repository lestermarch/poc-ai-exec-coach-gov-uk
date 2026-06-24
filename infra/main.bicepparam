// Example parameters: Sweden Central, keyless, demo (no real data).
using './main.bicep'

param baseName = 'execcoach'
param location = 'swedencentral'
param modelName = 'gpt-4o'
param modelVersion = '2024-11-20'
param modelSkuName = 'GlobalStandard'
param modelCapacity = 30
param enableVoiceLive = true
param deployVoiceLive = true
