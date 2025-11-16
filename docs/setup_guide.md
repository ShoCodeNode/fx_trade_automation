# セットアップガイド

## 1. 事前準備

### 必要なアカウント
- **OANDA Practice Account**: [こちら](https://www.oanda.com/jp-jp/trading/account/)で作成
- **Azure アカウント**: SQL Databaseと Azure Functions用
- **GitHub Personal Access Token**: AI機能用

### 必要なソフトウェア
- Python 3.8以上
- MetaTrader 5（シグナル実行用）
- Azure CLI（Azure リソース管理用）

## 2. プロジェクト設定

### 環境変数の設定
```bash
# .envファイルを作成
cp config/.env.example config/.env

# エディタで.envファイルを編集
notepad config/.env
```

### 必須設定項目
```env
# OANDA API（必須）
OANDA_API_KEY=your_oanda_api_key
OANDA_ACCOUNT_ID=your_account_id

# GitHub Token（AI機能用、推奨）
GITHUB_TOKEN=your_github_token

# Azure SQL Database（オプション、本格運用時は推奨）
AZURE_SQL_SERVER=your_server.database.windows.net
AZURE_SQL_DATABASE=fx_trading_db
AZURE_SQL_USERNAME=your_username
AZURE_SQL_PASSWORD=your_password
```

## 3. 依存関係のインストール

```bash
# 仮想環境を作成（推奨）
python -m venv venv
venv\\Scripts\\activate

# 依存関係をインストール
pip install -r requirements.txt

# 注意: --pre フラグが必要
pip install agent-framework-azure-ai --pre
```

## 4. システムテスト

### 接続テスト
```bash
# 基本的な接続テスト
python test_system.py

# 詳細なワークフローテスト
python test_system.py --workflow
```

### 期待される結果
```
=== システム接続テスト開始 ===
1. 設定検証
  ✓ 設定OK
2. OANDA API接続テスト
  ✓ OANDA API接続OK
  アカウント残高: 100000.0 USD
3. データベース接続テスト
  ✓ データベース接続OK
  ✓ テーブル作成/確認OK
4. データ取得テスト
  ✓ データ取得OK (5件)
5. AI機能テスト
  ✓ AI Agent初期化OK
=== テスト結果サマリー ===
合格: 5/5 テスト
🎉 全テストに合格しました！システム準備完了。
```

## 5. 機械学習モデルの訓練

### 初回データ収集と訓練
```bash
# モデルを訓練（初回セットアップ時に実行）
python train_models.py --mode train

# 予測テスト
python train_models.py --mode test
```

## 6. システム実行

### 開発モード（手動実行）
```bash
# メインシステムを開始
python main.py
```

### Azure Functions（本格運用）
```bash
# Azure Functions用
cd azure_functions
func start
```

## 7. 監視とメンテナンス

### ログの確認
```bash
# リアルタイムログ監視
Get-Content logs\\fx_trading.log -Wait -Tail 50
```

### データベースの監視
- Azure Portal でSQL Databaseのメトリクスを確認
- 定期的なデータクリーンアップスクリプトを実行

## 8. トラブルシューティング

### よくある問題

#### OANDA API接続エラー
```
解決方法:
1. API キーとアカウントIDを再確認
2. Practice環境のURLを使用しているか確認
3. アカウントの有効性を確認
```

#### データベース接続エラー
```
解決方法:
1. 接続文字列を確認
2. ファイアウォール設定を確認
3. Azure SQL Databaseサービスの状態確認
```

#### AI機能エラー
```
解決方法:
1. GitHub Tokenの有効性確認
2. インターネット接続確認
3. モデルIDの正確性確認
```

## 9. セキュリティ注意事項

### API キーの管理
- `.env`ファイルをgitignoreに追加
- 本番環境では環境変数またはKey Vaultを使用
- 定期的なAPI キーの更新

### データベースセキュリティ
- 強固なパスワードを使用
- VPNまたはプライベートエンドポイントの使用を検討
- 定期的なバックアップの実施

## 10. 運用上の推奨事項

### リスク管理
- 小さなロットサイズから開始
- ストップロスの設定は必須
- 定期的な収益性の評価

### パフォーマンス監視
- 予測精度の定期的な評価
- モデルの再訓練スケジュール
- システムリソースの監視

---

## サポート

問題が発生した場合：
1. `test_system.py`で基本機能を確認
2. ログファイルでエラーの詳細を確認
3. 設定ファイルの各項目を再確認