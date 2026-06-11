import requests, json, sys, io
from datetime import datetime, timedelta
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# ============================================================
# BTC 币圈技术派战法 回测 (近3月: 2026-03-08 ~ 2026-06-08)
# ============================================================

print('>>> 获取BTC数据...')

def get_klines(symbol, interval, limit):
    k = requests.get('https://api.binance.com/api/v3/klines',
        params={'symbol':symbol,'interval':interval,'limit':limit}, timeout=45).json()
    return [{'t':int(x[0])/1000,'o':float(x[1]),'h':float(x[2]),'l':float(x[3]),
             'c':float(x[4]),'v':float(x[5])} for x in k]

d = get_klines('BTCUSDT','1d',150)
h4 = get_klines('BTCUSDT','4h',600)

print(f'  日线: {len(d)}根  {datetime.fromtimestamp(d[0]["t"]).strftime("%m-%d")}~{datetime.fromtimestamp(d[-1]["t"]).strftime("%m-%d")}')
print(f'  4H: {len(h4)}根  {datetime.fromtimestamp(h4[0]["t"]).strftime("%m-%d")}~{datetime.fromtimestamp(h4[-1]["t"]).strftime("%m-%d")}')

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
        ll_ = min(c['o'],c['c'])-c['l']
        if tr>0 and ll_/tr>0.6 and body/tr<0.3: sigs.append(('长下影',c['c']))
        if sigs: results.append({'t':c['t'],'sigs':sigs,'c':c['c'],'h':c['h'],'l':c['l']})
    return results

def classify_decline(klines, n=30):
    if len(klines)<n: return '数据不足'
    sub = klines[-n:]
    up = sum(1 for k in sub if k['c']>=k['o'])
    max_rb=0; cons=0; max_cons=0
    for i in range(1,len(sub)):
        if sub[i]['c']>sub[i-1]['c']: max_rb=max(max_rb,(sub[i]['c']-sub[i-1]['c'])/sub[i-1]['c']*100)
    for k in sub:
        if k['c']>=k['o']: cons+=1; max_cons=max(max_cons,cons)
        else: cons=0
    if up/n < 0.35 and max_rb < 5 and max_cons <= 2: return '阴跌'
    elif up/n < 0.55 and max_rb >= 3: return '急跌+反弹'
    else: return '震荡下跌'

def compute_fib(high, low):
    diff=high-low
    return {r: round(low+diff*r,0) for r in [0.236,0.382,0.5,0.618,0.786,1.0]}

def find_center(klines):
    sub=klines[-60:]
    mids=[(k['h']+k['l'])/2 for k in sub]
    sm=sorted(mids)
    return round(sm[int(len(sm)*0.3)],0), round(sm[int(len(sm)*0.7)],0)

print('\n>>> 开始回测...')
start_ts = datetime(2026,3,8).timestamp()

trades = []
signals_all = []
assessments = []

for day_idx in range(60, len(d)):
    current_day = d[day_idx]
    if current_day['t'] < start_ts: continue

    hist_d = d[:day_idx+1]
    hist_h4 = [k for k in h4 if k['t'] <= current_day['t']]
    if len(hist_h4) < 48: continue

    # 周线方向
    weeks=[]
    for i in range(0, len(hist_d)-5, 5):
        chunk=hist_d[i:i+5]
        if len(chunk)>=3:
            weeks.append({'o':chunk[0]['o'],'c':chunk[-1]['c']})
    weekly_dir='震荡'
    if len(weeks)>=3:
        rw=weeks[-4:]
        uw=sum(1 for w in rw if w['c']>w['o'])
        if uw<=1: weekly_dir='空'
        elif uw>=3: weekly_dir='多'

    grand_high=max(k['h'] for k in hist_d)
    grand_low=min(k['l'] for k in hist_d)
    recent_d=hist_d[-60:]
    recent_high=max(k['h'] for k in recent_d)
    recent_low=min(k['l'] for k in recent_d)
    grand_fib=compute_fib(grand_high,grand_low)
    tact_fib=compute_fib(recent_high,recent_low)
    zd,zg=find_center(hist_d)
    price=current_day['c']
    sma20=sum(k['c'] for k in hist_d[-20:])/20

    if price>zg: pos='中枢上方'
    elif price<zd: pos='中枢下方'
    else: pos='中枢内部'

    decline_type=classify_decline(hist_d)
    recent_h4=hist_h4[-20:]
    fractals=find_fractal(recent_h4)

    assessments.append({
        'date':datetime.fromtimestamp(current_day['t']).strftime('%m-%d'),
        'price':price,'weekly_dir':weekly_dir,'decline_type':decline_type,
        'grand_high':grand_high,'grand_low':grand_low,
        'recent_high':recent_high,'recent_low':recent_low,
        'sma20':sma20,'pos':pos,'zd':zd,'zg':zg,
        'tact_382':tact_fib[0.382],'tact_05':tact_fib[0.5],
        'grand_05':grand_fib[0.5]
    })

    # 做空信号
    near_resistance=(
        abs(price-tact_fib[0.382])/price<0.02 or abs(price-tact_fib[0.5])/price<0.02 or
        abs(price-sma20)/price<0.02 or abs(price-zg)/price<0.02)
    has_top=any(any(s[0]=='顶分型' for s in f['sigs']) for f in fractals[-5:]) if fractals else False
    has_bot=any(any(s[0]=='底分型' for s in f['sigs']) for f in fractals[-5:]) if fractals else False

    if weekly_dir in ['空','震荡'] and near_resistance and has_top:
        resistances=[]
        if abs(price-tact_fib[0.382])/price<0.02: resistances.append(('战术0.382',tact_fib[0.382]))
        if abs(price-tact_fib[0.5])/price<0.02: resistances.append(('战术0.5',tact_fib[0.5]))
        if abs(price-sma20)/price<0.02: resistances.append(('SMA20',sma20))
        if abs(price-zg)/price<0.02: resistances.append(('中枢上沿',zg))
        zone='+'.join([r[0] for r in resistances])
        entry=price
        if resistances: max_res=max(r[1] for r in resistances); stop=max_res*1.02
        else: stop=price*1.03
        targets=sorted([t for t in [tact_fib[0.236],grand_fib[0.5],recent_low] if t<price*0.97])
        target=targets[0] if targets else price*0.95

        e4h=None
        for i,k in enumerate(h4):
            if k['t']>=current_day['t']: e4h=i; break
        if e4h and e4h<len(h4)-40:
            ep=None; ei=None
            for j in range(e4h+1,min(e4h+120,len(h4))):
                if h4[j]['l']<=target: ep=target; ei=j; break
                if h4[j]['h']>=stop: ep=stop; ei=j; break
                if j==min(e4h+119,len(h4)-1): ep=h4[j]['c']; ei=j
            if ep:
                pnl=(entry-ep)/entry*100
                trades.append({'entry_time':datetime.fromtimestamp(h4[e4h]['t']).strftime('%m-%d %H:%M'),
                    'direction':'空','entry_price':entry,'exit_time':datetime.fromtimestamp(h4[ei]['t']).strftime('%m-%d %H:%M'),
                    'exit_price':ep,'pnl_pct':round(pnl,2),'zone':zone,'decline_type':decline_type})
        signals_all.append({'time':datetime.fromtimestamp(current_day['t']).strftime('%m-%d'),
            'type':'做空','price':price,'zone':zone,'decline_type':decline_type})

    # 做多信号
    near_support=(
        abs(price-tact_fib[0.236])/price<0.02 or abs(price-grand_fib[0.5])/price<0.02 or
        abs(price-zd)/price<0.02)
    if near_support and has_bot and decline_type!='阴跌':
        supports=[]
        if abs(price-tact_fib[0.236])/price<0.02: supports.append(('战术0.236',tact_fib[0.236]))
        if abs(price-grand_fib[0.5])/price<0.02: supports.append(('大结构0.5',grand_fib[0.5]))
        if abs(price-zd)/price<0.02: supports.append(('中枢下沿',zd))
        zone='+'.join([s[0] for s in supports])
        entry=price
        min_sup=min(s[1] for s in supports) if supports else price*0.97
        stop=min_sup*0.98
        targets=sorted([t for t in [tact_fib[0.382],sma20,zg] if t>price*1.03])
        target=targets[0] if targets else price*1.05

        e4h=None
        for i,k in enumerate(h4):
            if k['t']>=current_day['t']: e4h=i; break
        if e4h and e4h<len(h4)-40:
            ep=None; ei=None
            for j in range(e4h+1,min(e4h+120,len(h4))):
                if h4[j]['h']>=target: ep=target; ei=j; break
                if h4[j]['l']<=stop: ep=stop; ei=j; break
                if j==min(e4h+119,len(h4)-1): ep=h4[j]['c']; ei=j
            if ep:
                pnl=(ep-entry)/entry*100
                trades.append({'entry_time':datetime.fromtimestamp(h4[e4h]['t']).strftime('%m-%d %H:%M'),
                    'direction':'多','entry_price':entry,'exit_time':datetime.fromtimestamp(h4[ei]['t']).strftime('%m-%d %H:%M'),
                    'exit_price':ep,'pnl_pct':round(pnl,2),'zone':zone,'decline_type':decline_type})

# ========== 报告 ==========
print(f'\n{"="*60}')
print(f'  币圈技术派战法 BTC 3个月回测报告')
print(f'  回测期: 2026-03-08 ~ 2026-06-08')
print(f'{"="*60}')

print(f'\n【交易统计】')
print(f'  总信号数: {len(signals_all)}')
print(f'  成交通知: {len(trades)}笔')

if trades:
    wins=[t for t in trades if t['pnl_pct']>0]
    losses=[t for t in trades if t['pnl_pct']<=0]
    wr=len(wins)/len(trades)*100
    print(f'  盈利: {len(wins)}笔  亏损: {len(losses)}笔  胜率: {wr:.1f}%')
    if wins: print(f'  平均盈利: {sum(t["pnl_pct"] for t in wins)/len(wins):.2f}%')
    if losses: print(f'  平均亏损: {sum(t["pnl_pct"] for t in losses)/len(losses):.2f}%')
    print(f'  总盈亏: {sum(t["pnl_pct"] for t in trades):.2f}%')
    if wins and losses:
        aw=sum(t['pnl_pct'] for t in wins)/len(wins)
        al=abs(sum(t['pnl_pct'] for t in losses)/len(losses))
        ev=wr/100*aw-(1-wr/100)*al
        print(f'  盈亏比: 1:{aw/al:.2f}  EV: {ev:.2f}%/笔')

    shorts=[t for t in trades if t['direction']=='空']
    longs=[t for t in trades if t['direction']=='多']
    print(f'\n【按方向】')
    for lb,sub in [('做空',shorts),('做多',longs)]:
        if sub:
            w=[t for t in sub if t['pnl_pct']>0]
            print(f'  {lb}: {len(sub)}笔 胜率{len(w)/len(sub)*100:.1f}% 总{sum(t["pnl_pct"] for t in sub):.2f}%')

    print(f'\n【按下跌形态】')
    for dt in ['阴跌','急跌+反弹','震荡下跌']:
        sub=[t for t in trades if t['decline_type']==dt]
        if sub:
            w=[t for t in sub if t['pnl_pct']>0]
            print(f'  {dt}: {len(sub)}笔 胜率{len(w)/len(sub)*100:.1f}% 总{sum(t["pnl_pct"] for t in sub):.2f}%')

    print(f'\n【交易明细】')
    for i,t in enumerate(trades):
        e='✅' if t['pnl_pct']>0 else '❌'
        print(f'  {i+1}. {e} {t["entry_time"]} {t["direction"]} @{t["entry_price"]:.0f} → {t["exit_time"]} @{t["exit_price"]:.0f}  {t["pnl_pct"]:+.2f}%  [{t["zone"]}]')

# ========== 稳定性 ==========
print(f'\n{"="*60}')
print(f'  判断稳定性分析')
print(f'{"="*60}')

stability=[]
for i in range(1,len(assessments)):
    p=assessments[i-1]; c=assessments[i]
    same_center=(p['pos']=='中枢内部' and c['pos']=='中枢内部')
    pc=abs(c['price']-p['price'])/p['price']*100
    if same_center and pc<3:
        stability.append({'date':c['date'],'pc':round(pc,2),
            'dc':p['weekly_dir']!=c['weekly_dir'],
            'tc':p['decline_type']!=c['decline_type']})

if stability:
    dc=sum(1 for s in stability if s['dc'])
    tc=sum(1 for s in stability if s['tc'])
    print(f'  中枢内小幅波动(<3%)时段: {len(stability)}次')
    print(f'  方向变化: {dc}次 ({dc/len(stability)*100:.1f}%)')
    print(f'  形态变化: {tc}次 ({tc/len(stability)*100:.1f}%)')
    avg_pc=sum(s['pc'] for s in stability)/len(stability)
    print(f'  平均价格波动: {avg_pc:.2f}%')
    if dc/len(stability)<0.1: print(f'  ✅ 方向判断稳定')
    else: print(f'  ⚠️ 方向判断受小波动影响')

print(f'\n{"="*60}')
print(f'  回测完成')
print(f'{"="*60}')
