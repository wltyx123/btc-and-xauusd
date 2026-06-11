import requests, sys, io
from datetime import datetime
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print('>>> 获取数据...')
def get_klines(sym, iv, lim, end=None):
    p = {'symbol':sym,'interval':iv,'limit':lim}
    if end: p['endTime'] = end
    k = requests.get('https://api.binance.com/api/v3/klines', params=p, timeout=45).json()
    return [{'t':int(x[0])/1000,'o':float(x[1]),'h':float(x[2]),'l':float(x[3]),'c':float(x[4])} for x in k]

d = get_klines('BTCUSDT','1d',430)
h4 = []
et = int(datetime.now().timestamp()*1000)
for _ in range(3):
    b = get_klines('BTCUSDT','4h',1000,et)
    if not b: break
    h4 = b + h4; et = int(b[0]['t']*1000)-1
seen = set(); h4_d = []
for k in h4:
    if k['t'] not in seen: h4_d.append(k); seen.add(k['t'])
h4 = sorted(h4_d, key=lambda x: x['t'])
print(f'  日线:{len(d)}根  4H:{len(h4)}根')

def build_weeks(daily):
    weeks=[]; cur={'o':daily[0]['o'],'h':daily[0]['h'],'l':daily[0]['l'],'c':daily[0]['c'],'t':daily[0]['t']}
    for k in daily[1:]:
        dt=datetime.fromtimestamp(k['t']); cd=datetime.fromtimestamp(cur['t'])
        if dt.isocalendar()[1]!=cd.isocalendar()[1] or (dt-cd).days>=5:
            weeks.append(cur); cur={'o':k['o'],'h':k['h'],'l':k['l'],'c':k['c'],'t':k['t']}
        else: cur['h']=max(cur['h'],k['h']); cur['l']=min(cur['l'],k['l']); cur['c']=k['c']
    weeks.append(cur); return weeks

def find_fractal(klines):
    r=[]
    for i in range(1,len(klines)-1):
        p,c,n=klines[i-1],klines[i],klines[i+1]
        body=abs(c['c']-c['o']); tr=c['h']-c['l']; sigs=[]
        if c['h']>p['h'] and c['h']>n['h']: sigs.append(('顶分型',c['h']))
        if c['l']<p['l'] and c['l']<n['l']: sigs.append(('底分型',c['l']))
        if tr>0 and body/tr<0.1: sigs.append(('十字星',c['c']))
        ul=c['h']-max(c['o'],c['c'])
        if tr>0 and ul/tr>0.6 and body/tr<0.3: sigs.append(('长上影',c['c']))
        if sigs: r.append({'sig':sigs,'c':c['c'],'h':c['h'],'l':c['l'],'t':c['t']})
    return r

def macro_dir(wl):
    if len(wl)<4: return '震荡'
    rw=wl[-4:]; up=sum(1 for w in rw if w['c']>=w['o'])
    if up>=3: return '多'
    elif up<=1: return '空'
    return '震荡'

def meso_dir(hd):
    if len(hd)<30: return '震荡'
    s20=sum(k['c'] for k in hd[-20:])/20; s20p=sum(k['c'] for k in hd[-30:-10])/20
    p=hd[-1]['c']
    if p>s20 and s20>s20p: return '多'
    elif p<s20 and s20<s20p: return '空'
    return '震荡'

def compute_fib(h,l):
    diff=h-l; return {r:round(l+diff*r,0) for r in [0.236,0.382,0.5,0.618,0.786,1.0]}

def find_center(kl):
    sub=kl[-60:]; mids=[(k['h']+k['l'])/2 for k in sub]
    sm=sorted(mids); n=len(sm)
    return round(sm[int(n*0.25)],0), round(sm[int(n*0.75)],0)

weeks = build_weeks(d)
start_ts = datetime(2025,6,8).timestamp()
trades_detail = []

for day_idx in range(60, len(d)):
    cd = d[day_idx]
    if cd['t'] < start_ts: continue
    hd = d[:day_idx+1]
    hw = [w for w in weeks if w['t'] <= cd['t']]
    macro = macro_dir(hw); meso = meso_dir(hd)
    rd = hd[-60:]
    rh = max(k['h'] for k in rd); rl = min(k['l'] for k in rd)
    fib = compute_fib(rh, rl); zd, zg = find_center(hd)
    price = cd['c']; sma20 = sum(k['c'] for k in hd[-20:])/20
    sl = min(k['l'] for k in hd[-15:])
    sh = max(k['h'] for k in hd[-15:])
    pullback_pct = (sh - price)/sh*100 if sh > 0 else 0
    rebound_pct = (price - sl)/sl*100 if sl > 0 else 0
    ds = cd['t'] - 86400
    dh4 = [k for k in h4 if ds <= k['t'] <= cd['t']]
    if len(dh4) < 5: continue
    fractals = find_fractal(dh4)
    has_bot = any(any(s[0]=='底分型' for s in f['sig']) for f in fractals)
    has_doji = any(any(s[0]=='十字星' for s in f['sig']) for f in fractals)
    has_top = any(any(s[0]=='顶分型' for s in f['sig']) for f in fractals)
    has_us = any(any(s[0]=='长上影' for s in f['sig']) for f in fractals)

    is_pb = pullback_pct >= 3.0; is_rb = rebound_pct >= 3.0
    at_sup = (abs(price-fib[0.236])/price<0.01 or abs(price-zd)/price<0.01)
    at_res = (abs(price-fib[0.382])/price<0.01 or abs(price-fib[0.5])/price<0.01)
    long_sig = has_bot or has_doji; short_sig = has_top or (has_doji and has_us)

    # V2 逆大势 LONG
    if macro=='空' and meso=='空' and is_pb and at_sup and long_sig:
        cs = fib[0.236] if abs(price-fib[0.236])/price<0.01 else zd
        targets = sorted([t for t in [fib[0.382], sma20] if t > price*1.02][:2])
        nxt = [s for s in [rl] if s < cs*0.99]
        stop_v2 = max(nxt) if nxt else price*0.95
        if targets:
            e4h = None
            for i,k in enumerate(h4):
                if k['t'] >= cd['t']: e4h = i; break
            if e4h and e4h < len(h4)-200:
                mae=0; mae_p=price; mae_t=''; rem=list(targets); ep=None; ei=None; er=''
                for j in range(e4h+1, min(e4h+200, len(h4))):
                    dd = (price-h4[j]['l'])/price*100 if h4[j]['l']<price else 0
                    if dd>mae: mae=dd; mae_p=h4[j]['l']; mae_t=datetime.fromtimestamp(h4[j]['t']).strftime('%m-%d')
                    if h4[j]['l']<=stop_v2: ep=stop_v2; ei=j; er='止损'; break
                    if rem and h4[j]['h']>=rem[0]: ep=rem[0]; ei=j; rem.pop(0)
                    if not rem: er='止盈'; break
                    if j==min(e4h+199,len(h4)-1): ep=h4[j]['c']; ei=j; er='超时'
                if ep:
                    pnl=(ep-price)/price*100
                    trades_detail.append({'date':datetime.fromtimestamp(cd['t']).strftime('%Y-%m-%d'),
                        'dir':'多','entry':price,'stop':stop_v2,'exit':ep,'pnl':round(pnl,2),
                        'mae':round(mae,2),'mae_p':mae_p,'mae_t':mae_t,
                        'exit_t':datetime.fromtimestamp(h4[ei]['t']).strftime('%Y-%m-%d'),
                        'reason':er,'hold_d':round((ei-e4h)/6,1)})

    # V2 逆大势 SHORT
    if macro=='多' and meso=='多' and is_rb and at_res and short_sig:
        cr = fib[0.382] if abs(price-fib[0.382])/price<0.01 else fib[0.5]
        targets = sorted([t for t in [fib[0.236], zd] if t < price*0.98][:2], reverse=True)
        nxt = [r for r in [fib[0.5], fib[0.618], rh] if r > cr*1.01]
        stop_v2 = min(nxt) if nxt else price*1.05
        if targets:
            e4h = None
            for i,k in enumerate(h4):
                if k['t'] >= cd['t']: e4h = i; break
            if e4h and e4h < len(h4)-200:
                mae=0; mae_p=price; mae_t=''; rem=list(targets); ep=None; ei=None; er=''
                for j in range(e4h+1, min(e4h+200, len(h4))):
                    dd = (h4[j]['h']-price)/price*100 if h4[j]['h']>price else 0
                    if dd>mae: mae=dd; mae_p=h4[j]['h']; mae_t=datetime.fromtimestamp(h4[j]['t']).strftime('%m-%d')
                    if h4[j]['h']>=stop_v2: ep=stop_v2; ei=j; er='止损'; break
                    if rem and h4[j]['l']<=rem[0]: ep=rem[0]; ei=j; rem.pop(0)
                    if not rem: er='止盈'; break
                    if j==min(e4h+199,len(h4)-1): ep=h4[j]['c']; ei=j; er='超时'
                if ep:
                    pnl=(price-ep)/price*100
                    trades_detail.append({'date':datetime.fromtimestamp(cd['t']).strftime('%Y-%m-%d'),
                        'dir':'空','entry':price,'stop':stop_v2,'exit':ep,'pnl':round(pnl,2),
                        'mae':round(mae,2),'mae_p':mae_p,'mae_t':mae_t,
                        'exit_t':datetime.fromtimestamp(h4[ei]['t']).strftime('%Y-%m-%d'),
                        'reason':er,'hold_d':round((ei-e4h)/6,1)})

# Output
print(f'\n=== V2 逆大势 逐笔回撤明细 ({len(trades_detail)}笔) ===')
print(f'{"日期":<12} {"向":<3} {"进场":>7} {"止损":>7} {"出场":>7} {"盈亏":>7} {"最大回撤":>7} {"回撤日":<8} {"持仓":>5} {"结果"}')
print('-'*100)
for t in sorted(trades_detail, key=lambda x: x['date']):
    print(f'{t["date"]:<12} {t["dir"]:<3} {t["entry"]:>7.0f} {t["stop"]:>7.0f} {t["exit"]:>7.0f} {t["pnl"]:>+6.2f}% {t["mae"]:>+6.2f}% {t["mae_t"]:<8} {t["hold_d"]:>4.1f}d {t["reason"]}')

print(f'\n=== 回撤统计 ===')
mae_v = [t['mae'] for t in trades_detail]
hold_v = [t['hold_d'] for t in trades_detail]
print(f'  平均回撤: {sum(mae_v)/len(mae_v):.2f}%')
print(f'  最大回撤: {max(mae_v):.2f}%')
print(f'  回撤>5%: {sum(1 for m in mae_v if m>5)}笔  >10%: {sum(1 for m in mae_v if m>10)}笔  >15%: {sum(1 for m in mae_v if m>15)}笔')
print(f'  平均持仓: {sum(hold_v)/len(hold_v):.1f}天  最长: {max(hold_v):.1f}天')
print(f'  持仓>10天: {sum(1 for h in hold_v if h>10)}笔  >20天: {sum(1 for h in hold_v if h>20)}笔')

wins=[t for t in trades_detail if t['pnl']>0]
losses=[t for t in trades_detail if t['pnl']<=0]
if wins: print(f'\n  盈利{len(wins)}笔: 均回撤{sum(t["mae"] for t in wins)/len(wins):.2f}% 均持仓{sum(t["hold_d"] for t in wins)/len(wins):.1f}天')
if losses: print(f'  亏损{len(losses)}笔: 均回撤{sum(t["mae"] for t in losses)/len(losses):.2f}% 均持仓{sum(t["hold_d"] for t in losses)/len(losses):.1f}天')

# Show worst offenders
print(f'\n=== 回撤最大的5笔 ===')
for t in sorted(trades_detail, key=lambda x: -x['mae'])[:5]:
    print(f'  {t["date"]} {t["dir"]} 进{t["entry"]:.0f} 回撤{t["mae"]:.1f}%→{t["mae_p"]:.0f} 持仓{t["hold_d"]:.1f}天 结果{t["pnl"]:+.1f}%')
