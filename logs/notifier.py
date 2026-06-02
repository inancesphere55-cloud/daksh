# logs/notifier.py
import requests
import datetime
from config.settings import SystemConfig

class TelemetryEngine:
    def __init__(self):
        self.webhook_url = SystemConfig.DISCORD_WEBHOOK_URL

    def _send_discord_embed(self, embed_data):
        """Dispatches a structured JSON payload to the Discord API"""
        if not self.webhook_url:
            return # Silently skip if no URL is configured
            
        payload = {
            "username": "Shesha Finance AI",
            "avatar_url": "https://i.imgur.com/K1R9B12.png", # Placeholder for a sleek dark-mode icon
            "embeds": [embed_data]
        }
        
        try:
            requests.post(self.webhook_url, json=payload, timeout=5)
        except Exception as e:
            print(f"⚠️ [TELEMETRY FAULT] Could not ping mobile device: {e}")

    def alert_entry(self, symbol, side, size, price, z_score, obi):
        """Sends a high-end alert when a new position is opened"""
        color = 0x00FF00 if side == 'BUY' else 0xFF0000 # Green for Buy, Red for Sell
        
        embed = {
            "title": f"⚡ ALPHA EXECUTED | {side} {symbol}",
            "color": color,
            "description": "The quantitative matrix has locked onto an institutional volume anomaly.",
            "fields": [
                {"name": "Execution Price", "value": f"${price:,.2f}", "inline": True},
                {"name": "Position Size", "value": f"{size}", "inline": True},
                {"name": "Z-Score", "value": f"{z_score:+.2f} σ", "inline": True},
                {"name": "Order Book Imbalance", "value": f"{obi:+.2f}", "inline": True}
            ],
            "footer": {"text": "Krypto Shesha X - Enterprise Core"},
            "timestamp": datetime.datetime.utcnow().isoformat()
        }
        self._send_discord_embed(embed)

    def alert_exit(self, symbol, side, exit_price, pnl_usd, pnl_pct, reason):
        """Sends a clean profit/loss breakdown when a position is closed"""
        color = 0x00FF00 if pnl_usd > 0 else 0xFF0000
        
        embed = {
            "title": f"🛡️ POSITION CLOSED | {symbol}",
            "color": color,
            "description": f"**Trigger:** {reason}",
            "fields": [
                {"name": "Exit Price", "value": f"${exit_price:,.2f}", "inline": True},
                {"name": "Net PnL (USD)", "value": f"${pnl_usd:+.2f}", "inline": True},
                {"name": "Net Return", "value": f"{pnl_pct:+.2f}%", "inline": True}
            ],
            "footer": {"text": "Krypto Shesha X - Risk Engine"},
            "timestamp": datetime.datetime.utcnow().isoformat()
        }
        self._send_discord_embed(embed)