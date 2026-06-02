# data_engine/streamer.py
import json
import queue
import time
import threading
import websocket

class SheshaDataEngine(threading.Thread):
    def __init__(self, data_queue, target_symbol):
        super().__init__()
        self.daemon = True
        self.data_queue = data_queue
        self.active = True
        self.ws = None
        self.symbol = target_symbol.lower() # Binance requires lowercase
        
        # 👈 NEW: Constructing the URL dynamically for each thread
        self.dynamic_url = f"wss://fstream.binance.com/ws/{self.symbol}@bookTicker"

    def on_message(self, ws, message):
        try:
            data = json.loads(message)
            packet = {
                'ask_price': float(data['a']),
                'ask_vol': float(data['A']),
                'bid_price': float(data['b']),
                'bid_vol': float(data['B'])
            }
            if not self.data_queue.full():
                self.data_queue.put_nowait(packet)
        except Exception:
            pass

    def on_error(self, ws, error):
        print(f"📡 [{self.symbol.upper()} DATA ERROR] {error}")

    def on_close(self, ws, close_status_code, close_msg):
        print(f"📡 [{self.symbol.upper()} DATA ENGINE] Connection lost. Reconnecting...")

    def on_open(self, ws):
        print(f"🟩 [{self.symbol.upper()} DATA ENGINE] Live Binance stream connected.")

    def run(self):
        while self.active:
            try:
                self.ws = websocket.WebSocketApp(
                    self.dynamic_url, # 👈 NOW USING THE DYNAMIC URL
                    on_open=self.on_open,
                    on_message=self.on_message,
                    on_error=self.on_error,
                    on_close=self.on_close
                )
                self.ws.run_forever(ping_interval=20, ping_timeout=8)
            except Exception:
                time.sleep(3)