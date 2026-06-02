# config/settings.py

class SystemConfig:
    # -----------------------------------------
    # 1. API & EXCHANGE ROUTING
    # -----------------------------------------
    EXCHANGE = "BINANCE_FUTURES_TESTNET"
    API_KEY = "HISxKXTQKbQ3wmeO61r6PiNWkzHX9Ka11jtcNMvJcFtFaWT4beiwxI4gbgS2bIYK"
    API_SECRET = "UytjAXN62aCiKpEz2oyddo0BFRdqpXyAC4fQkzZlUbBMsOaPIdyiXxcqLxBuuUjm"
    WS_URL = "wss://fstream.binance.com/ws/btcusdt@bookTicker"

    # -----------------------------------------
    # 2. PORTFOLIO & RISK LIMITS
    # -----------------------------------------
    BASE_CAPITAL = 5000.0           # Starting capital simulation
    MAX_RISK_PER_TRADE = 0.02       # 2% max risk per position
    MAX_OPEN_POSITIONS = 1          # Prevents over-leveraging
    
    # -----------------------------------------
    # 3. STRATEGY THRESHOLDS
    # -----------------------------------------
    TARGET_SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
    OBI_BULL_TRIGGER = 0.55         # Required institutional buy pressure
    OBI_BEAR_TRIGGER = -0.55        # Required institutional sell pressure
    
    # -----------------------------------------
    # 4. AUTONOMOUS TARGET BRACKETS
    # -----------------------------------------
    TAKE_PROFIT_PCT = 0.015         # +1.5% target
    STOP_LOSS_PCT = 0.0075          # -0.75% strict stop
    TRAIL_ACTIVATION = 0.005        # Start trailing after +0.5% in profit
    TRAIL_DISTANCE = 0.003          # Keep stop 0.3% behind current price

    # -----------------------------------------
    # 5. MOBILE TELEMETRY (DISCORD)
    # -----------------------------------------
    # You will paste your actual Discord Webhook URL here later
    DISCORD_WEBHOOK_URL = "https://discord.com/api/webhooks/1511231218807734282/fMsY6GFI5D11-SP_0HKe69uinZh4EG_xRe6UyVIr_7rlKGd1w1BCney97XLwmT7xCHZp"