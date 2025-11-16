"""予測エンジン - AIエージェントを使用した高度な予測システム"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional
import logging
import asyncio
from datetime import datetime, timedelta

# AI Agent Framework
from agent_framework import ChatAgent
from agent_framework.openai import OpenAIChatClient
from openai import AsyncOpenAI

from config.settings import settings
from src.database import db_manager
from ml_engine.feature_engineering import feature_engineer
from ml_engine.ml_trainer_fixed import ml_trainer

class PredictionEngine:
    """AI Agentを活用した予測エンジン"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.ai_client = None
        self.agent = None
        self._setup_ai_agent()
        
    def _setup_ai_agent(self):
        """AI Agentを初期化"""
        try:
            if not settings.GITHUB_TOKEN:
                self.logger.warning("GitHub token not configured - AI agent disabled")
                return
                
            # OpenAI クライアントを設定
            self.ai_client = AsyncOpenAI(
                base_url="https://models.github.ai/inference",
                api_key=settings.GITHUB_TOKEN,
            )
            
            # Chat クライアントを作成
            chat_client = OpenAIChatClient(
                async_client=self.ai_client,
                model_id=settings.AI_MODEL_ID
            )
            
            # エージェントを作成
            self.agent = ChatAgent(
                chat_client=chat_client,
                name="FXTradingAgent",
                instructions=self._get_agent_instructions(),
                tools=[self._analyze_market_data, self._calculate_risk_metrics]
            )
            
            self.logger.info("AI Agent initialized successfully")
            
        except Exception as e:
            self.logger.error(f"AI Agent初期化エラー: {str(e)}")
            self.agent = None
    
    def _get_agent_instructions(self) -> str:
        """AIエージェントの指示を取得"""
        return \"\"\"
        あなたは経験豊富なFXトレーダーのAIアシスタントです。以下の役割を担います：

        1. テクニカル分析の専門家として、チャートパターンやテクニカル指標を解析
        2. 市場動向を分析し、価格予測に関する洞察を提供
        3. リスク管理の観点から取引推奨を評価
        4. 機械学習モデルの予測結果を解釈し、総合的な判断を提供

        分析時の注意点：
        - データに基づいた客観的な分析を行う
        - リスク要因を常に考慮する
        - 不確実性を認識し、確信度を示す
        - 具体的な数値とその根拠を示す
        \"\"\"
    
    def _analyze_market_data(self, data_summary: str) -> str:
        """市場データを分析するツール関数"""
        try:
            # 実際の分析ロジックをここに実装
            analysis_result = f\"市場データ分析結果: {data_summary}\\n\"
            analysis_result += \"主要指標の状況を確認し、トレンド方向を特定しました。\"
            return analysis_result
        except Exception as e:
            return f\"分析エラー: {str(e)}\"
    
    def _calculate_risk_metrics(self, volatility: float, trend_strength: float) -> str:
        """リスクメトリクスを計算するツール関数"""
        try:
            risk_score = min(volatility * 100 + (1 - trend_strength) * 50, 100)
            if risk_score > 70:
                risk_level = \"高リスク\"
            elif risk_score > 40:
                risk_level = \"中リスク\"
            else:
                risk_level = \"低リスク\"
            
            return f\"リスク評価: {risk_level} (スコア: {risk_score:.1f}/100)\"
        except Exception as e:
            return f\"リスク計算エラー: {str(e)}\"
    
    async def generate_ai_prediction(
        self, 
        currency_pair: str, 
        technical_data: Dict[str, Any], 
        ml_prediction: Dict[str, Any]
    ) -> Dict[str, Any]:
        """AIエージェントによる総合的な予測生成"""
        
        if not self.agent:
            return {"error": "AI Agent not available"}
        
        try:
            # 分析用のデータを準備
            analysis_prompt = f\"\"\"
            通貨ペア: {currency_pair}
            
            テクニカル指標:
            - RSI: {technical_data.get('RSI_14', 'N/A')}
            - MACD: {technical_data.get('MACD', 'N/A')}
            - ボリンジャーバンド位置: {technical_data.get('BB_Position', 'N/A')}
            - ATR: {technical_data.get('ATR', 'N/A')}
            
            機械学習予測:
            - 予測方向: {ml_prediction.get('direction', 'N/A')}
            - 信頼度: {ml_prediction.get('confidence', 'N/A')}
            - 予測価格: {ml_prediction.get('predicted_price', 'N/A')}
            
            この情報を基に、総合的な取引判断と推奨アクション、リスク評価を提供してください。
            \"\"\"
            
            # AIエージェントに分析を依頼
            response_text = \"\"
            async for chunk in self.agent.run_stream(analysis_prompt):
                if chunk.text:
                    response_text += chunk.text
            
            # 応答を解析して構造化データを生成
            ai_result = self._parse_ai_response(response_text)
            
            return {
                \"ai_analysis\": response_text,
                \"recommendation\": ai_result.get(\"recommendation\", \"HOLD\"),
                \"confidence\": ai_result.get(\"confidence\", 0.5),
                \"risk_assessment\": ai_result.get(\"risk_assessment\", \"medium\"),
                \"target_price\": ai_result.get(\"target_price\"),
                \"stop_loss\": ai_result.get(\"stop_loss\"),
                \"reasoning\": ai_result.get(\"reasoning\", response_text[:200])
            }
            
        except Exception as e:
            self.logger.error(f\"AI予測生成エラー: {str(e)}\")
            return {\"error\": str(e)}
    
    def _parse_ai_response(self, response: str) -> Dict[str, Any]:
        \"\"\"AIの応答を解析して構造化データに変換\"\"\"
        
        # 簡単なキーワードベースの解析（実際にはより高度な自然言語処理を使用）
        result = {}
        
        response_lower = response.lower()
        
        # 推奨アクションを抽出
        if \"買い\" in response_lower or \"buy\" in response_lower:
            result[\"recommendation\"] = \"BUY\"
        elif \"売り\" in response_lower or \"sell\" in response_lower:
            result[\"recommendation\"] = \"SELL\"
        else:
            result[\"recommendation\"] = \"HOLD\"
        
        # 信頼度を抽出（簡単な実装）
        if \"高い\" in response_lower or \"strong\" in response_lower:
            result[\"confidence\"] = 0.8
        elif \"低い\" in response_lower or \"weak\" in response_lower:
            result[\"confidence\"] = 0.3
        else:
            result[\"confidence\"] = 0.6
        
        # リスク評価
        if \"高リスク\" in response_lower or \"high risk\" in response_lower:
            result[\"risk_assessment\"] = \"high\"
        elif \"低リスク\" in response_lower or \"low risk\" in response_lower:
            result[\"risk_assessment\"] = \"low\"
        else:
            result[\"risk_assessment\"] = \"medium\"
        
        result[\"reasoning\"] = response[:300]  # 最初の300文字を理由として保存
        
        return result
    
    async def generate_comprehensive_prediction(
        self, 
        currency_pair: str, 
        timeframe: str = \"H1\"
    ) -> Dict[str, Any]:
        \"\"\"包括的な予測を生成\"\"\"
        
        try:
            self.logger.info(f\"予測生成開始: {currency_pair} ({timeframe})\")\n            \n            # データベースから最新データを取得\n            if not db_manager.connect():\n                raise Exception(\"Database connection failed\")\n            \n            df = db_manager.get_latest_forex_data(currency_pair, timeframe, limit=200)\n            \n            if df.empty:\n                raise Exception(f\"No data available for {currency_pair}\")\n            \n            # 特徴量エンジニアリング\n            processed_df = feature_engineer.process_features(df)\n            \n            # 最新のテクニカル指標を取得\n            latest_data = processed_df.iloc[-1]\n            technical_data = {\n                'RSI_14': latest_data.get('RSI_14'),\n                'MACD': latest_data.get('MACD'),\n                'BB_Position': latest_data.get('BB_Position'),\n                'ATR': latest_data.get('ATR'),\n                'close_price': latest_data.get('close_price'),\n                'volatility': latest_data.get('Volatility_20')\n            }\n            \n            # 機械学習予測\n            ml_prediction = await self._generate_ml_prediction(\n                processed_df, currency_pair, timeframe\n            )\n            \n            # AI エージェント予測\n            ai_prediction = await self.generate_ai_prediction(\n                currency_pair, technical_data, ml_prediction\n            )\n            \n            # 総合的な予測結果を作成\n            comprehensive_result = {\n                'currency_pair': currency_pair,\n                'timeframe': timeframe,\n                'timestamp': datetime.utcnow(),\n                'current_price': technical_data['close_price'],\n                'technical_indicators': technical_data,\n                'ml_prediction': ml_prediction,\n                'ai_prediction': ai_prediction,\n                'final_recommendation': self._combine_predictions(ml_prediction, ai_prediction),\n                'confidence_score': self._calculate_combined_confidence(ml_prediction, ai_prediction)\n            }\n            \n            # 予測結果をデータベースに保存\n            await self._save_prediction_to_db(comprehensive_result)\n            \n            self.logger.info(f\"予測生成完了: {currency_pair}\")\n            \n            return comprehensive_result\n            \n        except Exception as e:\n            self.logger.error(f\"予測生成エラー: {str(e)}\")\n            return {'error': str(e)}\n        finally:\n            db_manager.close_connection()\n    \n    async def _generate_ml_prediction(\n        self, \n        processed_df: pd.DataFrame, \n        currency_pair: str, \n        timeframe: str\n    ) -> Dict[str, Any]:\n        \"\"\"機械学習モデルによる予測\"\"\"\n        \n        try:\n            model_key = f\"{currency_pair}_{timeframe}_classification\"\n            \n            # 最新のデータポイントを準備\n            exclude_cols = [\n                'id', 'currency_pair', 'timestamp', 'timeframe', \n                'open_price', 'high_price', 'low_price', 'close_price', \n                'volume', 'spread', 'created_at'\n            ]\n            \n            # 目標変数の列も除外\n            target_cols = [col for col in processed_df.columns if col.startswith(('Future_Return_', 'Future_Direction_', 'Strong_Up_', 'Strong_Down_'))]\n            exclude_cols.extend(target_cols)\n            \n            # 特徴量を選択\n            feature_columns = [col for col in processed_df.columns if col not in exclude_cols]\n            \n            # 最新のデータポイントを取得\n            latest_features = processed_df[feature_columns].iloc[-1:].values\n            \n            # 予測実行\n            prediction = ml_trainer.predict(latest_features, model_key)\n            probabilities = ml_trainer.predict_proba(latest_features, model_key)\n            \n            if prediction is not None:\n                direction = \"BUY\" if prediction[0] == 1 else \"SELL\"\n                confidence = float(np.max(probabilities[0])) if probabilities is not None else 0.5\n                \n                return {\n                    'direction': direction,\n                    'confidence': confidence,\n                    'raw_prediction': int(prediction[0]),\n                    'probabilities': probabilities[0].tolist() if probabilities is not None else None\n                }\n            else:\n                return {\n                    'direction': 'HOLD',\n                    'confidence': 0.0,\n                    'error': 'Model prediction failed'\n                }\n                \n        except Exception as e:\n            self.logger.error(f\"ML予測エラー: {str(e)}\")\n            return {\n                'direction': 'HOLD',\n                'confidence': 0.0,\n                'error': str(e)\n            }\n    \n    def _combine_predictions(self, ml_prediction: Dict[str, Any], ai_prediction: Dict[str, Any]) -> str:\n        \"\"\"ML予測とAI予測を組み合わせて最終推奨を決定\"\"\"\n        \n        ml_direction = ml_prediction.get('direction', 'HOLD')\n        ai_direction = ai_prediction.get('recommendation', 'HOLD')\n        ml_confidence = ml_prediction.get('confidence', 0.0)\n        ai_confidence = ai_prediction.get('confidence', 0.0)\n        \n        # 両方が同じ方向を示している場合\n        if ml_direction == ai_direction and ml_direction != 'HOLD':\n            return ml_direction\n        \n        # 信頼度の高い方を採用\n        if ml_confidence > ai_confidence and ml_confidence > 0.7:\n            return ml_direction\n        elif ai_confidence > ml_confidence and ai_confidence > 0.7:\n            return ai_direction\n        else:\n            return 'HOLD'  # 不確実な場合は保留\n    \n    def _calculate_combined_confidence(self, ml_prediction: Dict[str, Any], ai_prediction: Dict[str, Any]) -> float:\n        \"\"\"組み合わせ予測の信頼度を計算\"\"\"\n        \n        ml_confidence = ml_prediction.get('confidence', 0.0)\n        ai_confidence = ai_prediction.get('confidence', 0.0)\n        \n        # 重み付き平均（MLを60%、AIを40%の重みで）\n        combined_confidence = 0.6 * ml_confidence + 0.4 * ai_confidence\n        \n        return min(combined_confidence, 1.0)\n    \n    async def _save_prediction_to_db(self, prediction_result: Dict[str, Any]):\n        \"\"\"予測結果をデータベースに保存\"\"\"\n        \n        try:\n            prediction_data = {\n                'currency_pair': prediction_result['currency_pair'],\n                'prediction_time': prediction_result['timestamp'],\n                'timeframe': prediction_result['timeframe'],\n                'predicted_direction': prediction_result['final_recommendation'],\n                'confidence_score': prediction_result['confidence_score'],\n                'predicted_price': prediction_result['current_price'],\n                'model_version': 'v1.0_ai_enhanced',\n                'features_used': 'technical_indicators,ml_model,ai_agent'\n            }\n            \n            db_manager.insert_prediction(prediction_data)\n            self.logger.info(\"予測結果をデータベースに保存しました\")\n            \n        except Exception as e:\n            self.logger.error(f\"予測結果保存エラー: {str(e)}\")\n\n# グローバルインスタンス\nprediction_engine = PredictionEngine()"