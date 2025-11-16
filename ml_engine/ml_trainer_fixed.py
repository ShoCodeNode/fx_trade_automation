"""機械学習モデルのトレーニングと予測 - 完全版"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
import logging
import joblib
from pathlib import Path

# 機械学習ライブラリ
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.preprocessing import StandardScaler
import xgboost as xgb
import lightgbm as lgb

from config.settings import settings
from ml_engine.feature_engineering import feature_engineer

class MLTrainer:
    """機械学習モデルのトレーニングクラス"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.models = {}
        self.scalers = {}
        self.feature_columns = []
        
        # モデル保存ディレクトリを作成
        self.model_path = Path(settings.ML_MODEL_PATH)
        self.model_path.mkdir(parents=True, exist_ok=True)
        
    def prepare_data(self, df: pd.DataFrame, target_column: str = 'Future_Direction_1') -> Tuple[np.ndarray, np.ndarray, List[str]]:
        """訓練データを準備"""
        
        try:
            # 特徴量エンジニアリングを実行
            processed_df = feature_engineer.process_features(df)
            
            # 除外する列を定義
            exclude_cols = [
                'id', 'currency_pair', 'timestamp', 'timeframe', 
                'open_price', 'high_price', 'low_price', 'close_price', 
                'volume', 'spread', 'created_at'
            ]
            
            # 目標変数の列も除外（訓練対象以外）
            target_cols = [col for col in processed_df.columns if col.startswith(('Future_Return_', 'Future_Direction_', 'Strong_Up_', 'Strong_Down_'))]
            exclude_cols.extend([col for col in target_cols if col != target_column])
            
            # 特徴量カラムを選択
            feature_columns = [col for col in processed_df.columns if col not in exclude_cols]
            
            # 欠損値がある行を除去
            clean_df = processed_df.dropna(subset=[target_column] + feature_columns)
            
            if len(clean_df) < 100:
                raise ValueError(f"データが不足しています: {len(clean_df)} 行")
            
            X = clean_df[feature_columns].values
            y = clean_df[target_column].values
            
            self.logger.info(f"データ準備完了: {X.shape}, 目標変数: {target_column}")
            
            return X, y, feature_columns
            
        except Exception as e:
            self.logger.error(f"データ準備エラー: {str(e)}")
            raise
    
    def train_classification_models(self, X: np.ndarray, y: np.ndarray, currency_pair: str, timeframe: str) -> Dict[str, Any]:
        """分類モデルを訓練"""
        
        try:
            # データを訓練/テストに分割
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )
            
            # 標準化
            scaler = StandardScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            X_test_scaled = scaler.transform(X_test)
            
            models = {}
            results = {}
            
            # 1. Random Forest
            self.logger.info("Random Forest モデルを訓練中...")
            rf_model = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=42,
                n_jobs=-1
            )
            rf_model.fit(X_train, y_train)
            
            rf_pred = rf_model.predict(X_test)
            rf_results = {
                'accuracy': accuracy_score(y_test, rf_pred),
                'precision': precision_score(y_test, rf_pred, average='weighted'),
                'recall': recall_score(y_test, rf_pred, average='weighted'),
                'f1': f1_score(y_test, rf_pred, average='weighted')
            }
            
            models['random_forest'] = rf_model
            results['random_forest'] = rf_results
            
            # 2. XGBoost
            self.logger.info("XGBoost モデルを訓練中...")
            xgb_model = xgb.XGBClassifier(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                subsample=0.8,
                colsample_bytree=0.8,
                random_state=42,
                eval_metric='logloss'
            )
            xgb_model.fit(X_train, y_train)
            
            xgb_pred = xgb_model.predict(X_test)
            xgb_results = {
                'accuracy': accuracy_score(y_test, xgb_pred),
                'precision': precision_score(y_test, xgb_pred, average='weighted'),
                'recall': recall_score(y_test, xgb_pred, average='weighted'),
                'f1': f1_score(y_test, xgb_pred, average='weighted')
            }
            
            models['xgboost'] = xgb_model
            results['xgboost'] = xgb_results
            
            # 3. LightGBM
            self.logger.info("LightGBM モデルを訓練中...")
            lgb_model = lgb.LGBMClassifier(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                subsample=0.8,
                colsample_bytree=0.8,
                random_state=42,
                verbosity=-1
            )
            lgb_model.fit(X_train, y_train)
            
            lgb_pred = lgb_model.predict(X_test)
            lgb_results = {
                'accuracy': accuracy_score(y_test, lgb_pred),
                'precision': precision_score(y_test, lgb_pred, average='weighted'),
                'recall': recall_score(y_test, lgb_pred, average='weighted'),
                'f1': f1_score(y_test, lgb_pred, average='weighted')
            }
            
            models['lightgbm'] = lgb_model
            results['lightgbm'] = lgb_results
            
            # 最も良いモデルを選択
            best_model_name = max(results.keys(), key=lambda k: results[k]['f1'])
            best_model = models[best_model_name]
            
            # モデルとスケーラーを保存
            model_key = f"{currency_pair}_{timeframe}_classification"
            self.models[model_key] = best_model
            self.scalers[model_key] = scaler
            
            # ファイルに保存
            model_file = self.model_path / f"{model_key}_model.pkl"
            scaler_file = self.model_path / f"{model_key}_scaler.pkl"
            
            joblib.dump(best_model, model_file)
            joblib.dump(scaler, scaler_file)
            
            self.logger.info(f"最良モデル保存: {best_model_name} (F1: {results[best_model_name]['f1']:.4f})")
            
            return {
                'best_model': best_model_name,
                'results': results,
                'model_file': str(model_file),
                'scaler_file': str(scaler_file)
            }
            
        except Exception as e:
            self.logger.error(f"分類モデル訓練エラー: {str(e)}")
            raise
    
    def load_model(self, model_key: str) -> bool:
        """保存されたモデルをロード"""
        
        try:
            model_file = self.model_path / f"{model_key}_model.pkl"
            scaler_file = self.model_path / f"{model_key}_scaler.pkl"
            
            if model_file.exists() and scaler_file.exists():
                self.models[model_key] = joblib.load(model_file)
                self.scalers[model_key] = joblib.load(scaler_file)
                self.logger.info(f"モデルロード成功: {model_key}")
                return True
            else:
                self.logger.warning(f"モデルファイルが見つかりません: {model_key}")
                return False
                
        except Exception as e:
            self.logger.error(f"モデルロードエラー: {str(e)}")
            return False
    
    def predict(self, X: np.ndarray, model_key: str) -> Optional[np.ndarray]:
        """予測を実行"""
        
        try:
            if model_key not in self.models:
                if not self.load_model(model_key):
                    return None
            
            model = self.models[model_key]
            scaler = self.scalers.get(model_key)
            
            # 標準化を適用
            if scaler:
                X_scaled = scaler.transform(X)
            else:
                X_scaled = X
            
            prediction = model.predict(X_scaled)
            
            return prediction
            
        except Exception as e:
            self.logger.error(f"予測エラー: {str(e)}")
            return None
    
    def predict_proba(self, X: np.ndarray, model_key: str) -> Optional[np.ndarray]:
        """予測確率を取得（分類モデルのみ）"""
        
        try:
            if model_key not in self.models:
                if not self.load_model(model_key):
                    return None
            
            model = self.models[model_key]
            
            if not hasattr(model, 'predict_proba'):
                self.logger.warning(f"モデル {model_key} は確率予測をサポートしていません")
                return None
            
            scaler = self.scalers.get(model_key)
            
            # 標準化を適用
            if scaler:
                X_scaled = scaler.transform(X)
            else:
                X_scaled = X
            
            probabilities = model.predict_proba(X_scaled)
            
            return probabilities
            
        except Exception as e:
            self.logger.error(f"確率予測エラー: {str(e)}")
            return None

# グローバルインスタンス
ml_trainer = MLTrainer()