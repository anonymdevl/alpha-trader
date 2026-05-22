import pandas as pd
from smartmoneyconcepts import smc

def apply_institutional_strategy(df):
    # 1. The library requires lowercase column names: open, high, low, close
    # (Your MT5 data might already be lowercase, but it's good to ensure it)
    
    # 2. Calculate Swing Highs and Lows (required for BOS/CHoCH)
    # swing_length determines how 'major' the swings are
    swings = smc.swing_highs_lows(df, swing_length=20)
    
    # 3. Calculate BOS and CHoCH
    # This returns a DataFrame with BOS, CHOCH, and Level columns
    structure = smc.bos_choch(df, swings, close_break=True)
    
    # Example logic: Get the latest BOS value
    latest_bos = structure['BOS'].iloc[-1]
    latest_choch = structure['CHOCH'].iloc[-1]
    
    is_buy = (latest_bos == 1) or (latest_choch == 1)
    is_sell = (latest_bos == -1) or (latest_choch == -1)
    
    return is_buy, is_sell