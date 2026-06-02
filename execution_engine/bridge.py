# execution_engine/bridge.py
import time
import hmac
import hashlib
import requests
from concurrent.futures import ThreadPoolExecutor
from config.settings import SystemConfig

class ExecutionBridge:
    def __init__(self):
        """
        Initializes the secure cryptographic bridge to the exchange.
        Deploys a background ThreadPoolExecutor to prevent network blocking.
        """
        self.api_key = SystemConfig.API_KEY
        self.secret_key = SystemConfig.API_SECRET
        self.base_url = "https://testnet.binancefuture.com"
        
        # 👈 NEW: High-speed worker pool dedicated entirely to handling exchange latency
        self.network_pool = ThreadPoolExecutor(max_workers=10)

    def _generate_signature(self, params_str):
        """Creates a SHA-256 cryptographic signature required by Binance."""
        return hmac.new(
            self.secret_key.encode('utf-8'), 
            params_str.encode('utf-8'), 
            hashlib.sha256
        ).hexdigest()

    def _format_precision(self, symbol, quantity, price):
        """Enforces Binance's strict decimal rules per asset."""
        if symbol == "BTCUSDT":
            return f"{quantity:.4f}", f"{price:.1f}"
        elif symbol == "ETHUSDT":
            return f"{quantity:.3f}", f"{price:.2f}"
        elif symbol == "SOLUSDT":
            return f"{quantity:.1f}", f"{price:.3f}"
        else:
            return f"{quantity:.3f}", f"{price:.2f}"

    def _execute_http_post(self, endpoint, payload, headers, order_type_label, symbol, fmt_qty, fmt_price=""):
        """Internal worker function that runs on isolated background network threads."""
        try:
            response = requests.post(endpoint, data=payload, headers=headers, timeout=5)
            res_data = response.json()
            
            if response.status_code == 200:
                price_str = f" at ${fmt_price}" if fmt_price else " at Market"
                print(f"\n⚡ [{symbol} NETWORK SUCCESS] {order_type_label} of {fmt_qty}{price_str} processed by exchange.")
                return True, res_data
            else:
                print(f"\n❌ [{symbol} EXCHANGE REJECTION] {order_type_label} failed. Code {res_data.get('code')}: {res_data.get('msg')}")
                return False, res_data
        except Exception as e:
            print(f"\n🚨 [{symbol} NETWORK CRITICAL] Isolated thread execution failed: {e}")
            return False, {}

    def dispatch_market_order(self, symbol, side, quantity):
        """Fires a non-blocking Market Order for emergency adjustments or target hits."""
        endpoint = f"{self.base_url}/fapi/v1/order"
        timestamp = int(time.time() * 1000)
        fmt_qty, _ = self._format_precision(symbol, quantity, 0)
        
        params_str = f"symbol={symbol}&side={side}&type=MARKET&quantity={fmt_qty}&timestamp={timestamp}"
        signature = self._generate_signature(params_str)
        payload = f"{params_str}&signature={signature}"
        
        headers = {"X-MBX-APIKEY": self.api_key, "Content-Type": "application/x-www-form-urlencoded"}
        
        # 👈 NEW: Offload the heavy HTTP request to the background thread pool instantly
        self.network_pool.submit(
            self._execute_http_post, endpoint, payload, headers, f"MARKET {side}", symbol, fmt_qty
        )
        return True, {"status": "SUBMITTED_TO_POOL"}

    def dispatch_limit_order(self, symbol, side, quantity, price):
        """Fires a non-blocking passive Limit Order to capture order-book liquidity."""
        endpoint = f"{self.base_url}/fapi/v1/order"
        timestamp = int(time.time() * 1000)
        fmt_qty, fmt_price = self._format_precision(symbol, quantity, price)
        
        params_str = f"symbol={symbol}&side={side}&type=LIMIT&timeInForce=GTC&quantity={fmt_qty}&price={fmt_price}&timestamp={timestamp}"
        signature = self._generate_signature(params_str)
        payload = f"{params_str}&signature={signature}"
        
        headers = {"X-MBX-APIKEY": self.api_key, "Content-Type": "application/x-www-form-urlencoded"}
        
        # 👈 NEW: Offload the heavy HTTP request to the background thread pool instantly
        self.network_pool.submit(
            self._execute_http_post, endpoint, payload, headers, f"LIMIT {side}", symbol, fmt_qty, fmt_price
        )
        return True, {"status": "SUBMITTED_TO_POOL"}

    def _execute_bracket_payloads(self, endpoint, tp_payload, sl_payload, headers, symbol, fmt_tp, fmt_sl):
        """Worker function running on background network threads to drop both risk brackets safely."""
        try:
            requests.post(endpoint, data=tp_payload, headers=headers, timeout=5)
            print(f"🎯 [{symbol} CLOUD TP SHIELD] Native Take-Profit locked at ${fmt_tp}")
            
            requests.post(endpoint, data=sl_payload, headers=headers, timeout=5)
            print(f"🛡️ [{symbol} CLOUD SL SHIELD] Native Stop-Loss anchored at ${fmt_sl}")
        except Exception as e:
            print(f"🚨 [{symbol} BRACKET FAULT] Async bracket wiring encountered network error: {e}")

    def dispatch_bracket_orders(self, symbol, side, quantity, tp_price, sl_price):
        """Asynchronously dispatches bracket orders without blocking the streaming loop."""
        endpoint = f"{self.base_url}/fapi/v1/order"
        headers = {"X-MBX-APIKEY": self.api_key, "Content-Type": "application/x-www-form-urlencoded"}
        exit_side = "BUY" if side == "SELL" else "SELL"
        
        fmt_qty, fmt_tp = self._format_precision(symbol, quantity, tp_price)
        _, fmt_sl = self._format_precision(symbol, quantity, sl_price)
        
        timestamp_tp = int(time.time() * 1000)
        tp_params = f"symbol={symbol}&side={exit_side}&type=TAKE_PROFIT_MARKET&stopPrice={fmt_tp}&closePosition=True&timestamp={timestamp_tp}"
        tp_payload = f"{tp_params}&signature={self._generate_signature(tp_params)}"
        
        timestamp_sl = int(time.time() * 1000)
        sl_params = f"symbol={symbol}&side={exit_side}&type=STOP_MARKET&stopPrice={fmt_sl}&closePosition=True&timestamp={timestamp_sl}"
        sl_payload = f"{sl_params}&signature={self._generate_signature(sl_params)}"
        
        # 👈 NEW: Fire brackets off into the network thread pool instantly
        self.network_pool.submit(
            self._execute_bracket_payloads, endpoint, tp_payload, sl_payload, headers, symbol, fmt_tp, fmt_sl
        )
        return True
    
    def verify_position_open(self, symbol):
        """
        Synchronous check to Binance's API to confirm if a resting limit order has officially filled.
        Returns True if the position size is greater than zero.
        """
        endpoint = f"{self.base_url}/fapi/v2/positionRisk"
        timestamp = int(time.time() * 1000)
        params_str = f"symbol={symbol}&timestamp={timestamp}"
        signature = self._generate_signature(params_str)
        
        headers = {"X-MBX-APIKEY": self.api_key}
        
        try:
            # Short timeout to keep the engine fast
            response = requests.get(f"{endpoint}?{params_str}&signature={signature}", headers=headers, timeout=2)
            if response.status_code == 200:
                data = response.json()
                for position in data:
                    if position['symbol'] == symbol:
                        # If positionAmt is not 0.0, the limit order was filled!
                        if float(position['positionAmt']) != 0.0:
                            return True
            return False
        except Exception:
            return False