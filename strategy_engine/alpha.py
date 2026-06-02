# strategy_engine/alpha.py
import time
import numpy as np
import requests
from config.settings import SystemConfig

class AlphaGenerator:
    def __init__(self, target_symbol): # 👈 THE FIX: Now it accepts the symbol!
        """
        Initializes the Institutional Microstructural Alpha Engine.
        Replaces retail lagging indicators with Order Flow Toxicity and Volume Z-Scores.
        """
        self.obi_bull_trigger = SystemConfig.OBI_BULL_TRIGGER
        self.obi_bear_trigger = SystemConfig.OBI_BEAR_TRIGGER
        self.minimum_history = 20  
        
        # Macro Trend Guardrails
        self.target_symbol = target_symbol # 👈 Uses the symbol passed by the Orchestrator
        self.macro_ema = 0.0
        self.last_macro_sync = 0.0
        self.sync_interval_secs = 300  
        
        # Microstructural Memory Arrays
        self.volume_history = []
        self.obi_history = []
        
        self._sync_macro_trend()

    def _sync_macro_trend(self):
        """Fetches historical 15-minute candles via REST API to build the macro structural trend"""
        url = "https://fapi.binance.com/fapi/v1/klines"
        params = {"symbol": self.target_symbol, "interval": "15m", "limit": 30}
        try:
            response = requests.get(url, params=params, timeout=5)
            if response.status_code == 200:
                klines = response.json()
                close_prices = [float(candle[4]) for candle in klines]
                
                prices_arr = np.array(close_prices)
                smoothing = 2 / (20 + 1)
                ema = prices_arr[0]
                for price in prices_arr[1:]:
                    ema = (price * smoothing) + (ema * (1 - smoothing))
                
                self.macro_ema = round(ema, 2)
                self.last_macro_sync = time.time()
                print(f"\n🧠 [QUANT MACRO SYNC] 15m Trend Boundary Set for {self.target_symbol}: ${self.macro_ema}")
        except Exception as e:
            print(f"\n⚠️ [STRATEGY ERROR] Failed to sync macro trend matrix for {self.target_symbol}: {e}")

    def calculate_price_z_score(self, current_price, price_history):
        """Calculates how many standard deviations the current price is from the statistical rolling mean"""
        prices = np.array(price_history)
        rolling_mean = np.mean(prices)
        rolling_std = np.std(prices)
        
        if rolling_std == 0:
            return 0.0
            
        z_score = (current_price - rolling_mean) / rolling_std
        return z_score

    def calculate_obi_acceleration(self, current_obi):
        """Measures the mathematical velocity/momentum change of order book imbalance"""
        self.obi_history.append(current_obi)
        if len(self.obi_history) > 5:
            self.obi_history.pop(0)
            
        if len(self.obi_history) < 3:
            return 0.0
            
        deltas = np.diff(self.obi_history)
        acceleration = deltas[-1] - deltas[-2] if len(deltas) >= 2 else 0.0
        return acceleration

    def evaluate_market(self, current_price, bid_vol, ask_vol, price_history):
        """
        The High-Intellectual Quant Matrix.
        Evaluates Order Flow Toxicity, Volume Acceleration, and Statistical Price Deviations.
        """
        if time.time() - self.last_macro_sync > self.sync_interval_secs:
            self._sync_macro_trend()

        if len(price_history) < self.minimum_history or self.macro_ema == 0.0:
            return "HOLD", 0.0, 0.0

        total_vol = bid_vol + ask_vol
        obi = (bid_vol - ask_vol) / total_vol if total_vol > 0 else 0.0
        obi_acceleration = self.calculate_obi_acceleration(obi)
        z_score = self.calculate_price_z_score(current_price, price_history)

        macro_bias = "BULL" if current_price > self.macro_ema else "BEAR"
        raw_signal = "HOLD"

        if obi >= self.obi_bull_trigger and obi_acceleration > 0.05 and (0.5 < z_score < 2.0):
            raw_signal = "BUY"
        elif obi <= self.obi_bear_trigger and obi_acceleration < -0.05 and (-2.0 < z_score < -0.5):
            raw_signal = "SELL"
        elif z_score <= -2.5 and obi >= 0.60:
            raw_signal = "BUY"
        elif z_score >= 2.5 and obi <= -0.60:
            raw_signal = "SELL"

        if raw_signal == "BUY" and macro_bias == "BULL":
            return "BUY", obi, z_score
        elif raw_signal == "SELL" and macro_bias == "BEAR":
            return "SELL", obi, z_score
            
        return "HOLD", obi, z_score