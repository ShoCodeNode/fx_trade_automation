"""メイン実行スクリプト - データ収集からシグナル生成まで"""

import asyncio
import logging
import schedule
import time
from datetime import datetime, timedelta
from typing import List
import sys
import os

# プロジェクトパスを追加
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# ログ設定を最初に実行
from src.logger import setup_logging

# 各モジュールをインポート
from config.settings import settings
from src.database import db_manager
from src.oanda_client import oanda_client
from ml_engine.prediction_engine import prediction_engine
from mt5_connector.mt5_client import signal_generator

class FXTradingSystem:
    """FX自動取引システムのメインクラス"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.running = False
        
    async def initialize_system(self) -> bool:
        """システムを初期化"""
        try:
            self.logger.info("=== FX自動取引システム初期化開始 ===")
            
            # 設定の検証
            validation = settings.validate_settings()
            if not validation['is_valid']:
                self.logger.error(f"設定エラー: {validation['errors']}")
                return False
            
            if validation['warnings']:
                for warning in validation['warnings']:
                    self.logger.warning(warning)
            
            # OANDA API接続テスト
            if not oanda_client.validate_connection():
                self.logger.error("OANDA API接続に失敗しました")
                return False
            
            # データベース接続テスト
            if not db_manager.connect():
                self.logger.error("データベース接続に失敗しました")
                return False
            
            # テーブルを作成
            db_manager.create_tables()
            db_manager.close_connection()
            
            self.logger.info("=== システム初期化完了 ===")
            return True
            
        except Exception as e:
            self.logger.error(f"システム初期化エラー: {str(e)}")
            return False
    
    async def collect_data_job(self):
        """データ収集ジョブ"""
        try:
            self.logger.info("データ収集開始")
            
            # データベースに接続
            if not db_manager.connect():
                self.logger.error("データベース接続失敗")
                return
            
            # 主要通貨ペアのデータを収集
            currency_pairs = ["EUR_USD", "GBP_USD", "USD_JPY", "USD_CHF", "AUD_USD"]
            timeframes = ["M15", "H1", "H4"]
            
            collected_data = oanda_client.collect_data_for_instruments(
                instruments_list=currency_pairs,
                granularities=timeframes,
                count=100
            )
            
            if collected_data:
                success = db_manager.insert_forex_data(collected_data)
                if success:
                    self.logger.info(f"データ収集完了: {len(collected_data)}件")
                else:
                    self.logger.error("データ保存に失敗")
            else:
                self.logger.warning("収集できるデータがありませんでした")
            
            db_manager.close_connection()
            
        except Exception as e:
            self.logger.error(f"データ収集エラー: {str(e)}")
    
    async def prediction_job(self):
        """予測ジョブ"""
        try:
            self.logger.info("予測生成開始")
            
            # 主要通貨ペアで予測を実行
            currency_pairs = ["EUR_USD", "GBP_USD", "USD_JPY"]
            timeframes = ["H1", "H4"]
            
            predictions = []
            
            for currency_pair in currency_pairs:
                for timeframe in timeframes:
                    try:
                        prediction_result = await prediction_engine.generate_comprehensive_prediction(
                            currency_pair=currency_pair,
                            timeframe=timeframe
                        )
                        
                        if 'error' not in prediction_result:
                            predictions.append(prediction_result)
                            self.logger.info(f"予測完了: {currency_pair} ({timeframe}) - {prediction_result['final_recommendation']}")
                        else:
                            self.logger.error(f"予測失敗: {currency_pair} ({timeframe}) - {prediction_result['error']}")
                            
                    except Exception as e:
                        self.logger.error(f"予測エラー: {currency_pair} ({timeframe}) - {str(e)}")
            
            self.logger.info(f"予測生成完了: {len(predictions)}件")
            return predictions
            
        except Exception as e:
            self.logger.error(f"予測ジョブエラー: {str(e)}")
            return []
    
    async def signal_generation_job(self):
        """シグナル生成ジョブ"""
        try:
            self.logger.info("シグナル生成開始")
            
            # 予測を実行
            predictions = await self.prediction_job()
            
            signals_generated = 0
            
            for prediction in predictions:
                try:
                    # 予測をシグナルに変換
                    signal = signal_generator.process_prediction_to_signal(prediction)
                    
                    if signal:
                        # シグナルをデータベースに保存
                        if db_manager.connect():
                            signal_data = {
                                'currency_pair': signal['currency_pair'],
                                'signal_time': signal['signal_time'],
                                'signal_type': signal['signal_type'],
                                'entry_price': signal['entry_price'],
                                'stop_loss': signal['stop_loss'],
                                'take_profit': signal['take_profit'],
                                'lot_size': signal['lot_size'],
                                'confidence': signal['confidence']
                            }
                            
                            signal_id = db_manager.insert_trading_signal(signal_data)
                            if signal_id:
                                signals_generated += 1
                                self.logger.info(f"シグナル生成: {signal['signal_type']} {signal['currency_pair']}")
                            
                            db_manager.close_connection()
                    
                except Exception as e:
                    self.logger.error(f"シグナル生成エラー: {str(e)}")
            
            self.logger.info(f"シグナル生成完了: {signals_generated}件")
            
        except Exception as e:
            self.logger.error(f"シグナル生成ジョブエラー: {str(e)}")
    
    async def execute_pending_signals(self):
        """実行待ちシグナルの執行"""
        try:
            self.logger.info("実行待ちシグナルをチェック")
            
            if not db_manager.connect():
                return
            
            pending_signals = db_manager.get_pending_signals()
            
            if not pending_signals:
                self.logger.info("実行待ちシグナルなし")
                db_manager.close_connection()
                return
            
            executed_count = 0
            
            for signal_data in pending_signals:
                try:
                    # シグナルを実行形式に変換
                    signal = {
                        'currency_pair': signal_data['currency_pair'],
                        'mt5_symbol': signal_data['currency_pair'].replace('_', ''),
                        'signal_type': signal_data['signal_type'],
                        'entry_price': signal_data['entry_price'],
                        'lot_size': signal_data['lot_size'],
                        'stop_loss': signal_data['stop_loss'],
                        'take_profit': signal_data['take_profit'],
                        'confidence': signal_data['confidence']
                    }
                    
                    # シグナルを執行
                    success = signal_generator.execute_signal(signal)
                    
                    if success:
                        executed_count += 1
                        self.logger.info(f"シグナル実行成功: {signal['signal_type']} {signal['currency_pair']}")
                    else:
                        self.logger.warning(f"シグナル実行失敗: {signal['signal_type']} {signal['currency_pair']}")
                        
                except Exception as e:
                    self.logger.error(f"シグナル実行エラー: {str(e)}")
            
            db_manager.close_connection()
            self.logger.info(f"シグナル実行完了: {executed_count}/{len(pending_signals)}件")
            
        except Exception as e:
            self.logger.error(f"シグナル実行ジョブエラー: {str(e)}")
    
    def schedule_jobs(self):
        """ジョブのスケジューリング設定"""
        
        # データ収集: 15分毎
        schedule.every(15).minutes.do(
            lambda: asyncio.create_task(self.collect_data_job())
        )
        
        # 予測・シグナル生成: 1時間毎
        schedule.every().hour.at(":05").do(
            lambda: asyncio.create_task(self.signal_generation_job())
        )
        
        # シグナル実行: 5分毎
        schedule.every(5).minutes.do(
            lambda: asyncio.create_task(self.execute_pending_signals())
        )
        
        self.logger.info("ジョブスケジューリング設定完了")
    
    async def run_system(self):
        """システムを継続実行"""
        
        self.running = True
        self.logger.info("=== FX自動取引システム開始 ===")
        
        # 初回データ収集
        await self.collect_data_job()
        
        try:
            while self.running:
                # スケジュールされたジョブを実行
                schedule.run_pending()
                
                # 1分待機
                await asyncio.sleep(60)
                
        except KeyboardInterrupt:
            self.logger.info("システム停止要求を受信")
        except Exception as e:
            self.logger.error(f"システム実行エラー: {str(e)}")
        finally:
            self.running = False
            self.logger.info("=== FX自動取引システム終了 ===")
    
    def stop_system(self):
        """システムを停止"""
        self.running = False

async def main():
    """メイン関数"""
    
    # ログ設定
    setup_logging()
    logger = logging.getLogger(__name__)
    
    try:
        # システムを初期化
        system = FXTradingSystem()
        
        if not await system.initialize_system():
            logger.error("システム初期化に失敗しました")
            return
        
        # ジョブをスケジューリング
        system.schedule_jobs()
        
        # システムを開始
        await system.run_system()
        
    except Exception as e:
        logger.error(f"メイン実行エラー: {str(e)}")

if __name__ == "__main__":
    asyncio.run(main())