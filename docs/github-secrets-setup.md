# GitHub Actions Secrets Setup Guide

このドキュメントでは、FX自動取引システムのCI/CDパイプラインに必要なGitHub Secretsの設定方法を説明します。

## 必要なSecrets一覧

### Azure認証関連

1. **AZURE_CREDENTIALS**
   ```json
   {
     "clientId": "your-client-id",
     "clientSecret": "your-client-secret",
     "subscriptionId": "your-subscription-id",
     "tenantId": "your-tenant-id"
   }
   ```

2. **AZURE_SUBSCRIPTION_ID**
   - Azureサブスクリプション ID

3. **AZURE_RESOURCE_GROUP**
   - デプロイ先のリソースグループ名

4. **AZURE_CLIENT_ID**
   - サービスプリンシパルのクライアント ID

5. **AZURE_CLIENT_SECRET**
   - サービスプリンシパルのクライアントシークレット

6. **AZURE_TENANT_ID**
   - Azure Active DirectoryのテナントID

### データベース関連

7. **SQL_ADMIN_PASSWORD**
   - Azure SQL Databaseの管理者パスワード

8. **AZURE_SQL_CONNECTION_STRING**
   - Azure SQL Databaseの接続文字列
   - 例: `Server=tcp:your-server.database.windows.net,1433;Initial Catalog=fx-trading-db;Persist Security Info=False;User ID=sqladmin;Password=your-password;MultipleActiveResultSets=False;Encrypt=True;TrustServerCertificate=False;Connection Timeout=30;`

### ストレージ関連

9. **AZURE_STORAGE_ACCOUNT**
   - Azure Storage アカウント名

10. **AZURE_STORAGE_KEY**
    - Azure Storage アクセスキー

### OANDA API関連

11. **OANDA_API_KEY**
    - OANDA APIキー（本番環境用）

12. **OANDA_ACCOUNT_ID**
    - OANDA アカウントID（本番環境用）

13. **TEST_OANDA_API_KEY**
    - OANDA APIキー（テスト環境用）

14. **TEST_OANDA_ACCOUNT_ID**
    - OANDA アカウントID（テスト環境用）

### GitHub関連

15. **GITHUB_TOKEN**
    - AI Agentが使用するGitHubトークン
    - Personal Access Tokenまたは組織のトークン

### Functions関連

16. **AZURE_FUNCTIONAPP_NAME**
    - デプロイするFunction Appの名前

## Secretsの設定手順

### 1. GitHub Secretsの設定

1. GitHubリポジトリのページを開く
2. `Settings` タブをクリック
3. 左メニューから `Secrets and variables` > `Actions` を選択
4. `New repository secret` をクリック
5. Secret名と値を入力して `Add secret` をクリック

### 2. Azure サービスプリンシパルの作成

```bash
# Azure CLIでサービスプリンシパルを作成
az ad sp create-for-rbac --name "fx-trading-github-actions" --role contributor --scopes /subscriptions/{subscription-id} --sdk-auth
```

出力されたJSONをそのまま `AZURE_CREDENTIALS` に設定します。

### 3. Azure SQL Database接続文字列の取得

```bash
# Azure ポータルまたはCLIで接続文字列を取得
az sql db show-connection-string --server {server-name} --name {database-name} --client sqlcmd
```

### 4. OANDA API認証情報の取得

1. [OANDA Developer Portal](https://developer.oanda.com/) にアクセス
2. アカウントでログイン
3. APIキーとアカウントIDを取得

### 5. GitHub Personal Access Tokenの作成

1. GitHub > Settings > Developer settings > Personal access tokens
2. `Generate new token (classic)` をクリック
3. 必要な権限を選択：
   - `repo` (リポジトリへのフルアクセス)
   - `workflow` (GitHub Actionsワークフローの更新)

## 環境別設定

### Development環境
- テスト用のOANDA練習アカウントを使用
- 小さなAzureリソース（Basic SKU等）を使用

### Staging環境
- 本番に近い設定でテスト
- 本番データの一部を使用

### Production環境
- 本番用のOANDAライブアカウント
- 高可用性Azureリソース設定

## セキュリティのベストプラクティス

1. **最小権限の原則**
   - 必要最小限の権限のみ付与

2. **定期的なローテーション**
   - APIキーとパスワードは定期的に更新

3. **環境分離**
   - 開発・テスト・本番環境で異なる認証情報を使用

4. **監査ログ**
   - Secretsの使用状況を定期的に確認

## トラブルシューティング

### よくある問題

1. **Azure認証エラー**
   - サービスプリンシパルの権限を確認
   - テナントIDが正しいことを確認

2. **データベース接続エラー**
   - ファイアウォール設定を確認
   - 接続文字列の形式を確認

3. **OANDA API エラー**
   - APIキーの有効性を確認
   - 練習環境と本番環境の設定を確認

### デバッグ方法

```bash
# GitHub Actions でのデバッグ用環境変数
ACTIONS_RUNNER_DEBUG=true
ACTIONS_STEP_DEBUG=true
```

## 参考リンク

- [GitHub Actions Secrets Documentation](https://docs.github.com/en/actions/security-guides/encrypted-secrets)
- [Azure Service Principal Documentation](https://docs.microsoft.com/en-us/azure/active-directory/develop/app-objects-and-service-principals)
- [OANDA API Documentation](https://developer.oanda.com/rest-live-v20/introduction/)