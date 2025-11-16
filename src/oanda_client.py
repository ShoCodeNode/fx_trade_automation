"""OANDA API連携モジュール"""

import oandapyV20
import oandapyV20.endpoints.instruments as instruments
import oandapyV20.endpoints.accounts as accounts
import oandapyV20.endpoints.pricing as pricing
from oandapyV20.exceptions import V20Error
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import logging
import time

from config.settings import settings

class OANDAClient:
    """OANDA APIクライアント"""
    
    def __init__(self):
        self.api_key = settings.OANDA_API_KEY
        self.account_id = settings.OANDA_ACCOUNT_ID
        self.environment = settings.OANDA_ENVIRONMENT
        self.api_url = settings.OANDA_API_URL
        
        # APIクライアントを初期化
        self.client = oandapyV20.API(
            access_token=self.api_key,
            environment=self.environment
        )
        
        self.logger = logging.getLogger(__name__)
        
    def validate_connection(self) -> bool:
        """OANDA API接続を検証"""
        try:
            # アカウント情報を取得してテスト
            request = accounts.AccountDetails(self.account_id)
            response = self.client.request(request)
            
            self.logger.info(f"Connected to OANDA account: {response['account']['id']}")
            self.logger.info(f"Account currency: {response['account']['currency']}")
            self.logger.info(f"Account balance: {response['account']['balance']}")
            
            return True
        except V20Error as e:
            self.logger.error(f"OANDA API connection failed: {e}")
            return False
        except Exception as e:
            self.logger.error(f"Unexpected error during connection test: {e}")
            return False
    
    def get_historical_data(
        self,
        instrument: str,
        granularity: str = "H1",
        count: int = 500,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None
    ) -> pd.DataFrame:
        """過去の為替データを取得
        
        Args:
            instrument: 通貨ペア (例: "EUR_USD")
            granularity: 時間枠 ("M1", "M5", "M15", "M30", "H1", "H4", "D")
            count: 取得するキャンドル数
            from_date: 開始日時
            to_date: 終了日時
        
        Returns:
            pandas.DataFrame: OHLCV データ
        """
        try:
            params = {
                "granularity": granularity,
                "count": count
            }
            
            if from_date:
                params["from"] = from_date.strftime("%Y-%m-%dT%H:%M:%S.000000000Z")
            if to_date:
                params["to"] = to_date.strftime("%Y-%m-%dT%H:%M:%S.000000000Z")
            
            request = instruments.InstrumentsCandles(
                instrument=instrument,
                params=params
            )
            
            response = self.client.request(request)
            
            # データをDataFrameに変換
            candles_data = []
            for candle in response['candles']:
                if candle['complete']:  # 完成したキャンドルのみ
                    candle_data = {
                        'currency_pair': instrument,
                        'timestamp': pd.to_datetime(candle['time']),
                        'timeframe': granularity,
                        'open_price': float(candle['mid']['o']),
                        'high_price': float(candle['mid']['h']),
                        'low_price': float(candle['mid']['l']),
                        'close_price': float(candle['mid']['c']),
                        'volume': int(candle['volume'])
                    }
                    candles_data.append(candle_data)
            
            df = pd.DataFrame(candles_data)
            
            if not df.empty:
                df = df.sort_values('timestamp')
                df.reset_index(drop=True, inplace=True)
                self.logger.info(f"Retrieved {len(df)} candles for {instrument} ({granularity})")
            else:
                self.logger.warning(f"No data retrieved for {instrument} ({granularity})")
            
            return df
            
        except V20Error as e:
            self.logger.error(f"Failed to get historical data: {e}")
            return pd.DataFrame()
        except Exception as e:
            self.logger.error(f"Unexpected error getting historical data: {e}")
            return pd.DataFrame()
    
    def get_current_prices(self, instruments_list: List[str]) -> Dict[str, Dict[str, float]]:
        """現在の価格を取得
        
        Args:
            instruments_list: 通貨ペアのリスト
        
        Returns:
            Dict: {instrument: {"bid": price, "ask": price, "spread": spread}}
        """
        try:
            params = {
                "instruments": ",".join(instruments_list)
            }
            
            request = pricing.PricingInfo(
                accountID=self.account_id,
                params=params
            )
            
            response = self.client.request(request)
            
            prices = {}
            for price_data in response['prices']:
                instrument = price_data['instrument']
                bid = float(price_data['bids'][0]['price'])
                ask = float(price_data['asks'][0]['price'])
                spread = ask - bid
                
                prices[instrument] = {
                    "bid": bid,
                    "ask": ask,
                    "spread": spread,
                    "timestamp": pd.to_datetime(price_data['time'])
                }
            
            self.logger.info(f"Retrieved current prices for {len(prices)} instruments")
            return prices
            
        except V20Error as e:
            self.logger.error(f"Failed to get current prices: {e}")
            return {}
        except Exception as e:
            self.logger.error(f"Unexpected error getting current prices: {e}")
            return {}
    
    def get_account_summary(self) -> Dict[str, Any]:
        """アカウント情報を取得"""
        try:
            request = accounts.AccountSummary(self.account_id)
            response = self.client.request(request)
            
            account_info = {
                'account_id': response['account']['id'],
                'currency': response['account']['currency'],
                'balance': float(response['account']['balance']),
                'unrealized_pl': float(response['account']['unrealizedPL']),
                'realized_pl': float(response['account']['realizedPL']),
                'margin_used': float(response['account']['marginUsed']),
                'margin_available': float(response['account']['marginAvailable']),
                'open_trade_count': int(response['account']['openTradeCount']),
                'open_position_count': int(response['account']['openPositionCount'])
            }
            
            return account_info
            
        except V20Error as e:
            self.logger.error(f"Failed to get account summary: {e}")
            return {}
        except Exception as e:
            self.logger.error(f"Unexpected error getting account summary: {e}")
            return {}
    
    def collect_data_for_instruments(
        self, 
        instruments_list: Optional[List[str]] = None,
        granularities: Optional[List[str]] = None,
        count: int = 100
    ) -> List[Dict[str, Any]]:
        """複数の通貨ペアと時間枠のデータを一括取得
        
        Args:
            instruments_list: 通貨ペアのリスト（Noneの場合は設定から取得）
            granularities: 時間枠のリスト（Noneの場合は設定から取得）
            count: 各時間枠で取得するキャンドル数
        
        Returns:
            List[Dict]: 全データのリスト
        """
        if instruments_list is None:
            instruments_list = settings.CURRENCY_PAIRS
        
        if granularities is None:
            granularities = ["M15", "H1", "H4", "D"]
        
        all_data = []
        
        for instrument in instruments_list:
            for granularity in granularities:
                try:
                    # レート制限を考慮して少し待機
                    time.sleep(0.5)
                    
                    df = self.get_historical_data(
                        instrument=instrument,
                        granularity=granularity,
                        count=count
                    )
                    
                    if not df.empty:
                        # DataFrameを辞書のリストに変換
                        records = df.to_dict('records')
                        all_data.extend(records)
                        
                except Exception as e:
                    self.logger.error(f"Failed to collect data for {instrument} {granularity}: {e}")
                    continue
        
        self.logger.info(f"Collected total {len(all_data)} records")
        return all_data

# グローバルインスタンス
oanda_client = OANDAClient()