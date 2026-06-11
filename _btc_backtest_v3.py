import requests, json, sys, io
from datetime import datetime
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print('>>> 获取BTC数据...')
def get_klines(symbol, interval, limit):
    k = requests.get('https://api.binance.com/api/v3/klines',
        params={'symbol':symbol,'interval':interval,'limit':limit}, timeout=45).json()
    return [{'t':int(x[0])/1000,'o':float(x[1]),'h':float(x[2]),'l':float(x[3]),
             'c':float(x[4])} for x in k]

d = get_klines('BTCUSDT','1d',180)
h4 = get_klines('BTCUSDT','4h',600)

def build_weeks(daily):
    weeks=[]
    cur={'o':daily[0]['o'],'h':daily[0]['h'],'l':daily[0]['l'],'c':daily[0]['c'],'t':daily[0]['t']}
    for k in daily[1:]:
        dt=datetime.fromtimestamp(k['t'])
        cur_dt=datetime.fromtimestamp(cur['t'])
        if dt.isocalendar()[1]!=cur_dt.isocalendar()[1] or (dt-cur_dt).days>=5:
            weeks.append(cur)
            cur={'o':k['o'],'h':k['h'],'l':k['l'],'c':k['c'],'t':k['t']}
        else:
            cur['h']=max(cur['h'],k['h']); cur['l']=min(cur['l'],k['l']); cur['c']=k['c']
    weeks.append(cur)
    return weeks

weeks=build_weeks(d)

def find_fractal(klines):
    results=[]
    for i in range(1, len(klines)-1):
        p,c,n=klines[i-1],klines[i],klines[i+1]
        body=abs(c['c']-c['o']); tr=c['h']-c['l']
        sigs=[]
        if c['h']>p['h'] and c['h']>n['h']: sigs.append(('顶分型',c['h']))
        if c['l']<p['l'] and c['l']<n['l']: sigs.append(('底分型',c['l']))
        if tr>0 and body/tr<0.1: sigs.append(('十字星',c['c']))
        ul=c['h']-max(c['o'],c['c'])
        if tr>0 and ul/tr>0.6 and body/tr<0.3: sigs.append(('长上影',c['c']))
        if sigs: results.append({'sig':sigs,'c':c['c'],'h':c['h'],'l':c['l'],'t':c['t']})
    return results

def macro_dir(weeks_list):
    if len(weeks_list)<4: return '震荡'
    rw=weeks_list[-4:]
    up=sum(1 for w in rw if w['c']>=w['o'])
    if up>=3: return '多'
    elif up<=1: return '空'
    return '震荡'

def meso_dir(hist_d):
    if len(hist_d)<30: return '震荡'
    sma20=sum(k['c'] for k in hist_d[-20:])/20
    sma20_prev=sum(k['c'] for k in hist_d[-30:-10])/20
    price=hist_d[-1]['c']
    sma_rising=sma20>sma20_prev
    above=price>sma20
    if above and sma_rising: return '多'
    elif not above and not sma_rising: return '空'
    return '震荡'

def compute_fib(high,low):
    diff=high-low
    return {r:round(low+diff*r,0) for r in [0.236,0.382,0.5,0.618,0.786,1.0]}

def find_center(klines):
    sub=klines[-60:]
    mids=[(k['h']+k['l'])/2 for k in sub]
    sm=sorted(mids)
    n=len(sm)
    return round(sm[int(n*0.25)],0), round(sm[int(n*0.75)],0)

def get_recent_swing_low(hist_d, lookback=15):
    '''找最近一个明显的波段低点'''
    sub=hist_d[-lookback:]
    return min(k['l'] for k in sub)

def get_recent_swing_high(hist_d, lookback=15):
    '''找最近一个明显的波段高点'''
    sub=hist_d[-lookback:]
    return max(k['h'] for k in sub)

start_ts=datetime(2026,3,8).timestamp()

results={v:[] for v in [1,2,3]}
rejected_signals={v:[] for v in [1,2,3]}  # track why signals were rejected

for day_idx in range(60, len(d)):
    current_day=d[day_idx]
    if current_day['t']<start_ts: continue

    hist_d=d[:day_idx+1]
    history_weeks=[w for w in weeks if w['t']<=current_day['t']]
    macro=macro_dir(history_weeks)
    meso=meso_dir(hist_d)
    recent_d=hist_d[-60:]
    recent_high=max(k['h'] for k in recent_d)
    recent_low=min(k['l'] for k in recent_d)
    fib=compute_fib(recent_high,recent_low)
    zd,zg=find_center(hist_d)
    price=current_day['c']
    sma20=sum(k['c'] for k in hist_d[-20:])/20

    # ---- 关键新增：判断反弹/回调方向 ----
    swing_low = get_recent_swing_low(hist_d)
    swing_high = get_recent_swing_high(hist_d)
    rebound_pct = (price - swing_low) / swing_low * 100 if swing_low > 0 else 0
    pullback_pct = (swing_high - price) / swing_high * 100 if swing_high > 0 else 0

    # Get 4H fractals for the day
    day_start=current_day['t']-86400
    day_h4=[k for k in h4 if day_start<=k['t']<=current_day['t']]
    if len(day_h4)<5: continue
    fractals=find_fractal(day_h4)
    has_top=any(any(s[0]=='顶分型' for s in f['sig']) for f in fractals)
    has_bot=any(any(s[0]=='底分型' for s in f['sig']) for f in fractals)
    has_doji=any(any(s[0]=='十字星' for s in f['sig']) for f in fractals)
    has_upper_shadow=any(any(s[0]=='长上影' for s in f['sig']) for f in fractals)

    # ---- 修正后的进场条件 ----
    # SHORT: 必须有反弹（价格从低点涨了>3%），且到了真正的压力位
    is_rebounding = rebound_pct >= 3.0  # 从波段低点反弹了至少3%
    at_real_resistance = (
        abs(price-fib[0.382])/price < 0.01 or
        abs(price-fib[0.5])/price < 0.01 or
        abs(price-zg)/price < 0.01
    )
    short_signal_quality = has_top or (has_doji and has_upper_shadow)

    # LONG: 必须有回调（价格从高点跌了>3%），且到了真正的支撑位
    is_pulling_back = pullback_pct >= 3.0
    at_real_support = (
        abs(price-fib[0.236])/price < 0.01 or
        abs(price-fib[0.382])/price < 0.01 or
        abs(price-zd)/price < 0.01
    )
    long_signal_quality = has_bot or (has_doji and not has_upper_shadow)

    def sim_trade(direction, entry, stop, targets, max_bars=120):
        e4h=None
        for i,k in enumerate(h4):
            if k['t']>=current_day['t']: e4h=i; break
        if e4h is None or e4h>=len(h4)-max_bars: return None

        if direction=='short':
            remaining=list(targets)
            exits_p=[]; exits_b=[]
            for j in range(e4h+1, min(e4h+max_bars, len(h4))):
                if h4[j]['h']>=stop:
                    exits_p.append(stop); exits_b.append(j); break
                if remaining and h4[j]['l']<=remaining[0]:
                    exits_p.append(remaining[0]); exits_b.append(j)
                    remaining.pop(0)
                    if not remaining: break
                if j==min(e4h+max_bars-1,len(h4)-1):
                    if not exits_p: exits_p=[h4[j]['c']]; exits_b=[j]
            if not exits_p: return None
            avg_exit=sum(exits_p)/len(exits_p)
            pnl=(entry-avg_exit)/entry*100
            return {'pnl':round(pnl,2),'n_exits':len(exits_p),
                    'exit_t':datetime.fromtimestamp(h4[exits_b[-1]]['t']).strftime('%m-%d'),
                    'exit_price':avg_exit}
        else:
            remaining=list(targets)
            exits_p=[]; exits_b=[]
            for j in range(e4h+1, min(e4h+max_bars, len(h4))):
                if h4[j]['l']<=stop:
                    exits_p.append(stop); exits_b.append(j); break
                if remaining and h4[j]['h']>=remaining[0]:
                    exits_p.append(remaining[0]); exits_b.append(j)
                    remaining.pop(0)
                    if not remaining: break
                if j==min(e4h+max_bars-1,len(h4)-1):
                    if not exits_p: exits_p=[h4[j]['c']]; exits_b=[j]
            if not exits_p: return None
            avg_exit=sum(exits_p)/len(exits_p)
            pnl=(avg_exit-entry)/entry*100
            return {'pnl':round(pnl,2),'n_exits':len(exits_p),
                    'exit_t':datetime.fromtimestamp(h4[exits_b[-1]]['t']).strftime('%m-%d'),
                    'exit_price':avg_exit}

    # ====== VARIANT 1: 顺大势 ======
    # 大+中=空 → 反弹到压力位做空
    if macro=='空' and meso=='空':
        if is_rebounding and at_real_resistance and short_signal_quality:
            # 找当前所在的阻力位, 止损用下一个更高级别的阻力位
            current_res = None
            if abs(price-fib[0.382])/price<0.01: current_res = ('0.382', fib[0.382])
            elif abs(price-fib[0.5])/price<0.01: current_res = ('0.5', fib[0.5])
            elif abs(price-zg)/price<0.01: current_res = ('中枢上沿', zg)

            # 止损 = 下一个阻力位 (不会在当前位被扫)
            next_resistance = []
            if current_res:
                if fib[0.5] > current_res[1]*1.01: next_resistance.append(fib[0.5])
                if fib[0.618] > current_res[1]*1.01: next_resistance.append(fib[0.618])
                if zg > current_res[1]*1.01: next_resistance.append(zg)
                if recent_high > current_res[1]*1.01: next_resistance.append(recent_high)
            if next_resistance:
                stop = min(next_resistance)  # 取最近的下一个阻力位
            else:
                stop = price * 1.05  # fallback: 5%

            targets=sorted([fib[0.236],recent_low,zd],reverse=True)
            targets=[t for t in targets if t<price*0.97][:3]
            if targets:
                r=sim_trade('short',price,stop,targets)
                if r: results[1].append({**r,'macro':macro,'meso':meso,'dir':'空',
                    'date':datetime.fromtimestamp(current_day['t']).strftime('%m-%d'),
                    'entry':price,'stop':stop,'rebound':f'{rebound_pct:.1f}%',
                    'stop_dist':f'{(stop-price)/price*100:.1f}%'})

    # 大+中=多 → 回调到支撑位做多
    if macro=='多' and meso=='多':
        if is_pulling_back and at_real_support and long_signal_quality:
            current_sup = None
            if abs(price-fib[0.236])/price<0.01: current_sup = ('0.236', fib[0.236])
            elif abs(price-fib[0.382])/price<0.01: current_sup = ('0.382', fib[0.382])
            elif abs(price-zd)/price<0.01: current_sup = ('中枢下沿', zd)

            # 止损 = 下一个支撑位
            next_support = []
            if current_sup:
                if fib[0.236] < current_sup[1]*0.99: next_support.append(fib[0.236])
                if fib[0.0] if False else recent_low < current_sup[1]*0.99: next_support.append(recent_low)
            if next_support:
                stop = max(next_support)  # 取最近的下一个支撑位
            else:
                stop = price * 0.95

            targets=sorted([fib[0.5],fib[0.618],zg])
            targets=[t for t in targets if t>price*1.03][:3]
            if targets:
                r=sim_trade('long',price,stop,targets)
                if r: results[1].append({**r,'macro':macro,'meso':meso,'dir':'多',
                    'date':datetime.fromtimestamp(current_day['t']).strftime('%m-%d'),
                    'entry':price,'stop':stop,'pullback':f'{pullback_pct:.1f}%',
                    'stop_dist':f'{(price-stop)/price*100:.1f}%'})

    # ====== VARIANT 2: 逆大势 ======
    # 大+中=空 → 跌到支撑位做反弹多
    if macro=='空' and meso=='空':
        if is_pulling_back and at_real_support and long_signal_quality:
            current_sup = None
            if abs(price-fib[0.236])/price<0.01: current_sup = ('0.236', fib[0.236])
            elif abs(price-zd)/price<0.01: current_sup = ('中枢下沿', zd)
            next_support = []
            if current_sup:
                if recent_low < current_sup[1]*0.99: next_support.append(recent_low)
            stop = max(next_support) if next_support else price*0.95
            targets=sorted([fib[0.382],sma20])
            targets=[t for t in targets if t>price*1.02][:2]
            if targets:
                r=sim_trade('long',price,stop,targets)
                if r: results[2].append({**r,'macro':macro,'meso':meso,'dir':'多(逆)',
                    'date':datetime.fromtimestamp(current_day['t']).strftime('%m-%d'),
                    'entry':price,'stop':stop,'pullback':f'{pullback_pct:.1f}%',
                    'stop_dist':f'{(price-stop)/price*100:.1f}%'})

    # 大+中=多 → 反弹到压力位做回调空
    if macro=='多' and meso=='多':
        if is_rebounding and at_real_resistance and short_signal_quality:
            current_res = None
            if abs(price-fib[0.382])/price<0.01: current_res = ('0.382', fib[0.382])
            elif abs(price-fib[0.5])/price<0.01: current_res = ('0.5', fib[0.5])
            next_resistance = []
            if current_res:
                if fib[0.5] > current_res[1]*1.01: next_resistance.append(fib[0.5])
                if fib[0.618] > current_res[1]*1.01: next_resistance.append(fib[0.618])
                if recent_high > current_res[1]*1.01: next_resistance.append(recent_high)
            stop = min(next_resistance) if next_resistance else price*1.05
            targets=sorted([fib[0.236],zd],reverse=True)
            targets=[t for t in targets if t<price*0.98][:2]
            if targets:
                r=sim_trade('short',price,stop,targets)
                if r: results[2].append({**r,'macro':macro,'meso':meso,'dir':'空(逆)',
                    'date':datetime.fromtimestamp(current_day['t']).strftime('%m-%d'),
                    'entry':price,'stop':stop,'rebound':f'{rebound_pct:.1f}%',
                    'stop_dist':f'{(stop-price)/price*100:.1f}%'})

    # ====== VARIANT 3: 中周期震荡区间 ======
    if meso=='震荡':
        # Short: 中枢上沿 + 有反弹 + 顶分型
        if is_rebounding and abs(price-zg)/price<0.01 and (has_top or (has_doji and has_upper_shadow)):
            # 止损 = 下一个阻力位 (0.5 或 0.618)
            next_res = [r for r in [fib[0.5], fib[0.618], recent_high] if r > zg*1.01]
            stop = min(next_res) if next_res else zg*1.05
            targets=sorted([fib[0.5],fib[0.382],zd],reverse=True)
            targets=[t for t in targets if t<price*0.97][:3]
            if targets:
                r=sim_trade('short',price,stop,targets)
                if r: results[3].append({**r,'macro':macro,'meso':meso,'dir':'空(上沿)',
                    'date':datetime.fromtimestamp(current_day['t']).strftime('%m-%d'),
                    'entry':price,'stop':stop,'rebound':f'{rebound_pct:.1f}%',
                    'stop_dist':f'{(stop-price)/price*100:.1f}%'})
        # Long: 中枢下沿 + 有回调 + 底分型
        if is_pulling_back and abs(price-zd)/price<0.01 and (has_bot or has_doji):
            # 止损 = 下一个支撑位 (0.236 或 波段低点)
            next_sup = [s for s in [fib[0.236], recent_low] if s < zd*0.99]
            stop = max(next_sup) if next_sup else zd*0.95
            targets=sorted([fib[0.5],fib[0.618],zg])
            targets=[t for t in targets if t>price*1.03][:3]
            if targets:
                r=sim_trade('long',price,stop,targets)
                if r: results[3].append({**r,'macro':macro,'meso':meso,'dir':'多(下沿)',
                    'date':datetime.fromtimestamp(current_day['t']).strftime('%m-%d'),
                    'entry':price,'stop':stop,'pullback':f'{pullback_pct:.1f}%',
                    'stop_dist':f'{(price-stop)/price*100:.1f}%'})

# ========== OUTPUT ==========
sep_line = '=' * 60
variants = [
    (1,'顺大势(修正)','大+中空+反弹到压力位→空 | 大+中多+回调到支撑位→多'),
    (2,'逆大势(修正)','大+中空+跌到支撑位→反弹多 | 大+中多+反弹到压力位→回调空'),
    (3,'中周期震荡(修正)','中周期震荡+反弹到上沿→空 | 回调到下沿→多,分仓止盈'),
]

for variant, name, desc in variants:
    trades=results[variant]
    if not trades:
        print(f'\n{sep_line}\n  变体{variant}: {name}\n  无交易信号\n{sep_line}')
        continue

    wins=[t for t in trades if t['pnl']>0]
    losses=[t for t in trades if t['pnl']<=0]
    wr=len(wins)/len(trades)*100 if trades else 0

    print(f'\n{sep_line}')
    print(f'  变体{variant}: {name}')
    print(f'  {desc}')
    print(sep_line)
    print(f'  总交易: {len(trades)}笔  胜率: {wr:.0f}%')
    if wins: print(f'  平均盈利: {sum(t["pnl"] for t in wins)/len(wins):.2f}%')
    if losses: print(f'  平均亏损: {sum(t["pnl"] for t in losses)/len(losses):.2f}%')
    print(f'  总盈亏: {sum(t["pnl"] for t in trades):.2f}%')
    if wins and losses:
        aw=sum(t['pnl'] for t in wins)/len(wins)
        al=abs(sum(t['pnl'] for t in losses)/len(losses))
        ev=wr/100*aw-(1-wr/100)*al
        print(f'  盈亏比: 1:{aw/al:.2f}  EV: {ev:.2f}%/笔')
    avg_exits=sum(t.get('n_exits',1) for t in trades)/len(trades)
    print(f'  平均分仓止盈: {avg_exits:.1f}批')

    # By direction
    shorts=[t for t in trades if '空' in t['dir']]
    longs=[t for t in trades if '多' in t['dir']]
    for lb,sub in [('做空',shorts),('做多',longs)]:
        if sub:
            w=[t for t in sub if t['pnl']>0]
            print(f'  {lb}: {len(sub)}笔 胜率{len(w)/len(sub)*100:.0f}% 总{sum(t["pnl"] for t in sub):.2f}%')

    # Detail
    print(f'\n  交易明细:')
    for i,t in enumerate(trades):
        e='+' if t['pnl']>0 else '-'
        n_ex=t.get('n_exits',1)
        extra=''
        if 'rebound' in t: extra=f' 反弹{t["rebound"]}'
        if 'pullback' in t: extra=f' 回调{t["pullback"]}'
        sd = t.get('stop_dist', '?')
        print(f'  {i+1}. {e} {t["date"]}{extra} {t["dir"]} @{t["entry"]:.0f}(止{t["stop"]:.0f} 距{sd}) ->{t["exit_t"]} @{t["exit_price"]:.0f} {t["pnl"]:+.2f}% [{n_ex}批]')

print(f'\n{sep_line}')
print(f'  对比总结')
print(sep_line)
for v,n in [(1,'顺大势'),(2,'逆大势'),(3,'中周期震荡')]:
    t=results[v]
    if t:
        w=[x for x in t if x['pnl']>0]
        print(f'  {n}: {len(t)}笔 胜率{len(w)/len(t)*100:.0f}% 总盈亏{sum(x["pnl"] for x in t):.2f}%')
    else:
        print(f'  {n}: 无信号')

# Show what changed vs v1 un-fixed
print(f'\n{sep_line}')
print(f'  修正前后对比')
print(sep_line)
print(f'  修正前(变体1): 4笔 胜率25% 总盈亏-6.13%')
print(f'  ── 原因: 未检查反弹方向,把低位震荡当反弹到位')
print(f'  修正后(变体1): 见上')
print(f'  新增条件: 反弹≥3% + 必须在真正压力位(Fib/中枢上沿) + 信号质量')
print(sep_line)
