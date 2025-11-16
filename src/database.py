"""データベース関連のユーティリティとスキーマ定義"""

import pyodbc
import pandas as pd
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Float, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from typing import List, Dict, Any, Optional
import logging

from config.settings import settings

# SQLAlchemy Base
Base = declarative_base()

class ForexData(Base):
    """為替データテーブル"""
    __tablename__ = 'forex_data'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    currency_pair = Column(String(10), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    timeframe = Column(String(5), nullable=False)
    open_price = Column(Float, nullable=False)
    high_price = Column(Float, nullable=False)
    low_price = Column(Float, nullable=False)
    close_price = Column(Float, nullable=False)
    volume = Column(Integer, nullable=False)
    spread = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)

class MLPredictions(Base):
    """機械学習予測結果テーブル"""
    __tablename__ = 'ml_predictions'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    currency_pair = Column(String(10), nullable=False, index=True)
    prediction_time = Column(DateTime, nullable=False, index=True)
    timeframe = Column(String(5), nullable=False)
    predicted_direction = Column(String(10), nullable=False)  # BUY/SELL/HOLD
    confidence_score = Column(Float, nullable=False)
    predicted_price = Column(Float)
    actual_price = Column(Float)
    model_version = Column(String(50))
    features_used = Column(String(500))
    is_executed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class TradingSignals(Base):
    """取引シグナルテーブル"""
    __tablename__ = 'trading_signals'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    currency_pair = Column(String(10), nullable=False, index=True)
    signal_time = Column(DateTime, nullable=False, index=True)
    signal_type = Column(String(10), nullable=False)  # BUY/SELL
    entry_price = Column(Float, nullable=False)
    stop_loss = Column(Float)
    take_profit = Column(Float)
    lot_size = Column(Float, default=0.01)
    confidence = Column(Float, nullable=False)
    status = Column(String(20), default='PENDING')  # PENDING/EXECUTED/CANCELLED
    mt5_ticket = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)
    executed_at = Column(DateTime)

class DatabaseManager:
    """データベース管理クラス"""
    
    def __init__(self):
        self.connection_string = settings.get_sql_connection_string()
        self.engine = None
        self.session = None
        self.logger = logging.getLogger(__name__)
        
    def connect(self) -> bool:
        """データベースに接続"""
        try:
            # SQLAlchemy用の接続文字列を作成
            sqlalchemy_url = f"mssql+pyodbc:///?odbc_connect={self.connection_string}"
            self.engine = create_engine(sqlalchemy_url, echo=False)
            
            # セッション作成
            Session = sessionmaker(bind=self.engine)
            self.session = Session()
            
            # 接続テスト
            self.session.execute("SELECT 1")
            self.logger.info("Database connection established")
            return True
            
        except Exception as e:
            self.logger.error(f"Database connection failed: {str(e)}")
            return False
    
    def create_tables(self) -> bool:
        """テーブルを作成"""
        try:
            Base.metadata.create_all(self.engine)
            self.logger.info("Database tables created successfully")
            return True
        except Exception as e:
            self.logger.error(f"Failed to create tables: {str(e)}")
            return False
    
    def insert_forex_data(self, data: List[Dict[str, Any]]) -> bool:
        """為替データを挿入"""
        try:
            forex_records = [ForexData(**record) for record in data]
            self.session.add_all(forex_records)
            self.session.commit()
            self.logger.info(f"Inserted {len(data)} forex data records")
            return True
        except Exception as e:
            self.session.rollback()
            self.logger.error(f"Failed to insert forex data: {str(e)}")
            return False
    
    def insert_prediction(self, prediction_data: Dict[str, Any]) -> Optional[int]:
        """予測結果を挿入"""
        try:
            prediction = MLPredictions(**prediction_data)
            self.session.add(prediction)
            self.session.commit()
            self.logger.info(f"Inserted prediction for {prediction_data['currency_pair']}")
            return prediction.id
        except Exception as e:
            self.session.rollback()
            self.logger.error(f"Failed to insert prediction: {str(e)}")
            return None
    
    def insert_trading_signal(self, signal_data: Dict[str, Any]) -> Optional[int]:
        """取引シグナルを挿入"""
        try:
            signal = TradingSignals(**signal_data)
            self.session.add(signal)
            self.session.commit()
            self.logger.info(f"Inserted trading signal for {signal_data['currency_pair']}")
            return signal.id
        except Exception as e:
            self.session.rollback()
            self.logger.error(f"Failed to insert trading signal: {str(e)}")
            return None
    
    def get_latest_forex_data(self, currency_pair: str, timeframe: str, limit: int = 100) -> pd.DataFrame:
        """最新の為替データを取得"""
        try:
            query = f"""
            SELECT TOP {limit} *
            FROM forex_data 
            WHERE currency_pair = ? AND timeframe = ?
            ORDER BY timestamp DESC
            """
            
            df = pd.read_sql_query(
                query, 
                self.engine, 
                params=[currency_pair, timeframe],
                parse_dates=['timestamp', 'created_at']
            )
            
            return df.sort_values('timestamp')
        except Exception as e:
            self.logger.error(f"Failed to get forex data: {str(e)}")
            return pd.DataFrame()
    
    def get_pending_signals(self) -> List[Dict[str, Any]]:
        """実行待ちのシグナルを取得"""
        try:
            query = """
            SELECT * FROM trading_signals 
            WHERE status = 'PENDING'
            ORDER BY created_at ASC
            """
            
            result = self.session.execute(query)
            return [dict(row) for row in result.fetchall()]
        except Exception as e:
            self.logger.error(f"Failed to get pending signals: {str(e)}")
            return []
    
    def update_signal_status(self, signal_id: int, status: str, mt5_ticket: Optional[int] = None) -> bool:
        """シグナルのステータスを更新"""
        try:
            signal = self.session.query(TradingSignals).filter_by(id=signal_id).first()
            if signal:
                signal.status = status
                if mt5_ticket:
                    signal.mt5_ticket = mt5_ticket
                if status == 'EXECUTED':
                    signal.executed_at = datetime.utcnow()
                self.session.commit()
                return True
            return False
        except Exception as e:
            self.session.rollback()
            self.logger.error(f"Failed to update signal status: {str(e)}")
            return False
    
    def close_connection(self):
        """データベース接続を閉じる"""
        if self.session:
            self.session.close()
        if self.engine:
            self.engine.dispose()
        self.logger.info("Database connection closed")

# グローバルインスタンス
db_manager = DatabaseManager()