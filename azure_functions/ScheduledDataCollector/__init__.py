"""Azure Functions - スケジュールされたデータ収集"""

import logging
import azure.functions as func
from datetime import datetime
import sys
import os

# プロジェクトルートを追加
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.oanda_client import oanda_client
from src.database import db_manager

def main(mytimer: func.TimerRequest) -> None:
    """タイマートリガーで定期的にデータを収集"""
    
    utc_timestamp = datetime.utcnow().replace(
        tzinfo=func.timezone.utc).isoformat()
    
    if mytimer.past_due:
        logging.info('タイマー関数が遅延実行されました')
    
    logging.info(f'定期データ収集開始: {utc_timestamp}')
    
    try:
        # データベース接続
        if not db_manager.connect():
            logging.error("Database connection failed")
            return
        
        # テーブルを作成（存在しない場合）
        db_manager.create_tables()
        
        # 主要通貨ペアとタイムフレームでデータを収集
        currency_pairs = ["EUR_USD", "GBP_USD", "USD_JPY", "USD_CHF"]
        timeframes = ["M15", "H1", "H4"]
        
        collected_data = oanda_client.collect_data_for_instruments(
            instruments_list=currency_pairs,
            granularities=timeframes,
            count=50  # 定期実行では少なめに
        )
        
        # データベースに保存
        if collected_data:
            success = db_manager.insert_forex_data(collected_data)
            
            if success:
                logging.info(f"定期データ収集完了: {len(collected_data)}件のデータを保存")
            else:
                logging.error("データベースへの保存に失敗")
        else:
            logging.warning("収集できるデータがありませんでした")
        
        db_manager.close_connection()
        
    except Exception as e:
        logging.error(f"定期データ収集エラー: {str(e)}")
        
    logging.info(f'定期データ収集終了: {utc_timestamp}')