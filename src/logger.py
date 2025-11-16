"""ログ設定モジュール"""

import logging
import logging.handlers
from pathlib import Path
from datetime import datetime
from config.settings import settings

def setup_logging():
    """ログ設定を初期化"""
    
    # ログディレクトリを作成
    log_file_path = Path(settings.LOG_FILE_PATH)
    log_file_path.parent.mkdir(parents=True, exist_ok=True)
    
    # ルートロガーの設定
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper()))
    
    # フォーマッター
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # コンソールハンドラー
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # ファイルハンドラー（回転あり）
    file_handler = logging.handlers.RotatingFileHandler(
        log_file_path,
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setLevel(getattr(logging, settings.LOG_LEVEL.upper()))
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # 初期ログメッセージ
    logger.info("Logging system initialized")
    logger.info(f"Log level: {settings.LOG_LEVEL}")
    logger.info(f"Log file: {log_file_path}")
    
    return logger

# ログ設定を初期化
setup_logging()