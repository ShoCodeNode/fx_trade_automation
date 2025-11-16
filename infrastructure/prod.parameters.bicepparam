# Azure リソース作成用 Bicep パラメーターファイル

# 本番環境用パラメーター
param baseName = 'fx-trading-prod'
param environment = 'production'
param location = 'Japan East'
param appServicePlanSku = 'EP1'  # Elastic Premium plan for production
param sqlAdminPassword = 'SecureP@ssw0rd456!'  # 実際の運用では Azure Key Vault を使用すること