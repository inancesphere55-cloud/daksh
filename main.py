# main.py
import threading
import time
from config.settings import SystemConfig
from core.orchestrator import SheshaOrchestrator

def boot_symbol_thread(symbol):
    """Spawns an isolated memory space and execution thread for a specific asset"""
    print(f"🧵 [THREAD INITIATED] Activating Enterprise Core for {symbol}...")
    try:
        orchestrator = SheshaOrchestrator(symbol)
        orchestrator.start_engines()
    except Exception as e:
        print(f"❌ [THREAD CRASH] {symbol} encountered an unexpected error: {e}")

def boot_sequence():
    print("=========================================================================")
    print("           KRYPTO SHESHA X - THREE-PAIR TARGETED CLUSTER                 ")
    print("=========================================================================")
    
    # Strictly pull the 3 symbols from your config settings
    symbols = SystemConfig.TARGET_SYMBOLS
    active_threads = []
    
    # Launch a dedicated quantitative engine for each of the three assets
    for sym in symbols:
        t = threading.Thread(target=boot_symbol_thread, args=(sym,))
        t.daemon = True  # Clean shutdown on Ctrl+C
        active_threads.append(t)
        t.start()
        
        # Paced delay to let network handshakes open smoothly
        time.sleep(1.5) 
        
    # Keep main execution thread active
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 [MASTER SHUTDOWN] Terminating targeted cluster threads safely...")

if __name__ == "__main__":
    boot_sequence()