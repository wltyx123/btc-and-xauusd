import requests, json
from datetime import datetime, UTC

k = requests.get('https://api.binance.com/api/v3/klines', params={'symbol':'BTCUSDT','interval':'1d','limit':90}, timeout=35).json()
klines = [{'time':x[0],'open':float(x[1]),'high':float(x[2]),'low':float(x[3]),'close':float(x[4]),'vol':float(x[5])} for x in k]

cur = klines[-1]['close']
all_h = max(x['high'] for x in klines)
all_l = min(x['low'] for x in klines)

print('BTC 日线  当前:{:.0f}'.format(cur))
print('近3月: 高={:.0f}  低={:.0f}'.format(all_h, all_l))

# 跳空检测
gaps = []
for i in range(1, len(klines)):
    p,c = klines[i-1], klines[i]
    if c['low'] > p['high']:
        gaps.append(('向上', c['low']-p['high'], c, p['high']))
    elif c['high'] < p['low']:
        gaps.append(('向下', p['low']-c['high'], c, p['low']))
print('\n[跳空] 近期:')
for t,sz,c,bd in gaps[-5:]:
    c_idx = klines.index(c)
    filled = any(k['low']<=c['low'] if t=='向下' else k['high']>=c['high'] for k in klines[c_idx+1:])
    dt = datetime.fromtimestamp(c['time']/1000, UTC).strftime('%m-%d')
    print('  {} {}跳空 gap={:.0f}->{:.0f}  {}'.format(dt, t, bd, c['close'], '已回补' if filled else '未回补'))

# K线形态
print('\n[K线形态] 近期关键:')
for i in range(1, len(klines)):
    p,c = klines[i-1], klines[i]
    body = abs(c['close']-c['open']); ul=c['high']-max(c['open'],c['close']); ll=min(c['open'],c['close'])-c['low']; tr=c['high']-c['low']
    if tr==0: continue
    sigs = []
    if body/tr<0.05 and body<0.1*(abs(p['close']-p['open'])+0.01): sigs.append('十字星')
    if body>0 and ll>=2*body and ul<=0.3*body and c['close']>c['open']: sigs.append('锤子线')
    if c['close']>c['open'] and p['close']<p['open'] and c['close']>p['open'] and c['open']<p['close']: sigs.append('看涨吞没')
    if c['close']<c['open'] and p['close']>p['open'] and c['close']<p['open'] and c['open']>p['close']: sigs.append('看跌吞没')
    for s in sigs:
        dt = datetime.fromtimestamp(c['time']/1000, UTC).strftime('%m-%d')
        if i >= len(klines)-25:
            print('  {} {} 收{:.0f}'.format(dt, s, c['close']))

# 近20日K线
print('\n[近20日K线]:')
for i in range(max(0, len(klines)-20), len(klines)):
    c = klines[i]
    dt = datetime.fromtimestamp(c['time']/1000, UTC).strftime('%m-%d')
    chg = c['close'] - c['open']
    print('  {}  O:{:.0f}  H:{:.0f}  L:{:.0f}  C:{:.0f}  {:+.0f}'.format(dt, c['open'], c['high'], c['low'], c['close'], chg))

# 支撑阻力聚类
highs=[x['high'] for x in klines]; lows=[x['low'] for x in klines]
def cluster(seq, tol=0.015):
    seq=sorted(seq); cl=[]; cur=[seq[0]]
    for v in seq[1:]:
        if abs(v-cur[-1])/max(cur[-1],0.01)<=tol: cur.append(v)
        else: cl.append(round(sum(cur)/len(cur),0)); cur=[v]
    cl.append(round(sum(cur)/len(cur),0))
    return sorted(set(cl))
res=cluster(highs); sup=cluster(lows)
all_lev = sorted(set(res+sup))
print('\n[聚类价位] (当前价{:.0f}):'.format(cur))
for lv in all_lev:
    src = []
    if lv in res: src.append('高')
    if lv in sup: src.append('低')
    pos = '阻力' if lv > cur else '支撑'
    print('  ${:.0f}  ({}) -> {}'.format(lv, '+'.join(src), pos))
