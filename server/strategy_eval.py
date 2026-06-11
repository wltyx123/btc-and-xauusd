"""
四战法实时信号评估
对给定标的，同时计算四个战法的当前信号和操作建议
"""
from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "脚本"
sys.path.insert(0, str(SCRIPTS))

from fetch_wave_data import fetch_kline, calc_ema, calc_sma


# ── 指标计算 ──────────────────────────────────────────────

def calc_dema(closes, period=10):
    ema1 = calc_ema(closes, period)
    return calc_ema(ema1, period)


def calc_quad_ma(closes):
    ma14 = calc_sma(closes, 14)
    ma28 = calc_sma(closes, 28)
    ma57 = calc_sma(closes, 57)
    ma114 = calc_sma(closes, 114)
    result = [None] * len(closes)
    for i in range(len(closes)):
        if all(x is not None and x[i] is not None for x in [ma14, ma28, ma57, ma114]):
            result[i] = (ma14[i] + ma28[i] + ma57[i] + ma114[i]) / 4
        else:
            result[i] = None
    return result


def calc_kdj(klines, n=9, m1=3, m2=3):
    length = len(klines)
    k_vals = [50.0] * length
    d_vals = [50.0] * length
    j_vals = [50.0] * length
    for i in range(n - 1, length):
        window = klines[max(0, i - n + 1):i + 1]
        highest = max(bar['high'] for bar in window)
        lowest = min(bar['low'] for bar in window)
        if highest == lowest:
            rsv = 50.0
        else:
            rsv = (klines[i]['close'] - lowest) / (highest - lowest) * 100
        if i == n - 1:
            k_vals[i] = rsv
            d_vals[i] = rsv
        else:
            k_vals[i] = (m1 - 1) / m1 * k_vals[i - 1] + 1 / m1 * rsv
            d_vals[i] = (m2 - 1) / m2 * d_vals[i - 1] + 1 / m2 * k_vals[i]
        j_vals[i] = 3 * k_vals[i] - 2 * d_vals[i]
    return k_vals, d_vals, j_vals


def calc_vol_ratios(klines):
    ratios = [1.0] * len(klines)
    for i in range(len(klines)):
        if i >= 5:
            avg5 = sum(klines[j]['volume'] for j in range(i - 5, i)) / 5
            ratios[i] = klines[i]['volume'] / avg5 if avg5 > 0 else 1.0
    return ratios


def calc_macd(closes, fast=5, slow=34, signal=5):
    ema_fast = calc_ema(closes, fast)
    ema_slow = calc_ema(closes, slow)
    dif = [ema_fast[i] - ema_slow[i] for i in range(len(closes))]
    dea = calc_ema(dif, signal)
    histogram = [(dif[i] - dea[i]) * 2 for i in range(len(closes))]
    return {"dif": dif, "dea": dea, "histogram": histogram}


# ── 策略评估 ──────────────────────────────────────────────

def eval_wave_macd(klines, macd, white, yellow, vol_ratios, fib_levels):
    """波浪+MACD(5,34,5) 评估"""
    k = klines[-1]
    price = k['close']
    hist = macd['histogram'][-1]
    prev_hist = macd['histogram'][-2] if len(macd['histogram']) >= 2 else hist
    dif = macd['dif'][-1]
    dea = macd['dea'][-1]

    golden_cross = prev_hist <= 0 < hist
    death_cross = prev_hist >= 0 > hist
    macd_confirmed = hist > 0 and dif > dea

    # 黄金分割区: 价格在fib 0.382~0.618之间（上涨后回撤买入区）
    fib_zone = False
    if fib_levels and fib_levels.get("direction") == "上涨后回撤":
        levels = fib_levels.get("levels", {})
        fib_618_val = levels.get("61.8%") or levels.get("0.618")
        fib_382_val = levels.get("38.2%") or levels.get("0.382")
        if fib_618_val and fib_382_val:
            low_fib, high_fib = min(fib_618_val, fib_382_val), max(fib_618_val, fib_382_val)
            fib_zone = low_fib <= price <= high_fib

    volume_confirm = vol_ratios[-1] >= 1.3 if len(vol_ratios) > 0 else False

    # 判定
    if golden_cross and macd_confirmed and (fib_zone or volume_confirm):
        verdict = "可加仓"
        detail = "MACD金叉确认+量价配合，可考虑入场"
    elif macd_confirmed and price > yellow[-1] if yellow[-1] else True:
        verdict = "持有"
        detail = "MACD多头方向，继续持有"
    elif hist > 0 and not macd_confirmed:
        verdict = "持有勿追"
        detail = "MACD仍为正值，但动能有所减弱"
    elif death_cross:
        verdict = "减仓/离场"
        detail = "MACD死叉，建议减仓或离场观察"
    elif not fib_zone:
        verdict = "勿追高"
        detail = "价格不在理想的黄金分割回调区间"
    else:
        verdict = "观望"
        detail = "条件不充分，等待明确信号"

    return {
        "verdict": verdict,
        "detail": detail,
        "action": _action_from_verdict(verdict),
        "indicators": {
            "价格": round(price, 2),
            "MACD柱": round(hist, 4),
            "DIF": round(dif, 4),
            "DEA": round(dea, 4),
            "金叉": golden_cross,
            "死叉": death_cross,
            "MACD确认": macd_confirmed,
            "黄金分割区": fib_zone,
            "量能确认": volume_confirm,
        }
    }


def eval_pure_macd(klines, macd, white, yellow):
    """PURE MACD(5,34,5) 评估"""
    k = klines[-1]
    price = k['close']
    hist = macd['histogram'][-1]
    prev_hist = macd['histogram'][-2] if len(macd['histogram']) >= 2 else hist
    dif = macd['dif'][-1]
    dea = macd['dea'][-1]

    golden_cross = prev_hist <= 0 < hist
    death_cross = prev_hist >= 0 > hist
    momentum_expanding = hist > prev_hist and hist > 0

    # 白黄死叉
    wy_death = False
    if len(white) >= 2 and len(yellow) >= 2:
        wy_death = white[-1] < yellow[-1] and white[-2] >= yellow[-2]

    if golden_cross and momentum_expanding:
        verdict = "金叉加仓"
        detail = "MACD金叉+动能扩张，多头趋势确认"
    elif hist > 0 and momentum_expanding:
        verdict = "持有"
        detail = "MACD正值，动能仍在扩张"
    elif hist > 0 and not momentum_expanding:
        verdict = "持有勿追"
        detail = "Pure MACD 仍为正值，但动能有所减弱"
    elif death_cross and wy_death:
        verdict = "清仓"
        detail = "死叉+白黄线死叉，建议清仓离场"
    elif death_cross:
        verdict = "减仓"
        detail = "MACD死叉，建议减仓"
    elif hist <= 0 and not death_cross:
        verdict = "观望"
        detail = "MACD绿柱，等待金叉信号"
    else:
        verdict = "观望"
        detail = "等待明确信号"

    return {
        "verdict": verdict,
        "detail": detail,
        "action": _action_from_verdict(verdict),
        "indicators": {
            "价格": round(price, 2),
            "MACD柱": round(hist, 4),
            "DIF": round(dif, 4),
            "金叉": golden_cross,
            "死叉": death_cross,
            "动能扩张": momentum_expanding,
            "白黄死叉": wy_death,
        }
    }


def eval_standard(klines, white, yellow, k_vals, d_vals, j_vals):
    """标准战法（无情操盘手体系）评估"""
    k = klines[-1]
    price = k['close']
    w = white[-1] if white[-1] is not None else 0
    y = yellow[-1] if yellow[-1] is not None else 0
    j = j_vals[-1]

    b1 = j < 15 and (y > 0 and price >= y * 0.97)
    b2 = _detect_b2(klines, 5)

    # 白黄线位置关系
    if price > w > y:
        position_status = "强势(价格>白线>黄线)"
        verdict = "持有"
        detail = "强势多头排列，继续持有"
    elif w > price > y:
        position_status = "夹心(白线>价格>黄线)"
        verdict = "持有"
        detail = "白线>价格>黄线，可持有观察"
    elif price > y and w < y:
        position_status = "反弹(价格>黄线但白线未上穿)"
        verdict = "观望"
        detail = "价格站上黄线但白线未跟上，等待确认"
    elif price < y:
        position_status = "危险(价格跌破黄线)"
        verdict = "离场"
        detail = "价格跌破黄线，建议离场"
    else:
        position_status = "震荡"
        if b1:
            verdict = "B1低吸"
            detail = "J<15超卖区+价格接近黄线，B1买点出现"
        else:
            verdict = "等待"
            detail = "震荡行情，等待B1/B2信号"

    if b1 and verdict == "持有":
        verdict = "持有+B1关注"
        detail = "多头中但有B1超卖信号，可关注加仓机会"

    return {
        "verdict": verdict,
        "detail": detail,
        "action": _action_from_verdict(verdict),
        "position_status": position_status,
        "indicators": {
            "价格": round(price, 2),
            "黄线": round(y, 2),
            "白线": round(w, 2),
            "J值": round(j, 2),
            "K值": round(k_vals[-1], 2),
            "D值": round(d_vals[-1], 2),
            "B1": b1,
            "B2": b2,
        }
    }


def eval_bowl(klines, white, yellow, k_vals, d_vals, j_vals):
    """碗大战法（碗底/盆底形态）评估"""
    k = klines[-1]
    price = k['close']
    w = white[-1] if white[-1] is not None else 0
    y = yellow[-1] if yellow[-1] is not None else 0
    j = j_vals[-1]

    b1 = j < 15 and (y > 0 and price >= y * 0.97)
    b2 = _detect_b2(klines, 5)

    # 检测碗底: 过去N日内曾跌破黄线，现在站回黄线
    lookback = 20
    was_below_yellow = False
    days_since_cross = -1
    for offset in range(min(lookback, len(klines) - 1), 0, -1):
        idx = -1 - offset
        y_val = yellow[idx]
        p_val = klines[idx]['close']
        if y_val is not None and p_val < y_val:
            was_below_yellow = True
            days_since_cross = offset
            break

    if price >= y and was_below_yellow:
        # 碗底形成
        if days_since_cross and days_since_cross <= 3:
            verdict = "碗底买入"
            detail = f"价格刚站上黄线{days_since_cross}天，碗底形态初步形成"
        elif w > y:
            verdict = "持有"
            detail = "价格已站上黄线且白线>黄线，可继续持有并观察是否转入标准战法"
        else:
            verdict = "持有"
            detail = "价格已经重新站上黄线，可继续持有并观察是否转入标准战法"
    elif price >= y and not was_below_yellow:
        verdict = "持有"
        detail = "价格在黄线上方运行，碗底形态已走完，归入标准战法"
    else:
        # 仍在黄线下方
        below_pct = (y - price) / y * 100 if y > 0 else 0
        if b1:
            verdict = "B1试仓"
            detail = f"价格在黄线下方{below_pct:.1f}%，但B1信号出现，可轻仓试多"
        elif j < 20:
            verdict = "超卖关注"
            detail = f"价格在黄线下方{below_pct:.1f}%，J值{j:.0f}接近超卖区，关注碗底形成"
        else:
            verdict = "等待"
            detail = f"价格在黄线下方{below_pct:.1f}%，等待碗底形态完成"

    return {
        "verdict": verdict,
        "detail": detail,
        "action": _action_from_verdict(verdict),
        "indicators": {
            "价格": round(price, 2),
            "黄线": round(y, 2),
            "白线": round(w, 2),
            "J值": round(j, 2),
            "K值": round(k_vals[-1], 2),
            "D值": round(d_vals[-1], 2),
            "B1": b1,
            "B2": b2,
            "曾破黄线": was_below_yellow,
        }
    }


# ── 工具 ──────────────────────────────────────────────────

def _detect_b2(klines, lookback=5):
    """检测最近lookback根K线内是否有中长阳（实体>=3%）"""
    for i in range(max(0, len(klines) - lookback), len(klines)):
        bar = klines[i]
        if bar['open'] > 0:
            body_pct = (bar['close'] - bar['open']) / bar['open'] * 100
            if body_pct >= 3.0:
                return True
    return False


def _action_from_verdict(verdict: str) -> str:
    verdict_map = {
        "加仓": "buy",
        "金叉加仓": "buy",
        "B1低吸": "buy",
        "B1试仓": "buy",
        "碗底买入": "buy",
        "可加仓": "buy",
        "持有": "hold",
        "持有勿追": "hold",
        "持有+B1关注": "hold",
        "观望": "wait",
        "等待": "wait",
        "超卖关注": "wait",
        "勿追高": "wait",
        "减仓": "sell",
        "减仓/离场": "sell",
        "离场": "sell",
        "清仓": "sell",
    }
    return verdict_map.get(verdict, "wait")


# ── 主入口 ──────────────────────────────────────────────────

def evaluate_stock(code: str, name: str, count: int = 120) -> dict | None:
    """对一个标的执行四战法评估，返回结构化结果"""
    try:
        warmup = 200
        result = fetch_kline(code, count + warmup)
        if not result:
            return None
        stock_name, klines = result
        if len(klines) < warmup + 30:
            return None

        closes = [bar['close'] for bar in klines]

        # 计算各战法所需的公共指标
        macd = calc_macd(closes, 5, 34, 5)
        white = calc_dema(closes, 10)
        yellow = calc_quad_ma(closes)
        k_vals, d_vals, j_vals = calc_kdj(klines)
        vol_ratios = calc_vol_ratios(klines)

        # Fib 回撤区间（最近一波）
        from fetch_wave_data import find_swing_points, calc_fibonacci_retracement
        swing = find_swing_points(klines, left=5, right=5)
        fib_levels = {}
        if swing["highs"] and swing["lows"]:
            last_high = max(swing["highs"], key=lambda x: x[1])
            last_low = min(swing["lows"][-5:], key=lambda x: x[1]) if len(swing["lows"]) >= 5 else min(swing["lows"], key=lambda x: x[1])
            if last_high[0] > last_low[0]:
                fib_levels = {
                    "direction": "上涨后回撤",
                    "levels": calc_fibonacci_retracement(last_high[1], last_low[1], "up"),
                }
            else:
                fib_levels = {
                    "direction": "下跌后反弹",
                    "levels": calc_fibonacci_retracement(last_high[1], last_low[1], "down"),
                }

        # 执行四战法评估
        return {
            "code": code,
            "name": name or stock_name,
            "strategies": {
                "波浪+MACD": eval_wave_macd(klines, macd, white, yellow, vol_ratios, fib_levels),
                "PURE MACD": eval_pure_macd(klines, macd, white, yellow),
                "标准战法": eval_standard(klines, white, yellow, k_vals, d_vals, j_vals),
                "碗大战法": eval_bowl(klines, white, yellow, k_vals, d_vals, j_vals),
            }
        }
    except Exception as e:
        return {"code": code, "name": name, "error": str(e), "strategies": {}}


def evaluate_holdings(holdings: list[dict]) -> list[dict]:
    """对全部持仓批量执行四战法评估"""
    results = []
    for h in holdings:
        code = h.get("code", "")
        name = h.get("name", "")
        if not code or h.get("is_cash"):
            continue
        r = evaluate_stock(code, name)
        if r:
            results.append(r)
    return results
