"""システムテスト用スクリプト"""

import asyncio
import logging
import sys
import os

# プロジェクトパスを追加
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.logger import setup_logging
from config.settings import settings
from src.database import db_manager
from src.oanda_client import oanda_client

async def test_connections():
    """各システムコンポーネントの接続テスト"""
    
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("=== システム接続テスト開始 ===")
    
    test_results = {}
    
    # 1. 設定の検証
    logger.info("1. 設定検証")
    validation = settings.validate_settings()
    test_results['settings'] = validation['is_valid']
    
    if validation['is_valid']:
        logger.info("  ✓ 設定OK")
    else:
        logger.error(f"  ✗ 設定エラー: {validation['errors']}")
    
    for warning in validation['warnings']:
        logger.warning(f"  ⚠ {warning}")
    
    # 2. OANDA API接続テスト
    logger.info("2. OANDA API接続テスト")
    try:
        oanda_connected = oanda_client.validate_connection()
        test_results['oanda'] = oanda_connected
        
        if oanda_connected:
            logger.info("  ✓ OANDA API接続OK")
            
            # アカウント情報を取得
            account_info = oanda_client.get_account_summary()
            if account_info:
                logger.info(f"  アカウント残高: {account_info.get('balance', 'N/A')} {account_info.get('currency', 'N/A')}")
        else:
            logger.error("  ✗ OANDA API接続失敗")
    except Exception as e:
        test_results['oanda'] = False
        logger.error(f"  ✗ OANDA APIエラー: {str(e)}")
    
    # 3. データベース接続テスト
    logger.info("3. データベース接続テスト")
    try:
        if settings.AZURE_SQL_SERVER:
            db_connected = db_manager.connect()
            test_results['database'] = db_connected
            
            if db_connected:
                logger.info("  ✓ データベース接続OK")
                
                # テーブル作成テスト
                table_created = db_manager.create_tables()
                if table_created:
                    logger.info("  ✓ テーブル作成/確認OK")
                
                db_manager.close_connection()
            else:
                logger.error("  ✗ データベース接続失敗")
        else:
            test_results['database'] = False
            logger.warning("  ⚠ データベース設定なし")
    except Exception as e:
        test_results['database'] = False
        logger.error(f"  ✗ データベースエラー: {str(e)}")
    
    # 4. データ取得テスト
    logger.info("4. データ取得テスト")
    try:
        if test_results.get('oanda', False):
            # 少量のテストデータを取得
            test_data = oanda_client.get_historical_data("EUR_USD", "H1", 5)
            
            if not test_data.empty:
                logger.info(f"  ✓ データ取得OK ({len(test_data)}件)")
                test_results['data_collection'] = True
            else:
                logger.error("  ✗ データ取得失敗")
                test_results['data_collection'] = False
        else:
            test_results['data_collection'] = False
            logger.warning("  ⚠ OANDA接続なしのためスキップ")
    except Exception as e:
        test_results['data_collection'] = False
        logger.error(f"  ✗ データ取得エラー: {str(e)}")
    
    # 5. AI機能テスト
    logger.info("5. AI機能テスト")
    try:
        if settings.GITHUB_TOKEN:
            from ml_engine.prediction_engine import prediction_engine
            
            # AI Agent初期化チェック
            if prediction_engine.agent:
                logger.info("  ✓ AI Agent初期化OK")
                test_results['ai'] = True
            else:
                logger.warning("  ⚠ AI Agent初期化失敗")
                test_results['ai'] = False
        else:
            test_results['ai'] = False
            logger.warning("  ⚠ GitHub Token未設定")
    except Exception as e:
        test_results['ai'] = False
        logger.error(f"  ✗ AI機能エラー: {str(e)}")
    
    # 結果サマリー
    logger.info("=== テスト結果サマリー ===")
    total_tests = len(test_results)
    passed_tests = sum(test_results.values())
    
    logger.info(f"合格: {passed_tests}/{total_tests} テスト")
    
    for test_name, result in test_results.items():
        status = "✓" if result else "✗"
        logger.info(f"  {status} {test_name}")
    
    if passed_tests == total_tests:
        logger.info("🎉 全テストに合格しました！システム準備完了。")
        return True
    else:
        logger.warning("⚠️ 一部のテストが失敗しました。設定を確認してください。")
        return False

async def test_sample_workflow():
    """サンプルワークフローのテスト"""
    
    logger = logging.getLogger(__name__)
    logger.info("=== サンプルワークフロー テスト ===")
    
    try:
        # 1. データ収集
        logger.info("1. サンプルデータ収集")
        collected_data = oanda_client.collect_data_for_instruments(
            instruments_list=["EUR_USD"],
            granularities=["H1"],
            count=50
        )
        
        if collected_data:
            logger.info(f"  ✓ データ収集完了: {len(collected_data)}件")
            
            # 2. データ保存（データベースが利用可能な場合）
            if db_manager.connect():
                logger.info("2. データ保存テスト")
                success = db_manager.insert_forex_data(collected_data[:10])  # 最初の10件のみ
                
                if success:
                    logger.info("  ✓ データ保存OK")
                else:
                    logger.error("  ✗ データ保存失敗")
                
                db_manager.close_connection()
        else:
            logger.error("  ✗ データ収集失敗")
        
        # 3. 特徴量エンジニアリングテスト
        logger.info("3. 特徴量エンジニアリングテスト")
        try:
            from ml_engine.feature_engineering import feature_engineer
            import pandas as pd
            
            # サンプルデータで特徴量作成をテスト
            if collected_data:
                df = pd.DataFrame(collected_data[:20])  # 最初の20件
                processed_df = feature_engineer.process_features(df)
                
                if not processed_df.empty:
                    logger.info(f"  ✓ 特徴量生成OK: {processed_df.shape}")
                else:
                    logger.error("  ✗ 特徴量生成失敗")
        except Exception as e:
            logger.error(f"  ✗ 特徴量エンジニアリングエラー: {str(e)}")
        
        logger.info("=== サンプルワークフロー テスト完了 ===")
        
    except Exception as e:
        logger.error(f"ワークフローテストエラー: {str(e)}")

def main():
    """メイン実行"""
    
    import argparse
    
    parser = argparse.ArgumentParser(description='FX Trading System Test')
    parser.add_argument('--workflow', action='store_true',
                       help='サンプルワークフローテストも実行')
    
    args = parser.parse_args()
    
    async def run():
        # 基本接続テスト
        success = await test_connections()
        
        # ワークフローテスト（要求された場合）
        if args.workflow and success:
            await test_sample_workflow()
    
    asyncio.run(run())

if __name__ == "__main__":
    main()