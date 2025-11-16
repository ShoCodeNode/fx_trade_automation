"""機械学習エンジン - 特徴量エンジニアリング"""

import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional
import logging
from sklearn.preprocessing import StandardScaler, RobustScaler
import talib

class FeatureEngineering:
    """テクニカル指標と特徴量を生成するクラス"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.scaler = RobustScaler()
        
    def add_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """テクニカル指標を追加
        
        Args:
            df: OHLCV データフレーム
            
        Returns:
            pd.DataFrame: テクニカル指標が追加されたデータフレーム
        """
        
        df = df.copy()
        
        try:
            # 価格データを numpy 配列に変換
            open_prices = df['open_price'].values
            high_prices = df['high_price'].values
            low_prices = df['low_price'].values
            close_prices = df['close_price'].values
            volume = df['volume'].values
            
            # === 移動平均線 ===
            df['SMA_5'] = talib.SMA(close_prices, timeperiod=5)
            df['SMA_10'] = talib.SMA(close_prices, timeperiod=10)
            df['SMA_20'] = talib.SMA(close_prices, timeperiod=20)
            df['SMA_50'] = talib.SMA(close_prices, timeperiod=50)
            
            # 指数移動平均
            df['EMA_5'] = talib.EMA(close_prices, timeperiod=5)
            df['EMA_10'] = talib.EMA(close_prices, timeperiod=10)
            df['EMA_20'] = talib.EMA(close_prices, timeperiod=20)
            
            # === ボリンジャーバンド ===
            bb_upper, bb_middle, bb_lower = talib.BBANDS(
                close_prices, timeperiod=20, nbdevup=2, nbdevdn=2, matype=0
            )
            df['BB_Upper'] = bb_upper
            df['BB_Middle'] = bb_middle
            df['BB_Lower'] = bb_lower
            df['BB_Width'] = (bb_upper - bb_lower) / bb_middle
            df['BB_Position'] = (close_prices - bb_lower) / (bb_upper - bb_lower)
            
            # === RSI ===
            df['RSI_14'] = talib.RSI(close_prices, timeperiod=14)
            df['RSI_7'] = talib.RSI(close_prices, timeperiod=7)
            
            # === MACD ===
            macd, macdsignal, macdhist = talib.MACD(
                close_prices, fastperiod=12, slowperiod=26, signalperiod=9
            )
            df['MACD'] = macd
            df['MACD_Signal'] = macdsignal
            df['MACD_Hist'] = macdhist
            
            # === ストキャスティクス ===
            slowk, slowd = talib.STOCH(
                high_prices, low_prices, close_prices,
                fastk_period=5, slowk_period=3, slowk_matype=0,
                slowd_period=3, slowd_matype=0
            )
            df['Stoch_K'] = slowk
            df['Stoch_D'] = slowd
            
            # === ADX (Average Directional Index) ===
            df['ADX'] = talib.ADX(high_prices, low_prices, close_prices, timeperiod=14)
            df['Plus_DI'] = talib.PLUS_DI(high_prices, low_prices, close_prices, timeperiod=14)
            df['Minus_DI'] = talib.MINUS_DI(high_prices, low_prices, close_prices, timeperiod=14)
            
            # === ATR (Average True Range) ===
            df['ATR'] = talib.ATR(high_prices, low_prices, close_prices, timeperiod=14)
            
            # === CCI (Commodity Channel Index) ===
            df['CCI'] = talib.CCI(high_prices, low_prices, close_prices, timeperiod=14)
            
            # === Williams %R ===
            df['Williams_R'] = talib.WILLR(high_prices, low_prices, close_prices, timeperiod=14)
            
            # === 出来高指標 ===
            if volume.sum() > 0:  # 出来高データがある場合
                df['Volume_SMA'] = talib.SMA(volume.astype(float), timeperiod=20)
                df['Volume_Ratio'] = volume / df['Volume_SMA'].fillna(1)
            
            self.logger.info("テクニカル指標の計算が完了しました")
            
        except Exception as e:
            self.logger.error(f"テクニカル指標計算エラー: {str(e)}")
            
        return df
    
    def add_price_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """価格ベースの特徴量を追加"""
        
        df = df.copy()
        
        try:
            # === 価格変化率 ===
            df['Returns'] = df['close_price'].pct_change()
            df['Log_Returns'] = np.log(df['close_price'] / df['close_price'].shift(1))
            
            # === ローソク足パターン ===
            df['Body_Size'] = abs(df['close_price'] - df['open_price'])
            df['Upper_Shadow'] = df['high_price'] - np.maximum(df['open_price'], df['close_price'])
            df['Lower_Shadow'] = np.minimum(df['open_price'], df['close_price']) - df['low_price']
            df['Total_Range'] = df['high_price'] - df['low_price']
            
            # === 価格位置 ===
            df['Close_Position'] = (df['close_price'] - df['low_price']) / (df['high_price'] - df['low_price'])
            
            # === ボラティリティ ===
            df['Volatility_5'] = df['Returns'].rolling(window=5).std()
            df['Volatility_10'] = df['Returns'].rolling(window=10).std()
            df['Volatility_20'] = df['Returns'].rolling(window=20).std()
            
            # === サポート・レジスタンス ===
            df['High_20'] = df['high_price'].rolling(window=20).max()
            df['Low_20'] = df['low_price'].rolling(window=20).min()
            df['Support_Resistance_Ratio'] = (df['close_price'] - df['Low_20']) / (df['High_20'] - df['Low_20'])
            
            self.logger.info("価格ベース特徴量の計算が完了しました")
            
        except Exception as e:
            self.logger.error(f"価格特徴量計算エラー: {str(e)}")
            
        return df
    
    def add_time_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """時間ベースの特徴量を追加"""
        
        df = df.copy()
        
        try:
            # タイムスタンプから時間特徴量を抽出
            df['Hour'] = df['timestamp'].dt.hour
            df['DayOfWeek'] = df['timestamp'].dt.dayofweek
            df['Month'] = df['timestamp'].dt.month
            df['Quarter'] = df['timestamp'].dt.quarter
            
            # 取引セッション
            df['Asian_Session'] = ((df['Hour'] >= 0) & (df['Hour'] < 8)).astype(int)
            df['European_Session'] = ((df['Hour'] >= 8) & (df['Hour'] < 16)).astype(int)
            df['American_Session'] = ((df['Hour'] >= 16) & (df['Hour'] < 24)).astype(int)
            
            # 週末かどうか
            df['Is_Weekend'] = (df['DayOfWeek'] >= 5).astype(int)
            
            self.logger.info("時間ベース特徴量の計算が完了しました")
            
        except Exception as e:
            self.logger.error(f"時間特徴量計算エラー: {str(e)}")
            
        return df
    
    def add_lag_features(self, df: pd.DataFrame, lags: List[int] = [1, 2, 3, 5, 10]) -> pd.DataFrame:
        """ラグ特徴量を追加"""
        
        df = df.copy()
        
        try:
            # 主要指標のラグ特徴量
            key_features = ['close_price', 'Returns', 'RSI_14', 'MACD', 'Volume_Ratio']
            
            for feature in key_features:
                if feature in df.columns:
                    for lag in lags:
                        df[f'{feature}_Lag_{lag}'] = df[feature].shift(lag)
            
            self.logger.info(f"ラグ特徴量の計算が完了しました (ラグ: {lags})")
            
        except Exception as e:
            self.logger.error(f"ラグ特徴量計算エラー: {str(e)}")
            
        return df
    
    def create_target_variables(self, df: pd.DataFrame, future_periods: List[int] = [1, 3, 5]) -> pd.DataFrame:
        """目標変数を作成"""
        
        df = df.copy()
        
        try:
            for period in future_periods:
                # 将来の価格変化率
                df[f'Future_Return_{period}'] = df['close_price'].pct_change(period).shift(-period)
                
                # 将来の価格方向（上昇: 1, 下降: 0）
                df[f'Future_Direction_{period}'] = (df[f'Future_Return_{period}'] > 0).astype(int)
                
                # 将来の価格が現在価格より一定以上上昇/下降するかの分類
                threshold = 0.001  # 0.1%
                df[f'Strong_Up_{period}'] = (df[f'Future_Return_{period}'] > threshold).astype(int)
                df[f'Strong_Down_{period}'] = (df[f'Future_Return_{period}'] < -threshold).astype(int)
            
            self.logger.info(f"目標変数の計算が完了しました (期間: {future_periods})")
            
        except Exception as e:
            self.logger.error(f"目標変数計算エラー: {str(e)}")
            
        return df
    
    def process_features(self, df: pd.DataFrame, include_all: bool = True) -> pd.DataFrame:
        """全ての特徴量エンジニアリングを実行"""
        
        self.logger.info("特徴量エンジニアリングを開始します")
        
        # 元のデータをコピー
        processed_df = df.copy()
        
        # データが十分にあることを確認
        if len(processed_df) < 50:
            self.logger.warning(f"データ数が不足しています: {len(processed_df)}")
            return processed_df
        
        # 各種特徴量を追加
        if include_all:
            processed_df = self.add_technical_indicators(processed_df)
            processed_df = self.add_price_features(processed_df)
            processed_df = self.add_time_features(processed_df)
            processed_df = self.add_lag_features(processed_df)
            processed_df = self.create_target_variables(processed_df)
        
        # 欠損値を前方補完で処理
        processed_df = processed_df.fillna(method='ffill')
        
        # まだ残っている欠損値を後方補完
        processed_df = processed_df.fillna(method='bfill')
        
        # 無限値を除去
        processed_df = processed_df.replace([np.inf, -np.inf], np.nan)
        processed_df = processed_df.fillna(0)
        
        self.logger.info(f"特徴量エンジニアリング完了: {processed_df.shape}")
        
        return processed_df
    
    def get_feature_columns(self, exclude_targets: bool = True) -> List[str]:
        """機械学習で使用する特徴量のカラム名リストを取得"""
        
        # 基本的な価格・出来高データは除外
        exclude_cols = [
            'id', 'currency_pair', 'timestamp', 'timeframe', 
            'open_price', 'high_price', 'low_price', 'close_price', 
            'volume', 'spread', 'created_at'
        ]
        
        # 目標変数も除外する場合
        if exclude_targets:
            target_prefixes = ['Future_Return_', 'Future_Direction_', 'Strong_Up_', 'Strong_Down_']
            exclude_cols.extend([col for col in exclude_cols if any(col.startswith(prefix) for prefix in target_prefixes)])
        
        return exclude_cols

# グローバルインスタンス
feature_engineer = FeatureEngineering()