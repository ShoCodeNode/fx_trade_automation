"""機械学習モデルのトレーニング実行スクリプト"""

import asyncio
import logging
import sys
import os
from datetime import datetime, timedelta

# プロジェクトパスを追加
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.logger import setup_logging
from config.settings import settings
from src.database import db_manager
from ml_engine.feature_engineering import feature_engineer
from ml_engine.ml_trainer_fixed import ml_trainer

async def train_models():
    """全通貨ペア・タイムフレームでモデルをトレーニング"""
    
    # ログ設定
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("=== 機械学習モデル トレーニング開始 ===")
    
    try:
        # データベース接続
        if not db_manager.connect():
            logger.error("データベース接続に失敗")
            return
        
        # 訓練対象の通貨ペアとタイムフレーム
        currency_pairs = ["EUR_USD", "GBP_USD", "USD_JPY", "USD_CHF", "AUD_USD"]
        timeframes = ["H1", "H4"]
        
        training_results = {}
        
        for currency_pair in currency_pairs:
            for timeframe in timeframes:
                try:
                    logger.info(f"モデル訓練開始: {currency_pair} ({timeframe})")
                    
                    # データを取得（過去1000件）
                    df = db_manager.get_latest_forex_data(currency_pair, timeframe, limit=1000)
                    
                    if df.empty:
                        logger.warning(f"データなし: {currency_pair} ({timeframe})")
                        continue
                    
                    if len(df) < 200:
                        logger.warning(f"データ不足: {currency_pair} ({timeframe}) - {len(df)}件")
                        continue
                    
                    # 訓練データを準備
                    X, y, feature_columns = ml_trainer.prepare_data(df, target_column='Future_Direction_1')
                    
                    logger.info(f"訓練データ準備完了: {X.shape}")
                    
                    # 分類モデルを訓練
                    classification_results = ml_trainer.train_classification_models(
                        X, y, currency_pair, timeframe
                    )
                    
                    training_results[f"{currency_pair}_{timeframe}"] = classification_results
                    
                    logger.info(f"モデル訓練完了: {currency_pair} ({timeframe})")
                    logger.info(f"最良モデル: {classification_results['best_model']}")
                    
                    # 結果をログ出力
                    for model_name, metrics in classification_results['results'].items():
                        logger.info(f"  {model_name}: F1={metrics['f1']:.4f}, Accuracy={metrics['accuracy']:.4f}")
                    
                except Exception as e:
                    logger.error(f"訓練エラー: {currency_pair} ({timeframe}) - {str(e)}")
                    continue
        
        # 訓練結果のサマリーを出力
        logger.info("=== 訓練結果サマリー ===")
        successful_models = len(training_results)
        total_combinations = len(currency_pairs) * len(timeframes)
        
        logger.info(f"成功: {successful_models}/{total_combinations} モデル")
        
        for model_key, results in training_results.items():
            logger.info(f"{model_key}: {results['best_model']} (F1: {max([r['f1'] for r in results['results'].values()]):.4f})")
        
        logger.info("=== 機械学習モデル トレーニング完了 ===")
        
    except Exception as e:
        logger.error(f"訓練プロセスエラー: {str(e)}")
    
    finally:
        db_manager.close_connection()

async def test_predictions():
    """訓練済みモデルで予測テストを実行"""
    
    logger = logging.getLogger(__name__)
    logger.info("=== 予測テスト開始 ===")
    
    try:
        from ml_engine.prediction_engine import prediction_engine
        
        # テスト用通貨ペア
        test_pairs = ["EUR_USD", "GBP_USD", "USD_JPY"]
        
        for currency_pair in test_pairs:
            try:
                logger.info(f"予測テスト: {currency_pair}")
                
                prediction_result = await prediction_engine.generate_comprehensive_prediction(
                    currency_pair=currency_pair,
                    timeframe="H1"
                )
                
                if 'error' in prediction_result:
                    logger.error(f"予測エラー: {currency_pair} - {prediction_result['error']}")
                else:
                    logger.info(f"予測結果: {currency_pair}")
                    logger.info(f"  推奨: {prediction_result['final_recommendation']}")
                    logger.info(f"  信頼度: {prediction_result['confidence_score']:.4f}")
                    
                    if 'ml_prediction' in prediction_result:
                        ml_pred = prediction_result['ml_prediction']
                        logger.info(f"  ML予測: {ml_pred.get('direction', 'N/A')} (信頼度: {ml_pred.get('confidence', 0):.4f})")
                    
                    if 'ai_prediction' in prediction_result:
                        ai_pred = prediction_result['ai_prediction']
                        if 'error' not in ai_pred:
                            logger.info(f"  AI予測: {ai_pred.get('recommendation', 'N/A')} (信頼度: {ai_pred.get('confidence', 0):.4f})")
                
            except Exception as e:
                logger.error(f"予測テストエラー: {currency_pair} - {str(e)}")
        
        logger.info("=== 予測テスト完了 ===")
        
    except Exception as e:
        logger.error(f"予測テストプロセスエラー: {str(e)}")

def main():
    """メイン実行関数"""
    
    import argparse
    
    parser = argparse.ArgumentParser(description='FX Trading ML Model Trainer')
    parser.add_argument('--mode', choices=['train', 'test', 'both'], default='both',
                       help='実行モード: train=訓練のみ, test=テストのみ, both=両方')
    
    args = parser.parse_args()
    
    async def run():
        if args.mode in ['train', 'both']:
            await train_models()
        
        if args.mode in ['test', 'both']:
            await test_predictions()
    
    asyncio.run(run())

if __name__ == "__main__":
    main()