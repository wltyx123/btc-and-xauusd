import requests, sys, io
from datetime import datetime, timedelta
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print('>>> 获取BTC一年数据 (2025-06 ~ 2026-06)...')

def get_klines(symbol, interval, limit, end_time=None):
    params = {'symbol':symbol,'interval':interval,'limit':limit}
    if end_time: params['endTime'] = end_time
    k = requests.get('https://api.binance.com/api/v3/klines', params=params, timeout=45).json()
    return [{'t':int(x[0])/1000,'o':float(x[1]),'h':float(x[2]),'l':float(x[3]),
             'c':float(x[4])} for x in k]

# Get 1 year of daily data (~430 days)
d = get_klines('BTCUSDT','1d',430)
print(f'  日线: {len(d)}根  {datetime.fromtimestamp(d[0]["t"]).strftime("%Y-%m-%d")} ~ {datetime.fromtimestamp(d[-1]["t"]).strftime("%Y-%m-%d")}')

# Get 4H data (need ~2190 bars for 1 year, Binance max 1000 per request)
h4 = []
end_ts = int(datetime.now().timestamp() * 1000)
for _ in range(3):
    batch = get_klines('BTCUSDT','4h',1000, end_ts)
    if not batch: break
    h4 = batch + h4
    end_ts = int(batch[0]['t'] * 1000) - 1
# Deduplicate
seen = set()
h4_dedup = []
for k in h4:
    if k['t'] not in seen:
        h4_dedup.append(k)
        seen.add(k['t'])
h4 = sorted(h4_dedup, key=lambda x: x['t'])
print(f'  4H: {len(h4)}根  {datetime.fromtimestamp(h4[0]["t"]).strftime("%Y-%m-%d")} ~ {datetime.fromtimestamp(h4[-1]["t"]).strftime("%Y-%m-%d")}')

# ============ Helper Functions ============
def build_weeks(daily):
    weeks = []
    cur = {'o':daily[0]['o'],'h':daily[0]['h'],'l':daily[0]['l'],'c':daily[0]['c'],'t':daily[0]['t']}
    for k in daily[1:]:
        dt = datetime.fromtimestamp(k['t'])
        cur_dt = datetime.fromtimestamp(cur['t'])
        if dt.isocalendar()[1] != cur_dt.isocalendar()[1] or (dt-cur_dt).days >= 5:
            weeks.append(cur)
            cur = {'o':k['o'],'h':k['h'],'l':k['l'],'c':k['c'],'t':k['t']}
        else:
            cur['h'] = max(cur['h'],k['h']); cur['l'] = min(cur['l'],k['l']); cur['c'] = k['c']
    weeks.append(cur)
    return weeks

def find_fractal(klines):
    results = []
    for i in range(1, len(klines)-1):
        p,c,n = klines[i-1], klines[i], klines[i+1]
        body = abs(c['c']-c['o']); tr = c['h']-c['l']
        sigs = []
        if c['h']>p['h'] and c['h']>n['h']: sigs.append(('顶分型',c['h']))
        if c['l']<p['l'] and c['l']<n['l']: sigs.append(('底分型',c['l']))
        if tr>0 and body/tr<0.1: sigs.append(('十字星',c['c']))
        ul = c['h']-max(c['o'],c['c'])
        if tr>0 and ul/tr>0.6 and body/tr<0.3: sigs.append(('长上影',c['c']))
        if sigs: results.append({'sig':sigs,'c':c['c'],'h':c['h'],'l':c['l'],'t':c['t']})
    return results

def macro_dir(weeks_list):
    if len(weeks_list) < 4: return '震荡'
    rw = weeks_list[-4:]
    up = sum(1 for w in rw if w['c'] >= w['o'])
    if up >= 3: return '多'
    elif up <= 1: return '空'
    return '震荡'

def meso_dir(hist_d):
    if len(hist_d) < 30: return '震荡'
    sma20 = sum(k['c'] for k in hist_d[-20:])/20
    sma20_prev = sum(k['c'] for k in hist_d[-30:-10])/20
    price = hist_d[-1]['c']
    sma_rising = sma20 > sma20_prev
    above = price > sma20
    if above and sma_rising: return '多'
    elif not above and not sma_rising: return '空'
    return '震荡'

def compute_fib(high, low):
    diff = high - low
    return {r: round(low+diff*r, 0) for r in [0.236, 0.382, 0.5, 0.618, 0.786, 1.0]}

def find_center(klines):
    sub = klines[-60:]
    mids = [(k['h']+k['l'])/2 for k in sub]
    sm = sorted(mids); n = len(sm)
    return round(sm[int(n*0.25)], 0), round(sm[int(n*0.75)], 0)

weeks = build_weeks(d)

def sim_trade(direction, entry, stop, targets, current_ts, max_bars=200):
    e4h = None
    for i,k in enumerate(h4):
        if k['t'] >= current_ts: e4h = i; break
    if e4h is None or e4h >= len(h4) - max_bars: return None

    if direction == 'short':
        remaining = list(targets)
        exit_prices = []; exit_bars = []
        for j in range(e4h+1, min(e4h+max_bars, len(h4))):
            if h4[j]['h'] >= stop:
                exit_prices = [stop]; exit_bars = [j]; break
            if remaining and h4[j]['l'] <= remaining[0]:
                exit_prices.append(remaining[0]); exit_bars.append(j)
                remaining.pop(0)
                if not remaining: break
            if j == min(e4h+max_bars-1, len(h4)-1) and not exit_prices:
                exit_prices = [h4[j]['c']]; exit_bars = [j]
        if not exit_prices: return None
        avg_exit = sum(exit_prices)/len(exit_prices)
        pnl = (entry - avg_exit)/entry*100
        return {'pnl': round(pnl,2), 'n_exits': len(exit_prices),
                'exit_t': datetime.fromtimestamp(h4[exit_bars[-1]]['t']).strftime('%Y-%m-%d'),
                'exit_price': avg_exit}
    else:
        remaining = list(targets)
        exit_prices = []; exit_bars = []
        for j in range(e4h+1, min(e4h+max_bars, len(h4))):
            if h4[j]['l'] <= stop:
                exit_prices = [stop]; exit_bars = [j]; break
            if remaining and h4[j]['h'] >= remaining[0]:
                exit_prices.append(remaining[0]); exit_bars.append(j)
                remaining.pop(0)
                if not remaining: break
            if j == min(e4h+max_bars-1, len(h4)-1) and not exit_prices:
                exit_prices = [h4[j]['c']]; exit_bars = [j]
        if not exit_prices: return None
        avg_exit = sum(exit_prices)/len(exit_prices)
        pnl = (avg_exit - entry)/entry*100
        return {'pnl': round(pnl,2), 'n_exits': len(exit_prices),
                'exit_t': datetime.fromtimestamp(h4[exit_bars[-1]]['t']).strftime('%Y-%m-%d'),
                'exit_price': avg_exit}

# ============ Backtest Engine ============
# Results: {variant: {v1: [trades], v2: [trades]}}
results = {v: {'v1': [], 'v2': []} for v in [1,2,3]}

start_ts = datetime(2025,6,8).timestamp()
total_days = 0; signal_days = {1:0,2:0,3:0}

for day_idx in range(60, len(d)):
    current_day = d[day_idx]
    if current_day['t'] < start_ts: continue
    total_days += 1

    hist_d = d[:day_idx+1]
    history_weeks = [w for w in weeks if w['t'] <= current_day['t']]
    macro = macro_dir(history_weeks)
    meso = meso_dir(hist_d)
    recent_d = hist_d[-60:]
    recent_high = max(k['h'] for k in recent_d)
    recent_low = min(k['l'] for k in recent_d)
    fib = compute_fib(recent_high, recent_low)
    zd, zg = find_center(hist_d)
    price = current_day['c']
    sma20 = sum(k['c'] for k in hist_d[-20:])/20

    swing_low = min(k['l'] for k in hist_d[-15:])
    swing_high = max(k['h'] for k in hist_d[-15:])
    rebound_pct = (price - swing_low)/swing_low*100 if swing_low > 0 else 0
    pullback_pct = (swing_high - price)/swing_high*100 if swing_high > 0 else 0

    day_start = current_day['t'] - 86400
    day_h4 = [k for k in h4 if day_start <= k['t'] <= current_day['t']]
    if len(day_h4) < 5: continue
    fractals = find_fractal(day_h4)
    has_top = any(any(s[0]=='顶分型' for s in f['sig']) for f in fractals)
    has_bot = any(any(s[0]=='底分型' for s in f['sig']) for f in fractals)
    has_doji = any(any(s[0]=='十字星' for s in f['sig']) for f in fractals)
    has_upper_shadow = any(any(s[0]=='长上影' for s in f['sig']) for f in fractals)

    is_rebounding = rebound_pct >= 3.0
    is_pulling_back = pullback_pct >= 3.0
    at_real_resistance = (
        abs(price-fib[0.382])/price < 0.01 or
        abs(price-fib[0.5])/price < 0.01 or
        abs(price-zg)/price < 0.01)
    at_real_support = (
        abs(price-fib[0.236])/price < 0.01 or
        abs(price-fib[0.382])/price < 0.01 or
        abs(price-zd)/price < 0.01)
    short_signal = has_top or (has_doji and has_upper_shadow)
    long_signal = has_bot or has_doji

    # ========== VARIANT 1: 顺大势 ==========
    if macro == '空' and meso == '空' and is_rebounding and at_real_resistance and short_signal:
        signal_days[1] += 1
        current_res = None
        if abs(price-fib[0.382])/price < 0.01: current_res = fib[0.382]
        elif abs(price-fib[0.5])/price < 0.01: current_res = fib[0.5]
        elif abs(price-zg)/price < 0.01: current_res = zg
        targets = sorted([t for t in [fib[0.236], recent_low, zd] if t < price*0.97][:3], reverse=True)
        if current_res and targets:
            # V1: tight stop
            stop_v1 = current_res * 1.02
            r_v1 = sim_trade('short', price, stop_v1, targets, current_day['t'])
            if r_v1: results[1]['v1'].append({**r_v1, 'date': datetime.fromtimestamp(current_day['t']).strftime('%Y-%m-%d'),
                'entry': price, 'stop': stop_v1, 'dir': '空'})
            # V2: next level stop
            next_res = [r for r in [fib[0.5], fib[0.618], zg, recent_high] if r > current_res*1.01]
            stop_v2 = min(next_res) if next_res else price*1.05
            r_v2 = sim_trade('short', price, stop_v2, targets, current_day['t'])
            if r_v2: results[1]['v2'].append({**r_v2, 'date': datetime.fromtimestamp(current_day['t']).strftime('%Y-%m-%d'),
                'entry': price, 'stop': stop_v2, 'dir': '空'})

    if macro == '多' and meso == '多' and is_pulling_back and at_real_support and long_signal:
        signal_days[1] += 1
        current_sup = None
        if abs(price-fib[0.236])/price < 0.01: current_sup = fib[0.236]
        elif abs(price-fib[0.382])/price < 0.01: current_sup = fib[0.382]
        elif abs(price-zd)/price < 0.01: current_sup = zd
        targets = sorted([t for t in [fib[0.5], fib[0.618], zg] if t > price*1.03][:3])
        if current_sup and targets:
            stop_v1 = current_sup * 0.98
            r_v1 = sim_trade('long', price, stop_v1, targets, current_day['t'])
            if r_v1: results[1]['v1'].append({**r_v1, 'date': datetime.fromtimestamp(current_day['t']).strftime('%Y-%m-%d'),
                'entry': price, 'stop': stop_v1, 'dir': '多'})
            next_sup = [s for s in [fib[0.236], recent_low] if s < current_sup*0.99]
            stop_v2 = max(next_sup) if next_sup else price*0.95
            r_v2 = sim_trade('long', price, stop_v2, targets, current_day['t'])
            if r_v2: results[2]['v2'].append({**r_v2, 'date': datetime.fromtimestamp(current_day['t']).strftime('%Y-%m-%d'),
                'entry': price, 'stop': stop_v2, 'dir': '多'})

    # ========== VARIANT 2: 逆大势 ==========
    if macro == '空' and meso == '空' and is_pulling_back and at_real_support and long_signal:
        signal_days[2] += 1
        current_sup = None
        if abs(price-fib[0.236])/price < 0.01: current_sup = fib[0.236]
        elif abs(price-zd)/price < 0.01: current_sup = zd
        targets = sorted([t for t in [fib[0.382], sma20] if t > price*1.02][:2])
        if current_sup and targets:
            stop_v1 = current_sup * 0.98
            r_v1 = sim_trade('long', price, stop_v1, targets, current_day['t'])
            if r_v1: results[2]['v1'].append({**r_v1, 'date': datetime.fromtimestamp(current_day['t']).strftime('%Y-%m-%d'),
                'entry': price, 'stop': stop_v1, 'dir': '多(逆)'})
            next_sup = [s for s in [recent_low] if s < current_sup*0.99]
            stop_v2 = max(next_sup) if next_sup else price*0.95
            r_v2 = sim_trade('long', price, stop_v2, targets, current_day['t'])
            if r_v2: results[2]['v2'].append({**r_v2, 'date': datetime.fromtimestamp(current_day['t']).strftime('%Y-%m-%d'),
                'entry': price, 'stop': stop_v2, 'dir': '多(逆)'})

    if macro == '多' and meso == '多' and is_rebounding and at_real_resistance and short_signal:
        signal_days[2] += 1
        current_res = None
        if abs(price-fib[0.382])/price < 0.01: current_res = fib[0.382]
        elif abs(price-fib[0.5])/price < 0.01: current_res = fib[0.5]
        targets = sorted([t for t in [fib[0.236], zd] if t < price*0.98][:2], reverse=True)
        if current_res and targets:
            stop_v1 = current_res * 1.02
            r_v1 = sim_trade('short', price, stop_v1, targets, current_day['t'])
            if r_v1: results[2]['v1'].append({**r_v1, 'date': datetime.fromtimestamp(current_day['t']).strftime('%Y-%m-%d'),
                'entry': price, 'stop': stop_v1, 'dir': '空(逆)'})
            next_res = [r for r in [fib[0.5], fib[0.618], recent_high] if r > current_res*1.01]
            stop_v2 = min(next_res) if next_res else price*1.05
            r_v2 = sim_trade('short', price, stop_v2, targets, current_day['t'])
            if r_v2: results[2]['v2'].append({**r_v2, 'date': datetime.fromtimestamp(current_day['t']).strftime('%Y-%m-%d'),
                'entry': price, 'stop': stop_v2, 'dir': '空(逆)'})

    # ========== VARIANT 3: 中周期震荡 ==========
    if meso == '震荡':
        if is_rebounding and abs(price-zg)/price < 0.01 and (has_top or (has_doji and has_upper_shadow)):
            signal_days[3] += 1
            targets = sorted([t for t in [fib[0.5], fib[0.382], zd] if t < price*0.97][:3], reverse=True)
            if targets:
                stop_v1 = zg * 1.02
                r_v1 = sim_trade('short', price, stop_v1, targets, current_day['t'])
                if r_v1: results[3]['v1'].append({**r_v1, 'date': datetime.fromtimestamp(current_day['t']).strftime('%Y-%m-%d'),
                    'entry': price, 'stop': stop_v1, 'dir': '空(上沿)'})
                next_res = [r for r in [fib[0.5], fib[0.618], recent_high] if r > zg*1.01]
                stop_v2 = min(next_res) if next_res else zg*1.05
                r_v2 = sim_trade('short', price, stop_v2, targets, current_day['t'])
                if r_v2: results[3]['v2'].append({**r_v2, 'date': datetime.fromtimestamp(current_day['t']).strftime('%Y-%m-%d'),
                    'entry': price, 'stop': stop_v2, 'dir': '空(上沿)'})

        if is_pulling_back and abs(price-zd)/price < 0.01 and (has_bot or has_doji):
            signal_days[3] += 1
            targets = sorted([t for t in [fib[0.5], fib[0.618], zg] if t > price*1.03][:3])
            if targets:
                stop_v1 = zd * 0.98
                r_v1 = sim_trade('long', price, stop_v1, targets, current_day['t'])
                if r_v1: results[3]['v1'].append({**r_v1, 'date': datetime.fromtimestamp(current_day['t']).strftime('%Y-%m-%d'),
                    'entry': price, 'stop': stop_v1, 'dir': '多(下沿)'})
                next_sup = [s for s in [fib[0.236], recent_low] if s < zd*0.99]
                stop_v2 = max(next_sup) if next_sup else zd*0.95
                r_v2 = sim_trade('long', price, stop_v2, targets, current_day['t'])
                if r_v2: results[3]['v2'].append({**r_v2, 'date': datetime.fromtimestamp(current_day['t']).strftime('%Y-%m-%d'),
                    'entry': price, 'stop': stop_v2, 'dir': '多(下沿)'})

# ============ REPORT ============
sep = '=' * 65
variants = [(1,'顺大势'), (2,'逆大势'), (3,'中周期震荡')]

print(f'\n{sep}')
print(f'  BTC 币圈技术派 V1 vs V2 — 1年回测报告')
print(f'  回测期: 2025-06-08 ~ 2026-06-08 ({total_days}天)')
print(f'{sep}')

for vnum, vname in variants:
    v1_trades = results[vnum]['v1']
    v2_trades = results[vnum]['v2']

    print(f'\n--- 变体{vnum}: {vname} ---')
    print(f'  信号日: {signal_days[vnum]}天')

    for label, trades in [('V1(紧止损)', v1_trades), ('V2(宽止损)', v2_trades)]:
        if not trades:
            print(f'  {label}: 无交易')
            continue
        wins = [t for t in trades if t['pnl'] > 0]
        losses = [t for t in trades if t['pnl'] <= 0]
        wr = len(wins)/len(trades)*100
        total_pnl = sum(t['pnl'] for t in trades)
        avg_stop = sum(abs(t['stop']-t['entry'])/t['entry']*100 for t in trades)/len(trades)
        print(f'  {label}: {len(trades)}笔 胜率{wr:.0f}% 总盈亏{total_pnl:+.1f}% 均止损距{avg_stop:.1f}%')
        if wins and losses:
            aw = sum(t['pnl'] for t in wins)/len(wins)
            al = abs(sum(t['pnl'] for t in losses)/len(losses))
            ev = wr/100*aw - (1-wr/100)*al
            print(f'         均盈利{aw:.1f}% 均亏损{al:.1f}% 盈亏比1:{aw/al:.2f} EV{ev:+.2f}%/笔')

print(f'\n{sep}')
print(f'  年度总结')
print(f'{sep}')

print(f'\n{"变体":<12} {"V1交易":>6} {"V1盈亏":>8} {"V1胜率":>6} {"V2交易":>6} {"V2盈亏":>8} {"V2胜率":>6}')
print(f'{"-"*55}')
for vnum, vname in variants:
    v1 = results[vnum]['v1']; v2 = results[vnum]['v2']
    v1n = len(v1); v2n = len(v2)
    v1p = sum(t['pnl'] for t in v1) if v1 else 0
    v2p = sum(t['pnl'] for t in v2) if v2 else 0
    v1w = len([t for t in v1 if t['pnl']>0])/v1n*100 if v1n else 0
    v2w = len([t for t in v2 if t['pnl']>0])/v2n*100 if v2n else 0
    print(f'{vname:<12} {v1n:>6} {v1p:>+7.1f}% {v1w:>5.0f}% {v2n:>6} {v2p:>+7.1f}% {v2w:>5.0f}%')

# Combined stats
all_v1 = results[1]['v1'] + results[2]['v1'] + results[3]['v1']
all_v2 = results[1]['v2'] + results[2]['v2'] + results[3]['v2']
for label, trades in [('V1合计', all_v1), ('V2合计', all_v2)]:
    if not trades: continue
    wins = [t for t in trades if t['pnl']>0]
    wr = len(wins)/len(trades)*100
    tp = sum(t['pnl'] for t in trades)
    aw = sum(t['pnl'] for t in wins)/len(wins) if wins else 0
    losses = [t for t in trades if t['pnl']<=0]
    al = abs(sum(t['pnl'] for t in losses)/len(losses)) if losses else 0
    print(f'\n{label}: {len(trades)}笔 胜率{wr:.0f}% 总盈亏{tp:+.1f}% 均盈{aw:.1f}% 均亏{al:.1f}%')

print(f'\n{sep}')
print(f'  回测完成')
print(f'{sep}')
