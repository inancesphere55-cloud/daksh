# core/orchestrator.py
import time
# Add this to your imports at the top:
from strategy_engine.ml_filter import SheshaMLAgent
from queue import Queue, Empty
from config.settings import SystemConfig
from data_engine.streamer import SheshaDataEngine
from strategy_engine.alpha import AlphaGenerator
from risk_engine.calculator import SheshaRiskManager
from execution_engine.bridge import ExecutionBridge
from logs.ledger import TradeLedger
from logs.notifier import TelemetryEngine

class SheshaOrchestrator:
    def __init__(self, target_asset):
        self.target_asset = target_asset
        print(f"🧠 Booting Neural Orchestrator for {self.target_asset}...")
        self.data_queue = Queue()
        
        self.streamer = SheshaDataEngine(self.data_queue, self.target_asset) 
        self.strategy = AlphaGenerator(self.target_asset)
        self.ml_agent = SheshaMLAgent()
        self.risk = SheshaRiskManager()
        self.execution = ExecutionBridge()
        self.ledger = TradeLedger()  
        self.telemetry = TelemetryEngine()
        
        self.price_history = []
        self.in_position = False
        self.pending_entry = False # 👈 NEW: The "Waiting for Fill" state
        self.pos_side = None
        self.entry_price = 0.0
        self.pos_size = 0.0
        self.tp_price = 0.0
        self.sl_price = 0.0
        self.active_trade_id = None
        self.last_log_time = 0.0 

    def start_engines(self):
        self.streamer.start()
        print(f"🚀 {self.target_asset} sub-systems online. Handing over to Master Control Loop...\n")
        self.run_master_loop()

    def run_master_loop(self):
        target_asset = self.target_asset 
        
        while True:
            try:
                packet = self.data_queue.get(timeout=1)
                current_price = packet['ask_price']
                
                self.price_history.append(current_price)
                if len(self.price_history) > 50:
                    self.price_history.pop(0)

                # ------------------------------------------------------------------
                # COMPONENT A: ACTIVE POSITION MANAGEMENT
                # ------------------------------------------------------------------
                if self.in_position:
                    new_sl, changed = self.risk.evaluate_trailing_stop(current_price, self.entry_price, self.sl_price, self.pos_side)
                    if changed:
                        self.sl_price = new_sl
                    
                    tp_dist = abs(self.tp_price - current_price)
                    
                    if time.time() - self.last_log_time > 1.5:
                        print(f"🛡️ [{target_asset} MANAGEMENT] Active {self.pos_side} | Price: ${current_price:.2f} | Dist to TP: ${tp_dist:.2f}")
                        self.last_log_time = time.time()

                    # Verify if the exchange cloud already closed our trade
                    if not self.execution.verify_position_open(target_asset):
                        # If the position no longer exists, a cloud bracket was hit!
                        reason = "🎯 CLOUD BRACKET EXECUTED (POSITION CLOSED)"
                        print(f"\n🚨 [{target_asset} RISK VECTOR EXECUTED] {reason}")
                        
                        pnl_usd, pnl_pct = self.ledger.log_exit(self.active_trade_id, current_price)
                        print(f"💾 [SQL SYSTEM LEDGER] Sealed Record. PnL: ${pnl_usd:.2f} ({pnl_pct:+.2f}%)")
                        
                        self.in_position = False
                        self.active_trade_id = None
                        print(f"🟩 [{target_asset} STATE RESET] Systems returned to active structural searching.\n")

                # ------------------------------------------------------------------
                # COMPONENT B: PENDING FILL STATE (THE GHOST BRACKET FIX)
                # ------------------------------------------------------------------
                elif self.pending_entry:
                    if time.time() - self.last_log_time > 2.0:
                        print(f"⏳ [{target_asset} PENDING] Limit order resting. Waiting for market fill...")
                        self.last_log_time = time.time()
                        
                        # Check exchange every 2 seconds to see if order filled
                        if self.execution.verify_position_open(target_asset):
                            print(f"\n✅ [{target_asset} EXECUTION VERIFIED] Order Filled! Deploying Cloud Shields...")
                            self.pending_entry = False
                            self.in_position = True
                            self.active_trade_id = self.ledger.log_entry(target_asset, self.pos_side, self.pos_size, self.entry_price)
                            
                            # 1. Calculate ATR Volatility Brackets
                            self.tp_price, self.sl_price = self.risk.generate_volatility_brackets(target_asset, self.entry_price, self.pos_side)
                            
                            # 2. Fire the native brackets to the exchange NOW that the position is open
                            self.execution.dispatch_bracket_orders(
                                target_asset, self.pos_side, self.pos_size, self.tp_price, self.sl_price
                            )

                # ------------------------------------------------------------------
                # COMPONENT C: STRATEGY SCANNING
                # ------------------------------------------------------------------
                # ------------------------------------------------------------------
                # COMPONENT C: STRATEGY SCANNING & AGENTIC AI FILTER
                # ------------------------------------------------------------------
                else:
                    signal, obi, z_score = self.strategy.evaluate_market(
                        current_price, packet['bid_vol'], packet['ask_vol'], self.price_history
                    )
                    
                    if time.time() - self.last_log_time > 1.5:
                        print(f"📊 [{target_asset} SCANNING] Price: ${current_price:.2f} | OBI: {obi:+.2f} | Z-Score: {z_score:+.2f}σ")
                        self.last_log_time = time.time()

                    if signal in ["BUY", "SELL"]:
                        if not self.risk.is_liquidity_safe(packet['ask_price'], packet['bid_price']):
                            continue

                        # 👈 NEW: AGENTIC AI MACHINE LEARNING VETO MATRIX
                        is_approved, ml_confidence = self.ml_agent.evaluate_trade(target_asset, signal, obi, z_score)
                        
                        if not is_approved:
                            # The AI blocked the trade!
                            print(f"\n🛑 [ML VETO] {target_asset} {signal} Blocked by Agentic AI. Success Probability: {ml_confidence*100:.1f}% (Threshold: 65%)")
                            continue # Skip the rest of the loop and go back to scanning
                            
                        # If approved, proceed with execution
                        print(f"\n✅ [ML APPROVED] {target_asset} {signal} Authorized. AI Confidence: {ml_confidence*100:.1f}%")

                        self.pos_size = self.risk.calculate_position_size(current_price)
                        limit_price = packet['bid_price'] if signal == 'BUY' else packet['ask_price']
                        
                        print(f"⚡ [ALPHA MATRIX VERIFIED] Placing Maker {signal} {target_asset} | Size: {self.pos_size} | Price: ${limit_price:.2f}")
                        success, _ = self.execution.dispatch_limit_order(target_asset, signal, self.pos_size, limit_price)
                        
                        if success:
                            self.pending_entry = True 
                            self.pos_side = signal
                            self.entry_price = limit_price
                            self.telemetry.alert_entry(target_asset, signal, self.pos_size, self.entry_price, z_score, obi)
            except Empty:
                continue
            except KeyboardInterrupt:
                break