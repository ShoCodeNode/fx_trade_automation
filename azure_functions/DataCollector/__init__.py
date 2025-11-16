"""Azure Functions - データ収集関数"""

import json
import logging
import azure.functions as func
from datetime import datetime, timedelta
import sys
import os

# プロジェクトルートを追加
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.oanda_client import oanda_client
from src.database import db_manager

def main(req: func.HttpRequest) -> func.HttpResponse:
    """HTTP トリガーでデータ収集を実行"""
    
    logging.info('データ収集開始')
    
    try:
        # クエリパラメータの取得
        currency_pairs = req.params.get('currency_pairs')
        timeframes = req.params.get('timeframes')
        count = int(req.params.get('count', 100))
        
        # リクエストボディからパラメータを取得（JSONの場合）
        try:
            req_body = req.get_json()
            if req_body:
                currency_pairs = req_body.get('currency_pairs', currency_pairs)
                timeframes = req_body.get('timeframes', timeframes)
                count = req_body.get('count', count)
        except ValueError:
            pass
        
        # パラメータの処理
        if currency_pairs:
            if isinstance(currency_pairs, str):
                currency_pairs = currency_pairs.split(',')
        else:
            currency_pairs = None
        
        if timeframes:
            if isinstance(timeframes, str):
                timeframes = timeframes.split(',')
        else:
            timeframes = None
        
        # データベース接続
        if not db_manager.connect():
            return func.HttpResponse(
                json.dumps({"error": "Database connection failed"}),
                status_code=500,
                mimetype="application/json"
            )
        
        # テーブルを作成（存在しない場合）
        db_manager.create_tables()
        
        # OANDA APIからデータを収集
        collected_data = oanda_client.collect_data_for_instruments(
            instruments_list=currency_pairs,
            granularities=timeframes,
            count=count
        )
        
        # データベースに保存
        if collected_data:
            success = db_manager.insert_forex_data(collected_data)
            
            if success:
                response_data = {
                    "status": "success",
                    "message": f"Collected and saved {len(collected_data)} records",
                    "timestamp": datetime.utcnow().isoformat(),
                    "records_count": len(collected_data)
                }
                status_code = 200
            else:
                response_data = {
                    "status": "error",
                    "message": "Failed to save data to database",
                    "timestamp": datetime.utcnow().isoformat()
                }
                status_code = 500
        else:
            response_data = {
                "status": "warning",
                "message": "No data collected",
                "timestamp": datetime.utcnow().isoformat()
            }
            status_code = 200
        
        db_manager.close_connection()
        
        return func.HttpResponse(
            json.dumps(response_data),
            status_code=status_code,
            mimetype="application/json"
        )
        
    except Exception as e:
        logging.error(f"データ収集エラー: {str(e)}")
        
        error_response = {
            "status": "error",
            "message": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }
        
        return func.HttpResponse(
            json.dumps(error_response),
            status_code=500,
            mimetype="application/json"
        )