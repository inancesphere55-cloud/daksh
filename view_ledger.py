# view_ledger.py
import sqlite3
import os

def generate_dashboard():
    db_path = "logs/shesha_data.db"
    
    if not os.path.exists(db_path):
        print("⚠️ No database found. The engine needs to execute a trade first!")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT symbol, side, size, entry_price, exit_price, pnl_usd, pnl_pct 
            FROM trades 
            WHERE status = 'CLOSED'
        ''')
        closed_trades = cursor.fetchall()
        
        if not closed_trades:
            print("==========================================================")
            print("       KRYPTO SHESHA X - ENTERPRISE RISK ANALYTICS        ")
            print("==========================================================")
            print("   Status: Operational. No closed records found in SQL database.")
            print("           Awaiting active target resolution (TP/SL).")
            print("==========================================================")
            return

        total_trades = len(closed_trades)
        gross_profits = sum(t[5] for t in closed_trades if t[5] > 0)
        gross_losses = abs(sum(t[5] for t in closed_trades if t[5] <= 0))
        winning_trades = [t for t in closed_trades if t[5] > 0]
        losing_trades = [t for t in closed_trades if t[5] <= 0]
        
        # Calculate Advanced Quant Metrics
        win_rate = (len(winning_trades) / total_trades) * 100
        net_pnl = gross_profits - gross_losses
        
        # Profit Factor = Gross Profits / Gross Losses (Institutional Standard Goal is > 1.5)
        profit_factor = gross_profits / gross_losses if gross_losses > 0 else gross_profits if gross_profits > 0 else 1.0
        
        avg_win = np.mean([t[5] for t in winning_trades]) if winning_trades else 0.0
        avg_loss = np.mean([abs(t[5]) for t in losing_trades]) if losing_trades else 0.0
        win_loss_ratio = avg_win / avg_loss if avg_loss > 0 else avg_win

        print("\n=====================================================================")
        print("             KRYPTO SHESHA X - RISK MANAGEMENT ENGINE                ")
        print("=====================================================================")
        print(f" 📊 Operational Capacity : {total_trades} Closed Placements")
        print(f" 🎯 Algorithmic Win Rate : {win_rate:.1f}%")
        print(f" 💎 Net Capital Return   : ${net_pnl:+.2f}")
        print("---------------------------------------------------------------------")
        print(f" 📈 Institutional Profit Factor : {profit_factor:.2f}  (Target: >1.50)")
        print(f" ⚖️ Risk Reward Ratio (W/L)    : {win_loss_ratio:.2f}")
        print(f" 💸 Avg Win: ${avg_win:+.2f}  |  Avg Loss: ${avg_loss:+.2f}")
        print("---------------------------------------------------------------------")
        print(f"{'SYMBOL':<10} | {'SIDE':<5} | {'SIZE':<8} | {'ENTRY':<10} | {'EXIT':<10} | {'NET PNL':<10}")
        print("---------------------------------------------------------------------")
        
        for t in closed_trades[-15:]:
            symbol, side, size, entry, exit_price, pnl_usd, pnl_pct = t
            print(f"{symbol:<10} | {side:<5} | {size:<8} | ${entry:<9.2f} | ${exit_price:<9.2f} | ${pnl_usd:<+10.2f}")
            
        print("=====================================================================\n")

    except sqlite3.Error as e:
        print(f"🚨 Database Engine Read Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    import numpy as np # Dynamic dependency injection check
    generate_dashboard()