# Azure リソース作成用 Bicep パラメーターファイル

# 開発環境用パラメーター
param baseName = 'fx-trading-dev'
param environment = 'dev'
param location = 'Japan East'
param appServicePlanSku = 'Y1'  # Consumption plan for development
param sqlAdminPassword = 'P@ssw0rd123!'  # 実際の運用では Azure Key Vault を使用すること