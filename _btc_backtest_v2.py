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
w_raw = get_klines('BTCUSDT','1w',30)

# Build actual weekly candles from daily
def build_weeks(daily):
    weeks=[]
    cur={'o':daily[0]['o'],'h':daily[0]['h'],'l':daily[0]['l'],'c':daily[0]['c'],
         't':daily[0]['t']}
    for k in daily[1:]:
        dt=datetime.fromtimestamp(k['t'])
        cur_dt=datetime.fromtimestamp(cur['t'])
        if dt.isocalendar()[1]!=cur_dt.isocalendar()[1] or (dt-cur_dt).days>=5:
            weeks.append(cur)
            cur={'o':k['o'],'h':k['h'],'l':k['l'],'c':k['c'],'t':k['t']}
        else:
            cur['h']=max(cur['h'],k['h']); cur['l']=min(cur['l'],k['l'])
            cur['c']=k['c']
    weeks.append(cur)
    return weeks

weeks=build_weeks(d)

def find_fractal(klines, window=1):
    results=[]
    for i in range(window, len(klines)-window):
        p,c,n=klines[i-1],klines[i],klines[i+1]
        body=abs(c['c']-c['o']); tr=c['h']-c['l']
        sigs=[]
        if c['h']>p['h'] and c['h']>n['h']: sigs.append(('顶分型',c['h']))
        if c['l']<p['l'] and c['l']<n['l']: sigs.append(('底分型',c['l']))
        if tr>0 and body/tr<0.1: sigs.append(('十字星',c['c']))
        ul=c['h']-max(c['o'],c['c'])
        if tr>0 and ul/tr>0.6 and body/tr<0.3: sigs.append(('长上影',c['c']))
        ll_=min(c['o'],c['c'])-c['l']
        if tr>0 and ll_/tr>0.6 and body/tr<0.3: sigs.append(('长下影',c['c']))
        if sigs: results.append({'sig':sigs,'c':c['c'],'h':c['h'],'l':c['l'],'t':c['t']})
    return results

def macro_dir(weeks_list):
    '''大周期: 近4周阴阳比'''
    if len(weeks_list)<4: return '震荡'
    rw=weeks_list[-4:]
    up=sum(1 for w in rw if w['c']>=w['o'])
    if up>=3: return '多'
    elif up<=1: return '空'
    return '震荡'

def meso_dir(hist_d):
    '''中周期: SMA20方向 + 价格位置'''
    if len(hist_d)<30: return '震荡'
    sma20=sum(k['c'] for k in hist_d[-20:])/20
    sma20_prev=sum(k['c'] for k in hist_d[-30:-10])/20  # 10天前的SMA20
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

start_ts=datetime(2026,3,8).timestamp()

# ============================================
# 三个变体回测
# ============================================
results={v:[] for v in [1,2,3]}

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

    # Get 4H fractals for the day (only use 4H data before today's close)
    day_start=current_day['t']-86400
    day_h4=[k for k in h4 if day_start<=k['t']<=current_day['t']]
    if len(day_h4)<5: continue
    fractals=find_fractal(day_h4)

    has_top=any(any(s[0]=='顶分型' for s in f['sig']) for f in fractals)
    has_bot=any(any(s[0]=='底分型' for s in f['sig']) for f in fractals)
    has_doji=any(any(s[0]=='十字星' for s in f['sig']) for f in fractals)

    # Check position relative to key levels
    at_resistance=(
        abs(price-fib[0.382])/price<0.015 or abs(price-fib[0.5])/price<0.015 or
        abs(price-zg)/price<0.015 or abs(price-sma20)/price<0.015)
    at_support=(
        abs(price-fib[0.236])/price<0.015 or abs(price-fib[0.5])/price<0.015 or
        abs(price-zd)/price<0.015)

    # --- Common: find exit in future 4H ---
    def sim_trade(direction, entry, stop, targets, max_bars=120):
        e4h=None
        for i,k in enumerate(h4):
            if k['t']>=current_day['t']: e4h=i; break
        if e4h is None or e4h>=len(h4)-max_bars: return None

        if direction=='short':
            # 分仓止盈: 1/3 at each target
            remaining_targets=list(targets)
            exit_prices=[]
            exit_bars=[]
            for j in range(e4h+1, min(e4h+max_bars, len(h4))):
                if h4[j]['h']>=stop:  # stopped out
                    exit_prices.append(stop); exit_bars.append(j); break
                if remaining_targets and h4[j]['l']<=remaining_targets[0]:
                    exit_prices.append(remaining_targets[0]); exit_bars.append(j)
                    remaining_targets.pop(0)
                    if not remaining_targets: break
                if j==min(e4h+max_bars-1,len(h4)-1):
                    if not exit_prices:
                        exit_prices=[h4[j]['c']]; exit_bars=[j]
            if not exit_prices: return None
            avg_exit=sum(exit_prices)/len(exit_prices)
            pnl=(entry-avg_exit)/entry*100
            return {'pnl':round(pnl,2),'n_exits':len(exit_prices),
                    'exit_t':datetime.fromtimestamp(h4[exit_bars[-1]]['t']).strftime('%m-%d'),
                    'exit_price':avg_exit}
        else:  # long
            remaining_targets=list(targets)
            exit_prices=[]
            exit_bars=[]
            for j in range(e4h+1, min(e4h+max_bars, len(h4))):
                if h4[j]['l']<=stop:
                    exit_prices.append(stop); exit_bars.append(j); break
                if remaining_targets and h4[j]['h']>=remaining_targets[0]:
                    exit_prices.append(remaining_targets[0]); exit_bars.append(j)
                    remaining_targets.pop(0)
                    if not remaining_targets: break
                if j==min(e4h+max_bars-1,len(h4)-1):
                    if not exit_prices:
                        exit_prices=[h4[j]['c']]; exit_bars=[j]
            if not exit_prices: return None
            avg_exit=sum(exit_prices)/len(exit_prices)
            pnl=(avg_exit-entry)/entry*100
            return {'pnl':round(pnl,2),'n_exits':len(exit_prices),
                    'exit_t':datetime.fromtimestamp(h4[exit_bars[-1]]['t']).strftime('%m-%d'),
                    'exit_price':avg_exit}

    # ====== VARIANT 1: 顺大势 ======
    # 大+中=空 → 短周期反弹到压力位做空
    # 大+中=多 → 短周期跌到支撑位做多
    if macro=='空' and meso=='空' and at_resistance and (has_top or has_doji):
        resistance_levels=[]
        if abs(price-fib[0.382])/price<0.015: resistance_levels.append(fib[0.382])
        if abs(price-fib[0.5])/price<0.015: resistance_levels.append(fib[0.5])
        if abs(price-zg)/price<0.015: resistance_levels.append(zg)
        max_res=max(resistance_levels) if resistance_levels else price*1.02
        stop=max_res*1.02
        targets=sorted([fib[0.236],recent_low,zd],reverse=True)
        targets=[t for t in targets if t<price*0.97]
        if targets:
            r=sim_trade('short',price,stop,targets[:3])
            if r: results[1].append({**r,'macro':macro,'meso':meso,'dir':'空',
                'date':datetime.fromtimestamp(current_day['t']).strftime('%m-%d'),'entry':price,'stop':stop})

    if macro=='多' and meso=='多' and at_support and (has_bot or has_doji):
        support_levels=[]
        if abs(price-fib[0.236])/price<0.015: support_levels.append(fib[0.236])
        if abs(price-zd)/price<0.015: support_levels.append(zd)
        min_sup=min(support_levels) if support_levels else price*0.98
        stop=min_sup*0.98
        targets=sorted([fib[0.382],fib[0.5],zg])
        targets=[t for t in targets if t>price*1.03]
        if targets:
            r=sim_trade('long',price,stop,targets[:3])
            if r: results[1].append({**r,'macro':macro,'meso':meso,'dir':'多',
                'date':datetime.fromtimestamp(current_day['t']).strftime('%m-%d'),'entry':price,'stop':stop})

    # ====== VARIANT 2: 逆大势（大中空→短支撑做多，大中多→短压力做空）======
    if macro=='空' and meso=='空' and at_support and (has_bot or has_doji):
        support_levels=[]
        if abs(price-fib[0.236])/price<0.015: support_levels.append(fib[0.236])
        if abs(price-zd)/price<0.015: support_levels.append(zd)
        min_sup=min(support_levels) if support_levels else price*0.98
        stop=min_sup*0.98
        targets=sorted([fib[0.382],sma20])
        targets=[t for t in targets if t>price*1.02]
        if targets:
            r=sim_trade('long',price,stop,targets[:2])
            if r: results[2].append({**r,'macro':macro,'meso':meso,'dir':'多(逆)',
                'date':datetime.fromtimestamp(current_day['t']).strftime('%m-%d'),'entry':price,'stop':stop})

    if macro=='多' and meso=='多' and at_resistance and (has_top or has_doji):
        resistance_levels=[]
        if abs(price-fib[0.382])/price<0.015: resistance_levels.append(fib[0.382])
        if abs(price-fib[0.5])/price<0.015: resistance_levels.append(fib[0.5])
        max_res=max(resistance_levels) if resistance_levels else price*1.02
        stop=max_res*1.02
        targets=sorted([fib[0.236],zd],reverse=True)
        targets=[t for t in targets if t<price*0.98]
        if targets:
            r=sim_trade('short',price,stop,targets[:2])
            if r: results[2].append({**r,'macro':macro,'meso':meso,'dir':'空(逆)',
                'date':datetime.fromtimestamp(current_day['t']).strftime('%m-%d'),'entry':price,'stop':stop})

    # ====== VARIANT 3: 中周期震荡区间内操作 ======
    if meso=='震荡':
        # Short at 中枢上沿
        if abs(price-zg)/price<0.015 and (has_top or has_doji):
            stop=zg*1.02
            targets=[fib[0.5],fib[0.382],zd]
            targets=[t for t in targets if t<price*0.97]
            if targets:
                r=sim_trade('short',price,stop,targets[:3])
                if r: results[3].append({**r,'macro':macro,'meso':meso,'dir':'空(区间上沿)',
                    'date':datetime.fromtimestamp(current_day['t']).strftime('%m-%d'),'entry':price,'stop':stop})
        # Long at 中枢下沿
        if abs(price-zd)/price<0.015 and (has_bot or has_doji):
            stop=zd*0.98
            targets=[fib[0.5],fib[0.618],zg]
            targets=[t for t in targets if t>price*1.03]
            if targets:
                r=sim_trade('long',price,stop,targets[:3])
                if r: results[3].append({**r,'macro':macro,'meso':meso,'dir':'多(区间下沿)',
                    'date':datetime.fromtimestamp(current_day['t']).strftime('%m-%d'),'entry':price,'stop':stop})

# ========== 输出报告 ==========
for variant, name, desc in [
    (1,'顺大势','大+中=空→反弹空 | 大+中=多→回调多'),
    (2,'逆大势','大+中=空→支撑多 | 大+中=多→压力空'),
    (3,'中周期震荡','中周期震荡→区间上沿空/下沿多,分仓止盈')]:

    trades=results[variant]
    if not trades:
        print(f'\n变体{variant} ({name}): 无交易信号')
        continue

    wins=[t for t in trades if t['pnl']>0]
    losses=[t for t in trades if t['pnl']<=0]
    wr=len(wins)/len(trades)*100 if trades else 0

    sep_line = '=' * 60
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
        print(f'  盈亏比: 1:{aw/al:.2f}  EV: {wr/100*aw-(1-wr/100)*al:.2f}%/笔')
    print(f'  平均分仓止盈次数: {sum(t.get("n_exits",1) for t in trades)/len(trades):.1f}')

    # 按方向
    shorts=[t for t in trades if '空' in t['dir']]
    longs=[t for t in trades if '多' in t['dir']]
    for lb,sub in [('做空',shorts),('做多',longs)]:
        if sub:
            w=[t for t in sub if t['pnl']>0]
            print(f'  {lb}: {len(sub)}笔 胜率{len(w)/len(sub)*100:.0f}% 总{sum(t["pnl"] for t in sub):.2f}%')

    # 交易明细
    print(f'\n  交易明细:')
    for i,t in enumerate(trades):
        e='+' if t['pnl']>0 else '-'
        n_exits = t.get("n_exits", 1)
        print(f'  {i+1}. {e} {t["date"]} {t["dir"]} @{t["entry"]:.0f}(止{t["stop"]:.0f}) ->{t["exit_t"]} @{t["exit_price"]:.0f} {t["pnl"]:+.2f}% [分{n_exits}批]')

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
