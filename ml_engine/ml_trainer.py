"""機械学習モデルのトレーニングと予測"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
import logging
import joblib
import os
from pathlib import Path
from datetime import datetime

# 機械学習ライブラリ
from sklearn.model_selection import train_test_split, TimeSeriesSplit, GridSearchCV
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression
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
            
            # 3. LightGBM\n            self.logger.info(\"LightGBM モデルを訓練中...\")\n            lgb_model = lgb.LGBMClassifier(\n                n_estimators=100,\n                max_depth=6,\n                learning_rate=0.1,\n                subsample=0.8,\n                colsample_bytree=0.8,\n                random_state=42,\n                verbosity=-1\n            )\n            lgb_model.fit(X_train, y_train)\n            \n            lgb_pred = lgb_model.predict(X_test)\n            lgb_results = {\n                'accuracy': accuracy_score(y_test, lgb_pred),\n                'precision': precision_score(y_test, lgb_pred, average='weighted'),\n                'recall': recall_score(y_test, lgb_pred, average='weighted'),\n                'f1': f1_score(y_test, lgb_pred, average='weighted')\n            }\n            \n            models['lightgbm'] = lgb_model\n            results['lightgbm'] = lgb_results\n            \n            # 最も良いモデルを選択\n            best_model_name = max(results.keys(), key=lambda k: results[k]['f1'])\n            best_model = models[best_model_name]\n            \n            # モデルとスケーラーを保存\n            model_key = f\"{currency_pair}_{timeframe}_classification\"\n            self.models[model_key] = best_model\n            self.scalers[model_key] = scaler\n            \n            # ファイルに保存\n            model_file = self.model_path / f\"{model_key}_model.pkl\"\n            scaler_file = self.model_path / f\"{model_key}_scaler.pkl\"\n            \n            joblib.dump(best_model, model_file)\n            joblib.dump(scaler, scaler_file)\n            \n            self.logger.info(f\"最良モデル保存: {best_model_name} (F1: {results[best_model_name]['f1']:.4f})\")\n            \n            return {\n                'best_model': best_model_name,\n                'results': results,\n                'model_file': str(model_file),\n                'scaler_file': str(scaler_file)\n            }\n            \n        except Exception as e:\n            self.logger.error(f\"分類モデル訓練エラー: {str(e)}\")\n            raise\n    \n    def train_regression_models(self, X: np.ndarray, y: np.ndarray, currency_pair: str, timeframe: str) -> Dict[str, Any]:\n        \"\"\"回帰モデルを訓練\"\"\"\n        \n        try:\n            # データを訓練/テストに分割\n            X_train, X_test, y_train, y_test = train_test_split(\n                X, y, test_size=0.2, random_state=42\n            )\n            \n            # 標準化\n            scaler = StandardScaler()\n            X_train_scaled = scaler.fit_transform(X_train)\n            X_test_scaled = scaler.transform(X_test)\n            \n            models = {}\n            results = {}\n            \n            # 1. Random Forest Regressor\n            self.logger.info(\"Random Forest 回帰モデルを訓練中...\")\n            rf_model = RandomForestRegressor(\n                n_estimators=100,\n                max_depth=10,\n                min_samples_split=5,\n                min_samples_leaf=2,\n                random_state=42,\n                n_jobs=-1\n            )\n            rf_model.fit(X_train, y_train)\n            \n            rf_pred = rf_model.predict(X_test)\n            rf_results = {\n                'mse': mean_squared_error(y_test, rf_pred),\n                'mae': mean_absolute_error(y_test, rf_pred),\n                'r2': r2_score(y_test, rf_pred)\n            }\n            \n            models['random_forest_reg'] = rf_model\n            results['random_forest_reg'] = rf_results\n            \n            # 2. XGBoost Regressor\n            self.logger.info(\"XGBoost 回帰モデルを訓練中...\")\n            xgb_model = xgb.XGBRegressor(\n                n_estimators=100,\n                max_depth=6,\n                learning_rate=0.1,\n                subsample=0.8,\n                colsample_bytree=0.8,\n                random_state=42\n            )\n            xgb_model.fit(X_train, y_train)\n            \n            xgb_pred = xgb_model.predict(X_test)\n            xgb_results = {\n                'mse': mean_squared_error(y_test, xgb_pred),\n                'mae': mean_absolute_error(y_test, xgb_pred),\n                'r2': r2_score(y_test, xgb_pred)\n            }\n            \n            models['xgboost_reg'] = xgb_model\n            results['xgboost_reg'] = xgb_results\n            \n            # 最も良いモデルを選択（R²スコアで評価）\n            best_model_name = max(results.keys(), key=lambda k: results[k]['r2'])\n            best_model = models[best_model_name]\n            \n            # モデルとスケーラーを保存\n            model_key = f\"{currency_pair}_{timeframe}_regression\"\n            self.models[model_key] = best_model\n            self.scalers[model_key] = scaler\n            \n            # ファイルに保存\n            model_file = self.model_path / f\"{model_key}_model.pkl\"\n            scaler_file = self.model_path / f\"{model_key}_scaler.pkl\"\n            \n            joblib.dump(best_model, model_file)\n            joblib.dump(scaler, scaler_file)\n            \n            self.logger.info(f\"最良回帰モデル保存: {best_model_name} (R²: {results[best_model_name]['r2']:.4f})\")\n            \n            return {\n                'best_model': best_model_name,\n                'results': results,\n                'model_file': str(model_file),\n                'scaler_file': str(scaler_file)\n            }\n            \n        except Exception as e:\n            self.logger.error(f\"回帰モデル訓練エラー: {str(e)}\")\n            raise\n    \n    def load_model(self, model_key: str) -> bool:\n        \"\"\"保存されたモデルをロード\"\"\"\n        \n        try:\n            model_file = self.model_path / f\"{model_key}_model.pkl\"\n            scaler_file = self.model_path / f\"{model_key}_scaler.pkl\"\n            \n            if model_file.exists() and scaler_file.exists():\n                self.models[model_key] = joblib.load(model_file)\n                self.scalers[model_key] = joblib.load(scaler_file)\n                self.logger.info(f\"モデルロード成功: {model_key}\")\n                return True\n            else:\n                self.logger.warning(f\"モデルファイルが見つかりません: {model_key}\")\n                return False\n                \n        except Exception as e:\n            self.logger.error(f\"モデルロードエラー: {str(e)}\")\n            return False\n    \n    def predict(self, X: np.ndarray, model_key: str) -> Optional[np.ndarray]:\n        \"\"\"予測を実行\"\"\"\n        \n        try:\n            if model_key not in self.models:\n                if not self.load_model(model_key):\n                    return None\n            \n            model = self.models[model_key]\n            scaler = self.scalers.get(model_key)\n            \n            # 標準化を適用\n            if scaler:\n                X_scaled = scaler.transform(X)\n            else:\n                X_scaled = X\n            \n            prediction = model.predict(X_scaled)\n            \n            return prediction\n            \n        except Exception as e:\n            self.logger.error(f\"予測エラー: {str(e)}\")\n            return None\n    \n    def predict_proba(self, X: np.ndarray, model_key: str) -> Optional[np.ndarray]:\n        \"\"\"予測確率を取得（分類モデルのみ）\"\"\"\n        \n        try:\n            if model_key not in self.models:\n                if not self.load_model(model_key):\n                    return None\n            \n            model = self.models[model_key]\n            \n            if not hasattr(model, 'predict_proba'):\n                self.logger.warning(f\"モデル {model_key} は確率予測をサポートしていません\")\n                return None\n            \n            scaler = self.scalers.get(model_key)\n            \n            # 標準化を適用\n            if scaler:\n                X_scaled = scaler.transform(X)\n            else:\n                X_scaled = X\n            \n            probabilities = model.predict_proba(X_scaled)\n            \n            return probabilities\n            \n        except Exception as e:\n            self.logger.error(f\"確率予測エラー: {str(e)}\")\n            return None\n\n# グローバルインスタンス\nml_trainer = MLTrainer()"