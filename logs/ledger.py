# logs/ledger.py
import sqlite3
import os
from datetime import datetime

class TradeLedger:
    def __init__(self, db_name="shesha_data.db"):
        """
        Initializes the Permanent Storage Engine.
        Creates a local SQLite database file to log every execution autonomously.
        """
        # Ensure the directory exists
        os.makedirs("logs", exist_ok=True)
        self.db_path = f"logs/{db_name}"
        self._initialize_db()

    def _initialize_db(self):
        """Builds the table schema if it doesn't already exist"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT,
                side TEXT,
                size REAL,
                entry_time TEXT,
                entry_price REAL,
                exit_time TEXT,
                exit_price REAL,
                pnl_usd REAL,
                pnl_pct REAL,
                status TEXT
            )
        ''')
        conn.commit()
        conn.close()

    def log_entry(self, symbol, side, size, entry_price):
        """Logs the opening of a position and returns the unique Trade ID"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        entry_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        cursor.execute('''
            INSERT INTO trades (symbol, side, size, entry_time, entry_price, status)
            VALUES (?, ?, ?, ?, ?, 'OPEN')
        ''', (symbol, side, size, entry_time, entry_price))
        
        trade_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return trade_id

    def log_exit(self, trade_id, exit_price):
        """Logs the closing of a position, calculates exact PnL, and seals the record"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        exit_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Fetch the entry data to calculate profit accurately
        cursor.execute('SELECT side, size, entry_price FROM trades WHERE id = ?', (trade_id,))
        row = cursor.fetchone()
        
        if row:
            side, size, entry_price = row
            if side == 'BUY':
                pnl_usd = (exit_price - entry_price) * size
                pnl_pct = ((exit_price - entry_price) / entry_price) * 100
            else: # SELL/SHORT
                pnl_usd = (entry_price - exit_price) * size
                pnl_pct = ((entry_price - exit_price) / entry_price) * 100
                
            cursor.execute('''
                UPDATE trades 
                SET exit_time = ?, exit_price = ?, pnl_usd = ?, pnl_pct = ?, status = 'CLOSED'
                WHERE id = ?
            ''', (exit_time, exit_price, pnl_usd, pnl_pct, trade_id))
            
            conn.commit()
            conn.close()
            return pnl_usd, pnl_pct
        
        conn.close()
        return 0.0, 0.0