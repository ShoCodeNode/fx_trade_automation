"""MetaTrader 5連携モジュール"""

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
import logging
from datetime import datetime
import time

from config.settings import settings
from src.database import db_manager

class MT5Connector:
    """MetaTrader 5との連携を管理するクラス"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.connected = False
        
    def connect(self) -> bool:
        """MT5に接続"""
        try:
            # MT5を初期化
            if not mt5.initialize(path=settings.MT5_PATH):
                self.logger.error("MT5 initialization failed")
                return False
            
            # ログイン
            if not mt5.login(
                login=settings.MT5_LOGIN,
                password=settings.MT5_PASSWORD,
                server=settings.MT5_SERVER
            ):
                error = mt5.last_error()
                self.logger.error(f"MT5 login failed: {error}")
                return False
            
            # 接続情報を取得
            account_info = mt5.account_info()
            if account_info:
                self.logger.info(f"MT5 connected - Account: {account_info.login}")
                self.logger.info(f"Balance: {account_info.balance} {account_info.currency}")
                self.connected = True
                return True
            else:
                self.logger.error("Failed to get account info")
                return False
                
        except Exception as e:
            self.logger.error(f"MT5 connection error: {str(e)}")
            return False
    
    def disconnect(self):
        """MT5から切断"""
        try:
            mt5.shutdown()
            self.connected = False
            self.logger.info("MT5 disconnected")
        except Exception as e:
            self.logger.error(f"MT5 disconnect error: {str(e)}")
    
    def get_account_info(self) -> Optional[Dict[str, Any]]:
        """アカウント情報を取得"""
        try:
            if not self.connected and not self.connect():
                return None
            
            account_info = mt5.account_info()
            if account_info:
                return {
                    'login': account_info.login,
                    'balance': account_info.balance,
                    'equity': account_info.equity,
                    'margin': account_info.margin,
                    'free_margin': account_info.margin_free,
                    'margin_level': account_info.margin_level,
                    'currency': account_info.currency,
                    'profit': account_info.profit
                }
            return None
            
        except Exception as e:
            self.logger.error(f"Account info error: {str(e)}")
            return None
    
    def get_symbol_info(self, symbol: str) -> Optional[Dict[str, Any]]:
        """シンボル情報を取得"""
        try:
            if not self.connected and not self.connect():
                return None
            
            symbol_info = mt5.symbol_info(symbol)
            if symbol_info:
                return {
                    'name': symbol_info.name,
                    'bid': symbol_info.bid,
                    'ask': symbol_info.ask,
                    'spread': symbol_info.spread,
                    'digits': symbol_info.digits,
                    'point': symbol_info.point,
                    'min_lot': symbol_info.volume_min,
                    'max_lot': symbol_info.volume_max,
                    'lot_step': symbol_info.volume_step,
                    'margin_required': symbol_info.margin_initial
                }
            return None
            
        except Exception as e:
            self.logger.error(f"Symbol info error: {str(e)}")
            return None
    
    def place_order(
        self,
        symbol: str,
        order_type: str,  # "BUY" or "SELL"
        lot_size: float,
        price: Optional[float] = None,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None,
        comment: str = "FX Auto Trading"
    ) -> Optional[int]:
        """注文を送信"""
        
        try:
            if not self.connected and not self.connect():
                return None
            
            # シンボル情報を取得
            symbol_info = mt5.symbol_info(symbol)
            if not symbol_info:
                self.logger.error(f"Symbol {symbol} not found")
                return None
            
            # 注文タイプを設定
            if order_type.upper() == "BUY":
                order_type_mt5 = mt5.ORDER_TYPE_BUY
                if price is None:
                    price = symbol_info.ask
            elif order_type.upper() == "SELL":
                order_type_mt5 = mt5.ORDER_TYPE_SELL
                if price is None:
                    price = symbol_info.bid
            else:
                self.logger.error(f"Invalid order type: {order_type}")
                return None
            
            # 注文リクエストを作成
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": lot_size,
                "type": order_type_mt5,
                "price": price,
                "deviation": 20,
                "magic": 234000,
                "comment": comment,
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
            
            # ストップロス・テイクプロフィットを設定
            if stop_loss:
                request["sl"] = stop_loss
            if take_profit:
                request["tp"] = take_profit
            
            # 注文を送信
            result = mt5.order_send(request)
            
            if result and result.retcode == mt5.TRADE_RETCODE_DONE:
                self.logger.info(f"Order placed successfully: {result.order}")
                return result.order
            else:
                error_msg = f"Order failed: {result.retcode if result else 'Unknown error'}"
                self.logger.error(error_msg)
                return None
                
        except Exception as e:
            self.logger.error(f"Place order error: {str(e)}")
            return None
    
    def get_positions(self) -> List[Dict[str, Any]]:
        """現在のポジションを取得"""
        try:
            if not self.connected and not self.connect():
                return []
            
            positions = mt5.positions_get()
            if positions:
                position_list = []
                for position in positions:
                    position_list.append({
                        'ticket': position.ticket,
                        'symbol': position.symbol,
                        'type': 'BUY' if position.type == 0 else 'SELL',
                        'volume': position.volume,
                        'price_open': position.price_open,
                        'price_current': position.price_current,
                        'profit': position.profit,
                        'swap': position.swap,
                        'comment': position.comment,
                        'time': datetime.fromtimestamp(position.time)
                    })
                return position_list
            return []
            
        except Exception as e:
            self.logger.error(f"Get positions error: {str(e)}")
            return []
    
    def close_position(self, ticket: int) -> bool:
        """ポジションを閉じる"""
        try:
            if not self.connected and not self.connect():
                return False
            
            # ポジション情報を取得
            position = mt5.positions_get(ticket=ticket)
            if not position:
                self.logger.error(f"Position {ticket} not found")
                return False
            
            position = position[0]
            
            # 決済注文を作成
            if position.type == 0:  # BUY position
                order_type = mt5.ORDER_TYPE_SELL
                price = mt5.symbol_info_tick(position.symbol).bid
            else:  # SELL position
                order_type = mt5.ORDER_TYPE_BUY
                price = mt5.symbol_info_tick(position.symbol).ask
            
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": position.symbol,
                "volume": position.volume,
                "type": order_type,
                "position": ticket,
                "price": price,
                "deviation": 20,
                "magic": 234000,
                "comment": "Close by system",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
            
            result = mt5.order_send(request)
            
            if result and result.retcode == mt5.TRADE_RETCODE_DONE:
                self.logger.info(f"Position {ticket} closed successfully")
                return True
            else:
                error_msg = f"Close position failed: {result.retcode if result else 'Unknown error'}"
                self.logger.error(error_msg)
                return False
                
        except Exception as e:
            self.logger.error(f"Close position error: {str(e)}")
            return False

class SignalGenerator:
    """取引シグナル生成クラス"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.mt5_connector = MT5Connector()
        
    def process_prediction_to_signal(
        self, 
        prediction_result: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """予測結果を取引シグナルに変換"""
        
        try:
            currency_pair = prediction_result['currency_pair']
            recommendation = prediction_result['final_recommendation']
            confidence = prediction_result['confidence_score']
            current_price = prediction_result['current_price']
            
            # 信頼度が閾値を下回る場合はシグナル生成しない
            if confidence < settings.ML_PREDICTION_THRESHOLD:
                self.logger.info(f"Confidence too low: {confidence} < {settings.ML_PREDICTION_THRESHOLD}")
                return None
            
            # HOLDの場合はシグナル生成しない
            if recommendation == 'HOLD':
                return None
            
            # MT5シンボル名に変換（OANDA形式からMT5形式へ）
            mt5_symbol = self._convert_to_mt5_symbol(currency_pair)
            
            # シンボル情報を取得
            symbol_info = self.mt5_connector.get_symbol_info(mt5_symbol)
            if not symbol_info:
                self.logger.error(f"Symbol info not available: {mt5_symbol}")
                return None
            
            # ロットサイズを計算
            lot_size = self._calculate_lot_size(symbol_info, confidence)
            
            # ストップロス・テイクプロフィットを計算
            stop_loss, take_profit = self._calculate_sl_tp(
                recommendation, current_price, symbol_info, prediction_result
            )
            
            signal = {
                'currency_pair': currency_pair,
                'mt5_symbol': mt5_symbol,
                'signal_type': recommendation,
                'entry_price': current_price,
                'lot_size': lot_size,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'confidence': confidence,
                'signal_time': datetime.utcnow(),
                'prediction_data': prediction_result
            }
            
            self.logger.info(f"Signal generated: {recommendation} {mt5_symbol} @ {current_price}")
            
            return signal
            
        except Exception as e:
            self.logger.error(f"Signal generation error: {str(e)}")
            return None
    
    def _convert_to_mt5_symbol(self, oanda_symbol: str) -> str:
        """OANDA形式からMT5形式にシンボル名を変換"""
        # 例: EUR_USD -> EURUSD
        return oanda_symbol.replace('_', '')
    
    def _calculate_lot_size(self, symbol_info: Dict[str, Any], confidence: float) -> float:
        """信頼度に基づいてロットサイズを計算"""
        
        # 基本ロットサイズ（設定から取得またはデフォルト）
        base_lot = 0.01
        
        # 信頼度に基づいて調整
        confidence_multiplier = min(confidence * 2, 1.5)  # 最大1.5倍
        
        calculated_lot = base_lot * confidence_multiplier
        
        # シンボルの制限に合わせて調整
        min_lot = symbol_info.get('min_lot', 0.01)
        max_lot = symbol_info.get('max_lot', 1.0)
        lot_step = symbol_info.get('lot_step', 0.01)
        
        # ステップサイズに合わせて調整
        calculated_lot = round(calculated_lot / lot_step) * lot_step
        
        # 範囲内に収める
        final_lot = max(min_lot, min(calculated_lot, max_lot))
        
        return final_lot
    
    def _calculate_sl_tp(
        self, 
        signal_type: str, 
        entry_price: float, 
        symbol_info: Dict[str, Any],
        prediction_result: Dict[str, Any]
    ) -> Tuple[Optional[float], Optional[float]]:
        """ストップロス・テイクプロフィットを計算"""
        
        try:
            # ATRまたはスプレッドベースでSL/TPを計算
            atr = prediction_result.get('technical_indicators', {}).get('ATR', 0.001)
            spread = symbol_info.get('spread', 0) * symbol_info.get('point', 0.0001)
            
            # ATRが小さすぎる場合は最小値を使用
            risk_distance = max(atr * 2, spread * 5, 0.0020)  # 最小20pips
            reward_distance = risk_distance * 2  # リスクリワード比 1:2
            
            if signal_type == 'BUY':
                stop_loss = entry_price - risk_distance
                take_profit = entry_price + reward_distance
            else:  # SELL
                stop_loss = entry_price + risk_distance
                take_profit = entry_price - reward_distance
            
            # 価格を適切な桁数に丸める
            digits = symbol_info.get('digits', 5)
            stop_loss = round(stop_loss, digits)
            take_profit = round(take_profit, digits)
            
            return stop_loss, take_profit
            
        except Exception as e:
            self.logger.error(f"SL/TP calculation error: {str(e)}")
            return None, None
    
    def execute_signal(self, signal: Dict[str, Any]) -> bool:
        """シグナルを実際の取引として執行"""
        
        try:
            # MT5に接続
            if not self.mt5_connector.connect():
                return False
            
            # 注文を送信
            ticket = self.mt5_connector.place_order(
                symbol=signal['mt5_symbol'],
                order_type=signal['signal_type'],
                lot_size=signal['lot_size'],
                price=None,  # 成行注文
                stop_loss=signal['stop_loss'],
                take_profit=signal['take_profit'],
                comment=f"AI Signal {signal['confidence']:.2f}"
            )
            
            if ticket:
                # データベースのシグナルステータスを更新
                self._update_signal_status_in_db(signal, 'EXECUTED', ticket)
                self.logger.info(f"Signal executed successfully: Ticket {ticket}")
                return True
            else:
                self._update_signal_status_in_db(signal, 'FAILED')
                return False
                
        except Exception as e:
            self.logger.error(f"Signal execution error: {str(e)}")
            self._update_signal_status_in_db(signal, 'FAILED')
            return False
    
    def _update_signal_status_in_db(
        self, 
        signal: Dict[str, Any], 
        status: str, 
        ticket: Optional[int] = None
    ):
        """データベースのシグナルステータスを更新"""
        try:
            # シグナルIDが必要（実装時に追加）
            # db_manager.update_signal_status(signal_id, status, ticket)
            pass
        except Exception as e:
            self.logger.error(f"Signal status update error: {str(e)}")

# グローバルインスタンス
mt5_connector = MT5Connector()
signal_generator = SignalGenerator()