import MetaTrader5 as mt5
import pandas as pd
import time
import datetime
import logging
from strategy import apply_institutional_strategy
from news_filter import is_news_safe

# 1. Setup Logger
logger = logging.getLogger("AlphaBot")
logger.setLevel(logging.DEBUG) # Catch everything

# 2. File Handler (The "Black Box" - logs everything)
file_handler = logging.FileHandler('trading_bot.log')
file_handler.setLevel(logging.DEBUG)
file_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(file_formatter)

# 3. Console Handler (The "Dashboard" - clean and focused)
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO) # Only show INFO and above
console_formatter = logging.Formatter('[%(asctime)s] %(message)s', datefmt='%H:%M:%S')
console_handler.setFormatter(console_formatter)

# Add handlers to logger
logger.addHandler(file_handler)
logger.addHandler(console_handler)

# bot_core.py - Main Bot Logic
def connect_mt5():
    if not mt5.initialize():
        print(f"MT5 initialization failed, error code: {mt5.last_error()}")
        quit()
    print("Successfully connected to MetaTrader 5")

def get_data(symbol, timeframe, n_candles):
    rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, n_candles)
    if rates is None:
        print(f"Failed to get data for {symbol}")
        return None
    df = pd.DataFrame(rates)
    df['time'] = pd.to_datetime(df['time'], unit='s')
    return df

def calculate_lot_size(symbol, risk_pct, sl_pips, max_dollar_loss=15.0):
    account_info = mt5.account_info()
    if account_info is None:
        return 0.01
    
    balance = account_info.balance
    risk_amount = balance * risk_pct
    
    # Ensure risk amount never exceeds the $15 hard cap
    final_risk_dollars = min(risk_amount, max_dollar_loss)
    
    symbol_info = mt5.symbol_info(symbol)
    point = symbol_info.point
    tick_value = symbol_info.trade_tick_value
    tick_size = symbol_info.trade_tick_size
    
    # Calculate stop loss in points
    sl_points = sl_pips * 10 
    
    # Risk per lot calculation
    # Formula: Risk Amount / (SL in Points * (Tick Value / Tick Size) * Points per Unit)
    if sl_points == 0: return 0.01
    
    # Calculate theoretical lot size
    lot_step = symbol_info.volume_step
    raw_lot = final_risk_dollars / (sl_points * (tick_value / (tick_size / point)))
    
    # Round to nearest lot step and respect broker limits
    lot = round(raw_lot / lot_step) * lot_step
    lot = max(symbol_info.volume_min, min(symbol_info.volume_max, lot))
    
    return float(round(lot, 2))

def open_trade(symbol, action, risk_pct, sl_pips, tp_pips):
    tick = mt5.symbol_info_tick(symbol)
    symbol_info = mt5.symbol_info(symbol)
    if tick is None or symbol_info is None:
        return None

    # Dynamically calculate lot size based on 1-2% risk or $15 cap
    lot_size = calculate_lot_size(symbol, risk_pct, sl_pips)
    
    point = symbol_info.point
    price = tick.ask if action == "buy" else tick.bid
    
    if action == "buy":
        sl = price - (sl_pips * 10 * point)
        tp = price + (tp_pips * 10 * point)
    else:
        sl = price + (sl_pips * 10 * point)
        tp = price - (tp_pips * 10 * point)

    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": symbol,
        "volume": lot_size,
        "type": mt5.ORDER_TYPE_BUY if action == "buy" else mt5.ORDER_TYPE_SELL,
        "price": price,
        "sl": sl,
        "tp": tp,
        "magic": 123456,
        "comment": "Alpha-Risk-Managed",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_IOC,
    }
    
    result = mt5.order_send(request)
    if result.retcode != mt5.TRADE_RETCODE_DONE:
        print(f"Trade failed: {result.comment}")
    else:
        print(f"Trade SUCCESS: {action.upper()} {symbol} | Lots: {lot_size} | SL: {sl}")
    return result

def run_bot():
    SYMBOLS = ["GOLD", "US30Cash", "OILCash"] 
    TIMEFRAME = mt5.TIMEFRAME_M5
    RISK_PER_TRADE = 0.01  # 1% risk
    
    print("--- ALPHA BOT ACTIVE: RISK CAP $15 ---")
    
    while True:
        if not mt5.terminal_info():
            connect_mt5()

        # Get the current time for the heartbeat
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        

        # Check News Before Trading
        # if not is_news_safe():
        #     time.sleep(30)
        #     continue

        for symbol in SYMBOLS:
            df = get_data(symbol, TIMEFRAME, 200)
            if df is None: continue

            # Fetch current price for the heartbeat display
            tick = mt5.symbol_info_tick(symbol)
            price = tick.bid if tick else "N/A"

            is_buy, is_sell = apply_institutional_strategy(df)
            positions = mt5.positions_get(symbol=symbol)

            # --- HEARTBEAT PRINT ---
            # This keeps the terminal moving so you know it's not stuck
            signal_status = "BUY 🚀" if is_buy else "SELL 📉" if is_sell else "Scanning..."
            print(f"[{timestamp}] {symbol}: ${price} | Strategy: {signal_status} | News: PAUSED")
            
            if is_buy and not positions:
                # Using 30 pips SL for calculation
                open_trade(symbol, "buy", RISK_PER_TRADE, 30, 60)
            
            elif is_sell and not positions:
                open_trade(symbol, "sell", RISK_PER_TRADE, 30, 60)

        time.sleep(5)

if __name__ == "__main__":
    connect_mt5()
    try:
        run_bot()
    except KeyboardInterrupt:
        mt5.shutdown()