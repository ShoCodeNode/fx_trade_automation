"""設定ファイル - 環境変数とアプリケーション設定を管理"""

import os
from pathlib import Path
from dotenv import load_dotenv
from typing import Dict, Any

# プロジェクトルートディレクトリ
PROJECT_ROOT = Path(__file__).parent.parent

# 環境変数を読み込み
load_dotenv(PROJECT_ROOT / "config" / ".env")

class Settings:
    """アプリケーション設定クラス"""
    
    # OANDA API設定
    OANDA_API_KEY: str = os.getenv("OANDA_API_KEY", "")
    OANDA_ACCOUNT_ID: str = os.getenv("OANDA_ACCOUNT_ID", "")
    OANDA_ENVIRONMENT: str = os.getenv("OANDA_ENVIRONMENT", "practice")
    OANDA_API_URL: str = os.getenv("OANDA_API_URL", "https://api-fxpractice.oanda.com")
    
    # Azure SQL Database設定
    AZURE_SQL_SERVER: str = os.getenv("AZURE_SQL_SERVER", "")
    AZURE_SQL_DATABASE: str = os.getenv("AZURE_SQL_DATABASE", "")
    AZURE_SQL_USERNAME: str = os.getenv("AZURE_SQL_USERNAME", "")
    AZURE_SQL_PASSWORD: str = os.getenv("AZURE_SQL_PASSWORD", "")
    AZURE_SQL_DRIVER: str = os.getenv("AZURE_SQL_DRIVER", "ODBC Driver 18 for SQL Server")
    
    # Azure Functions設定
    AZURE_STORAGE_CONNECTION_STRING: str = os.getenv("AZURE_STORAGE_CONNECTION_STRING", "")
    AZURE_FUNCTIONS_ENVIRONMENT: str = os.getenv("AZURE_FUNCTIONS_ENVIRONMENT", "Development")
    
    # MetaTrader 5設定
    MT5_LOGIN: int = int(os.getenv("MT5_LOGIN", "0"))
    MT5_PASSWORD: str = os.getenv("MT5_PASSWORD", "")
    MT5_SERVER: str = os.getenv("MT5_SERVER", "")
    MT5_PATH: str = os.getenv("MT5_PATH", "")
    
    # 機械学習設定
    ML_MODEL_PATH: str = os.getenv("ML_MODEL_PATH", "./ml_engine/models/")
    ML_RETRAIN_INTERVAL_HOURS: int = int(os.getenv("ML_RETRAIN_INTERVAL_HOURS", "24"))
    ML_PREDICTION_THRESHOLD: float = float(os.getenv("ML_PREDICTION_THRESHOLD", "0.7"))
    
    # AI設定
    GITHUB_TOKEN: str = os.getenv("GITHUB_TOKEN", "")
    AI_MODEL_ID: str = os.getenv("AI_MODEL_ID", "microsoft/phi-4-mini-instruct")
    
    # ログ設定
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE_PATH: str = os.getenv("LOG_FILE_PATH", "./logs/fx_trading.log")
    
    # 取引ペア設定
    CURRENCY_PAIRS = [
        "EUR_USD", "GBP_USD", "USD_JPY", "USD_CHF", "AUD_USD",
        "USD_CAD", "NZD_USD", "EUR_GBP", "EUR_JPY", "GBP_JPY"
    ]
    
    # 時間枠設定
    TIMEFRAMES = {
        "M1": "M1",   # 1分
        "M5": "M5",   # 5分
        "M15": "M15", # 15分
        "M30": "M30", # 30分
        "H1": "H1",   # 1時間
        "H4": "H4",   # 4時間
        "D": "D",     # 日足
    }
    
    @classmethod
    def get_sql_connection_string(cls) -> str:
        """SQL Server接続文字列を取得"""
        return (
            f"DRIVER={{{cls.AZURE_SQL_DRIVER}}};"
            f"SERVER={cls.AZURE_SQL_SERVER};"
            f"DATABASE={cls.AZURE_SQL_DATABASE};"
            f"UID={cls.AZURE_SQL_USERNAME};"
            f"PWD={cls.AZURE_SQL_PASSWORD};"
            "Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;"
        )
    
    @classmethod
    def validate_settings(cls) -> Dict[str, Any]:
        """設定の検証"""
        errors = []
        warnings = []
        
        # 必須設定のチェック
        if not cls.OANDA_API_KEY:
            errors.append("OANDA_API_KEY is required")
        if not cls.OANDA_ACCOUNT_ID:
            errors.append("OANDA_ACCOUNT_ID is required")
        if not cls.AZURE_SQL_SERVER:
            warnings.append("AZURE_SQL_SERVER not set - database features disabled")
        if not cls.GITHUB_TOKEN:
            warnings.append("GITHUB_TOKEN not set - AI features may not work")
            
        return {
            "errors": errors,
            "warnings": warnings,
            "is_valid": len(errors) == 0
        }

# グローバル設定インスタンス
settings = Settings()

# 設定検証
validation_result = settings.validate_settings()
if not validation_result["is_valid"]:
    print(f"Configuration errors: {validation_result['errors']}")
if validation_result["warnings"]:
    print(f"Configuration warnings: {validation_result['warnings']}")