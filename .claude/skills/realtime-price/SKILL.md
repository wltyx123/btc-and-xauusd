---
name: realtime-price
description: 当用户询问或分析黄金(XAUUSD)、白银(XAGUSD)、原油(WTI/CL)、BTC、ETH的最新价格时，使用Python requests调Gate.io API（BTC+ETH）+ TwelveData（黄金）+ Gold-API（白银）+ Yahoo Finance（美原油CL=F）获取实时价，分析时调用chan_analysis.py做缠论+斐波那契多级别分析（BTC/ETH），futures_pattern.py做K线形态/跳空/支撑阻力检测（黄金/白银/原油）。任何讨论都必须在分析前先获取最新价格。TRIGGER ON 黄金 白银 原油 BTC ETH 价格 行情 最新价 XAU XAG WTI 比特币 以太坊。
---

# 实时行情获取技能（Realtime Price）

## Purpose

用户提及黄金、白银、原油、BTC、ETH这五个品种时——无论是单纯查最新价，还是讨论技术分析——**必须先获取最新价格**。使用Python requests调用API获取（已验证可用），curl不可用。所有数据标注数据来源和时间。

> **⚠️ 定位变更（2026-06-08）：** 本技能现在只负责**获取最新价 + K线形态数据**。分析部分（方向判断/斐波那契/中枢/信号/方案）全部由币圈技术派V1+V2处理，不再使用多框架加权评分。

**BTC/ETH数据源：** Gate.io API（api.gateio.ws，实时Tick），使用chan_analysis.py做缠论+斐波那契多级别分析。

## When to use me

- "黄金现在多少钱" / "查一下BTC价格" / "ETH什么价"
- "帮我看看黄金现在什么走势" / "分析一下原油的技术面"
- "黄金和BTC的最新价都查一下"
- "白银今天什么行情，支撑位在哪"
- "评测一下ETH" / "ETH怎么看"
- 任何包含"黄金/白银/原油/BTC/ETH" + "分析/走势/怎么看/判断/支撑/阻力/目标"的提问

## When NOT to use me

- 用户讨论的是A股、外汇、商品期货（玉米/铜/大豆等）——不在四品种范围内
- 纯理论讨论，不涉及当前价格（如"黄金的定价机制是什么"）
- 用户问的是历史数据或回测，不需要当前最新价

## Inputs / Preconditions

Required:
- 用户提到的品种（从对话中提取：黄金XAUUSD / 白银XAGUSD / 原油WTI / BTC）
- 查询目的（查最新价 或 技术分析）

If missing: 从用户提问中自动推断。用户没说全的品种不问，用户没提的品种不查。

## Workflow

1. **提取品种列表** — 从用户提问中识别涉及哪些品种
   - 黄金 → XAUUSD  / GC=F
   - 白银 → XAGUSD  / SI=F
   - 原油 / 美油 / WTI → WTI / CL=F
   - BTC / 比特币 / 大饼 → BTC
   Result: 品种列表

2. **获取最新价格** — BLOCKING，**永远执行，没有条件跳过。**

   **主方案（Python requests）**：
   运行脚本 `脚本/fetch_realtime.py`：
   ```bash
   python "脚本/fetch_realtime.py"
   ```
   混合多数据源：
   | 品种 | API | 实时性 |
   |------|-----|--------|
   | BTC | Gate.io API `api.gateio.ws` | 实时Tick |
   | ETH | Gate.io API `api.gateio.ws` | 实时Tick |
   | XAUUSD | TwelveData `XAU/USD`（用户免费Key） | 实时 |
   | XAGUSD | Gold-API `api.gold-api.com/price/XAG` | 秒级更新 |
   | WTI | Yahoo Finance `CL=F`（NYMEX美原油连续） | 实时 |

   脚本直接用Python的requests库访问外网API（已验证：curl不通但Python可通），无需curl或WebFetch。

   **备用方案**：如果Python requests也失败，用WebSearch搜索各品种最新报价，注明"非实时，仅供参考"。

   Result: 每个品种{品种名, 最新价, 涨跌幅, 数据来源, 获取时间（UTC）}

3. **判断用户意图** — 根据用户提问判断下一步
   - 如果用户只是查价 → 直接跳到步骤6输出表格
   - 如果用户要做技术分析/走势判断 → 继续步骤4
   Result: 执行路径选择

4. **持仓检查（新增，防错关键步骤）** — 用户讨论分析/走势/操作时，**必须确认是否有现持仓位**
   - 如果用户明确说/暗示有持仓（如"103开空""我的多单"等）或用户未主动说明：**主动询问**"你目前有持仓吗？方向、进场价、仓位？"
   - 如果用户已有持仓：必须在分析中**拆成两个维度分别给建议**：
     | 维度 | 回答什么 |
     |------|---------|
     | **新开仓分析** | 空仓的人现在该怎么做（进场/止损/目标） |
     | **持仓管理** | 有仓位的人该怎么动（加减仓/锁利/止损调整） |
   - ⚠️ **关键约束**：两个维度的结论可能矛盾。例如"94-96是理想的空单位置"（新开仓视角）但"建议当前低位减仓锁利"（持仓管理视角）。**这时候必须先写持仓管理方案，再写新开仓方案**，不要混在一起。
   - ⚠️ **常见错误（已犯过，禁止再犯）**：用"好的进场位"逻辑来指导持仓操作。有仓位的人关心的不是"哪里进场最漂亮"，而是"怎么保护已有的利润"。给出建议前，**强制问自己一句**：这个人已经有仓位在场内，我的建议是让他利润更安全、还是让他白扛波动？
   Result: 持仓确认 + 策略拆分为两个维度（新开仓 / 持仓管理）

5. **执行分析** — CONDITIONAL（仅用户要分析时执行）

   **5a. 获取K线形态数据** — 按品种选择数据源：

   **黄金（XAU/USD 现货）→ TwelveData（原生4H，现货价格）**：

   K线形态仍用 futures_pattern.py（基于日线），但结构分析改用 TwelveData：

   ```bash
   python -c "
   import requests, sys, io
   from datetime import datetime
   sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
   key = '9a742bb599a24d389c3553a1b871970c'

   # 日线
   r = requests.get(f'https://api.twelvedata.com/time_series', params={'symbol':'XAU/USD','interval':'1day','outputsize':150,'apikey':key}, timeout=35).json()
   if 'values' in r:
       vals = r['values']
       closes = [float(v['close']) for v in vals]; highs = [float(v['high']) for v in vals]
       lows = [float(v['low']) for v in vals]; opens = [float(v['open']) for v in vals]
       print(f'日线: {len(closes)}根 当前:{closes[0]:.2f} 高:{max(highs):.2f} 低:{min(lows):.2f}')
       sma20 = sum(closes[:20])/20; sma50 = sum(closes[:50])/50
       print(f'  SMA20:{sma20:.2f} SMA50:{sma50:.2f} 价在SMA20{\"上\" if closes[0]>sma20 else \"下\"}方')

   # 4H (原生!)
   r2 = requests.get(f'https://api.twelvedata.com/time_series', params={'symbol':'XAU/USD','interval':'4h','outputsize':120,'apikey':key}, timeout=35).json()
   if 'values' in r2:
       v4 = r2['values']
       c4=[float(v['close']) for v in v4]; h4=[float(v['high']) for v in v4]
       l4=[float(v['low']) for v in v4]; o4=[float(v['open']) for v in v4]
       print(f'4H: {len(c4)}根 当前:{c4[0]:.2f}')
       for i in range(1, min(len(c4)-1, 20)):
           ph,ch,nh=h4[i-1],h4[i],h4[i+1]; pl,cl,nl=l4[i-1],l4[i],l4[i+1]
           body=abs(c4[i]-o4[i]); tr=h4[i]-l4[i]
           sigs=[]
           if ch>ph and ch>nh: sigs.append(f'顶分型 H={ch:.2f}')
           if cl<pl and cl<nl: sigs.append(f'底分型 L={cl:.2f}')
           if tr>0 and body/tr<0.1: sigs.append('十字星')
           ul=h4[i]-max(o4[i],c4[i])
           if tr>0 and ul/tr>0.6 and body/tr<0.3: sigs.append('长上影')
           ll_=min(o4[i],c4[i])-l4[i]
           if tr>0 and ll_/tr>0.6 and body/tr<0.3: sigs.append('长下影')
           if sigs: print(f'  {v4[i][\"datetime\"]} {\" | \".join(sigs)} C={c4[i]:.2f}')
       up=sum(1 for j in range(1,min(10,len(c4))) if c4[j-1]>=c4[j])
       print(f'  近10根: {up}阳{min(10,len(c4))-1-up}阴')

   # 周线
   r3 = requests.get(f'https://api.twelvedata.com/time_series', params={'symbol':'XAU/USD','interval':'1week','outputsize':20,'apikey':key}, timeout=35).json()
   if 'values' in r3:
       vw = r3['values']
       cw=[float(v['close']) for v in vw[:4]]; ow=[float(v['open']) for v in vw[:4]]
       up=sum(1 for i in range(4) if cw[i]>=ow[i])
       print(f'周线近4周: {up}阳 → 大周期: {\"多\" if up>=3 else (\"空\" if up<=1 else \"震荡\")}')
   "
   ```

   **白银/原油 → Yahoo Finance（无原生4H，需1H合成）**：

   K线形态仍用 futures_pattern.py：

   ```bash
   python "脚本/futures_pattern.py" <品种>
   ```

   **5a-1. 4H信号确认（白银/原油专用·1H合成4H）** — Yahoo Finance无原生4H，从1H合成。**黄金已切到TwelveData，有原生4H，跳过此步。**

   获取近5天1H数据 → 4根1H合成1根4H → 检测分型/十字星/长上影：

   ```bash
   python -c "
   import requests, sys, io
   from datetime import datetime
   sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
   symbol = 'CL=F'  # CL=F=原油, GC=F=黄金, SI=F=白银
   r = requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{symbol}',
       params={'range':'5d','interval':'1h'},
       headers={'User-Agent':'Mozilla/5.0'}, timeout=35).json()
   if r['chart']['result']:
       q = r['chart']['result'][0]
       o = q['indicators']['quote'][0]
       c=[x for x in o['close'] if x is not None]
       h=[x for x in o['high'] if x is not None]
       l=[x for x in o['low'] if x is not None]
       op=[x for x in o['open'] if x is not None]
       t=q['timestamp']
       # 合成4H: 4根1H→1根4H, O=首根开, H=4根最高, L=4根最低, C=末根收
       o4,h4,l4,c4,t4=[],[],[],[],[]
       for i in range(0, len(c)-3, 4):
           o4.append(op[i]); h4.append(max(h[i:i+4]))
           l4.append(min(l[i:i+4])); c4.append(c[i+3])
           t4.append(t[i])
       print(f'[{symbol}] 合成4H: {len(o4)}根  当前:{c4[-1]:.2f}')
       # 信号检测
       for i in range(1, len(o4)-1):
           ph,ch,nh=h4[i-1],h4[i],h4[i+1]
           pl,cl,nl=l4[i-1],l4[i],l4[i+1]
           body=abs(c4[i]-o4[i]); tr=h4[i]-l4[i]
           ts=datetime.fromtimestamp(t4[i]).strftime('%m-%d %H:%M')
           sigs=[]
           if ch>ph and ch>nh: sigs.append(f'顶分型 H={ch:.2f}')
           if cl<pl and cl<nl: sigs.append(f'底分型 L={cl:.2f}')
           if tr>0 and body/tr<0.1: sigs.append(f'十字星')
           ul=h4[i]-max(o4[i],c4[i])
           if tr>0 and ul/tr>0.6 and body/tr<0.3: sigs.append(f'长上影')
           ll_=min(o4[i],c4[i])-l4[i]
           if tr>0 and ll_/tr>0.6 and body/tr<0.3: sigs.append(f'长下影')
           if sigs: print(f'  {ts} {\" | \".join(sigs)} C={c4[i]:.2f}')
       # 统计
       up=sum(1 for j in range(1, min(10,len(c4))) if c4[-j]>=c4[-j-1])
       print(f'  近{min(10,len(c4))}根4H: {up}阳{min(10,len(c4))-1-up}阴')
   "
   ```

   **合成4H的信号解读与原生4H相同：**
   - 反弹到压力区 + 4H顶分型 → 做空信号
   - 下跌到支撑区 + 4H底分型 → 做多信号（仅反弹，非反转）
   - 压力区 + 十字星/长上影 → 反弹动能衰竭，准备动手
   - 仅有位置无信号 → 等待

   **BTC/ETH** → 使用Gate.io API手动分析（与futures_pattern.py同级别的完整分析）：

   **BTC：**
   ```bash
   python -c "
   import requests, json
   k = requests.get('https://api.gateio.ws/api/v4/spot/candlesticks', params={'currency_pair':'BTC_USDT','interval':'1d','limit':120}, timeout=35).json()
   # Gate.io: [ts_sec, vol_quote, close, high, low, open, vol_base]
   klines = [{'time':int(x[0]),'open':float(x[5]),'high':float(x[3]),'low':float(x[4]),'close':float(x[2]),'vol':float(x[6])} for x in k]

   print(f'  BTC 日线  当前:{klines[-1][\"close\"]:.2f}')
   print(f'  近4月: 高={max(x[\"high\"] for x in klines):.2f}  低={min(x[\"low\"] for x in klines):.2f}')

   # 跳空检测
   gaps = []
   for i in range(1, len(klines)):
       p,c = klines[i-1], klines[i]
       if c['low'] > p['high']:
           gaps.append(('向上', c['low']-p['high'], c, p['high']))
       elif c['high'] < p['low']:
           gaps.append(('向下', p['low']-c['high'], c, p['low']))
   recent_gaps = gaps[-5:]
   for t,sz,c,bd in recent_gaps:
       filled = any(k['low']<=c['low'] if t=='向下' else k['high']>=c['high'] for k in klines[klines.index(c)+1:])
       print(f'    {c[\"time\"]} {t}跳空 gap={bd:.0f}→{c[\"close\"]:.0f}  {\"已回补\" if filled else \"未回补\"}')

   # K线形态
   for i in range(1, len(klines)):
       p,c = klines[i-1], klines[i]
       body = abs(c['close']-c['open']); ul=c['high']-max(c['open'],c['close']); ll=min(c['open'],c['close'])-c['low']; tr=c['high']-c['low']
       if tr==0: continue
       sigs = []
       if body/tr<0.05 and body<0.1*(abs(p['close']-p['open'])+0.01): sigs.append(f'十字星 收{c[\"close\"]:.0f}')
       if body>0 and ll>=2*body and ul<=0.3*body and c['close']>c['open']: sigs.append(f'锤子线 收{c[\"close\"]:.0f}')
       if c['close']>c['open'] and p['close']<p['open'] and c['close']>p['open'] and c['open']<p['close']: sigs.append(f'看涨吞没 收{c[\"close\"]:.0f}')
       if c['close']<c['open'] and p['close']>p['open'] and c['close']<p['open'] and c['open']>p['close']: sigs.append(f'看跌吞没 收{c[\"close\"]:.0f}')
       if body>0 and ul>=2*body and ll<=0.3*body: sigs.append(f'倒锤子 收{c[\"close\"]:.0f}')
       for s in sigs:
           print(f'    {c[\"time\"]} {s}')

   # 波段支撑阻力（聚类）
   highs=[x['high'] for x in klines]; lows=[x['low'] for x in klines]
   def cluster(seq, tol=0.015):
       seq=sorted(seq); cl=[]; cur=[seq[0]]
       for v in seq[1:]:
           if abs(v-cur[-1])/max(cur[-1],0.01)<=tol: cur.append(v)
           else: cl.append(round(sum(cur)/len(cur),0)); cur=[v]
       cl.append(round(sum(cur)/len(cur),0))
       return sorted(set(cl))[-5:]
   res=cluster(highs); sup=cluster(lows)
   print(f'  阻力: {\"  \".join(str(int(r)) for r in res)}')
   print(f'  支撑: {\"  \".join(str(int(s)) for s in sup)}')
   "
   ```

   **ETH：** 同上，将 `BTC_USDT` 替换为 `ETH_USDT`。

   **5b. 多周期K线分析 — 仅BTC/ETH**（黄金/白银/原油**已移除**此步骤，用户要求）
   **为什么需要这个步骤（BTC/ETH）：** chan_analysis只有日线/4H/1H缠论结构，分析维度单一。多周期共振判断（如日线空+4H多=反弹 vs 三周期都空=趋势空）能显著提高判断准确度。

   按品种选择对应的API命令执行（每个品种执行一次）：

   **BTC/ETH — Gate.io API：**

   **BTC：**
   ```bash
   python -c "
   import requests
   def f(pair, interval, limit, label):
       k = requests.get('https://api.gateio.ws/api/v4/spot/candlesticks', params={'currency_pair':pair,'interval':interval,'limit':limit}, timeout=35).json()
       # Gate.io: [ts_sec, vol_quote, close, high, low, open, vol_base]
       h=[float(x[3]) for x in k]; l=[float(x[4]) for x in k]; c=[float(x[2]) for x in k]
       print(f'  [{label}] 当前:{c[-1]:.0f}  区间:{max(h):.0f}/{min(l):.0f}')
       for p in [5,10,20,50]:
           if len(c)>=p: print(f'    SMA{p}:{sum(c[-p:])/p:.0f} 价{\"上\" if c[-1]>sum(c[-p:])/p else \"下\"}')
       n=min(limit-1,20); up=sum(1 for i in range(1,n+1) if c[-i]>c[-i-1])
       print(f'    近{n}K:{up}阳{n-up}阴  压力:{max(h[-10:]):.0f} 支撑:{min(l[-10:]):.0f}')
   f('BTC_USDT','1d',60,'日线'); f('BTC_USDT','4h',60,'4H'); f('BTC_USDT','1h',48,'1H')
   "
   ```

   **ETH：** 同上，将 `BTC_USDT` 替换为 `ETH_USDT`。

   **~~黄金（GC=F）/ 白银（SI=F）/ 原油（CL=F）— 已移除~~** （用户要求移除三周期SMA共振，此节不再执行）
   ```bash
   python -c "
   import requests, json
   symbol='GC=F'  # GC=F=黄金, SI=F=白银, CL=F=原油
   def f(interval, label, limit=60):
       r = requests.get('https://query1.finance.yahoo.com/v8/finance/chart/'+symbol, params={'range':'2mo','interval':interval}, headers={'User-Agent':'Mozilla/5.0'}, timeout=35).json()
       if not r['chart']['result']: return
       q = r['chart']['result'][0]
       t=q['timestamp']; o=q['indicators']['quote'][0]
       if 'close' not in o: return
       c=[x for x in o['close'] if x is not None]
       if len(c) == 0: return
       h=[x for x in o['high'] if x is not None]; l=[x for x in o['low'] if x is not None]
       c=c[-limit:]; h=h[-limit:]; l=l[-limit:]
       print(f'  [{label}] 当前:{c[-1]:.2f}  区间:{max(h):.2f}/{min(l):.2f}')
       for p in [5,10,20]:
           if len(c)>=p: print(f'    SMA{p}:{sum(c[-p:])/p:.2f} 价{\"上\" if c[-1]>sum(c[-p:])/p else \"下\"}')
       n=min(len(c)-1,20); up=sum(1 for i in range(1,n+1) if c[-i]>c[-i-1])
       print(f'    近{n}K:{up}阳{n-up}阴  压力:{max(h[-10:]):.2f} 支撑:{min(l[-10:]):.2f}')
   f('1d','日线')
   f('1h','1H')  # Yahoo没有原生4H，用1H代替
   "
   ```

   **5b的输出必须整理成如下格式呈现给用户，统一三周期对比：**
   ```
   | 周期 | 价格 vs SMA | 阴阳比 | 近10K区间 |
   |------|------------|--------|-----------|
   | 日线 | 🟢🔴 在所有SMA上/下 | X阳Y阴 | 支撑~压力 |
   | 4H   | 🟢🔴 在SMAX上/下 | X阳Y阴 | 支撑~压力 |
   | 1H   | 🟢🔴 在SMAX上/下 | X阳Y阴 | 支撑~压力 |
   ```
   三周期颜色解释：
   - 🔴 **三周期共振空**（全部在SMA下方）→ 趋势空头，反弹空为主
   - 🟢 **三周期共振多**（全部在SMA上方）→ 趋势多头，回调多为主
   - 🟡 **周期分化**（部分多部分空）→ 震荡或转折，顺大周期方向做

   **5c-1. 缠论+斐波那契多级别分析（BTC/ETH专用）** — 使用缠论全流程分析BTC/ETH的日线/4H/1H结构
   **BTC/ETH需要执行此步骤**，黄金/白银/原油跳过。

   ```bash
   python "脚本/chan_analysis.py"          # BTC
   python "脚本/chan_analysis.py" ETHUSDT  # ETH
   ```
   该脚本基于Gate.io API，自动完成以下内容：
   - **K线包含处理** — 合并相邻包含K线
   - **分型识别** — 顶分型/底分型
   - **笔识别** — 顶底交替连接成笔
   - **中枢识别** — 三笔重叠区(ZG/ZD)
   - **斐波那契回撤** — 基于笔波段的0.236/0.382/0.5/0.618/0.786
   - **级别联立** — 日线+4H+1H三周期对比
   - **缠论+斐波那契汇聚** — 中枢边界与斐波那契位的重合检测

   输出包含三个时间周期的完整缠论结构，直接用于综合研判。
   注意: 该脚本产生的是缠论结构判断（三周期笔方向共振/分化），与步骤5b的SMA多周期共振（价格在均线上方/下方）是不同的分析框架，两者结论可能一致也可能矛盾，综合判断时需综合考量。

   输出格式示例及解读：
   ```
   【基准斐波那契】（日线波段 05-10~05-29  高82479→低72512）
      0.236=80127 | 0.382=78672 | 0.5=77496 | 0.618=76320 | 0.786=74645
      ← 一套基准，基于日线大波段，不按周期分别算

   【日线】 (200根K线, 处理后147根)
      顶分型 05-31 74276 | 底分型 05-29 72512  ← 最近分型
      38笔 | 最近: v 78080→72512                ← 笔计数+最近方向
      中枢: [74290, 78080] 宽3790 | 价在中枢下方  ← ZG/ZD+现价位置
      与斐波那契: 中枢内含3个斐波那契位(0.5,0.618,0.786)
        上沿78080≈斐0.382(78672) 偏差0.8% ⭐      ← ⭐=偏差<1%强汇聚
        下沿74290≈斐0.786(74645) 偏差0.5% ⭐

   【4H】 (300根K线, 处理后202根)
      中枢: [73400, 74144] | 价在中枢下方
      与斐波那契: 上沿74144≈斐0.786(74645) 偏差0.7% ⭐

   【1H】 (400根K线, 处理后280根)
      中枢: [73456, 74024] | 价在中枢下方

   【级别联立】
      日线: [下]笔 中枢下方
      4H:  [下]笔 中枢下方
      1H:  [下]笔 中枢下方
      → [空] 三周期笔方向共振向下  ← 缠论视角的三周期方向

   【缠论+斐波那契汇聚】
      日线 中枢[74290,78080] 密集区(3个斐波那契位)
      4H/1H 边界与斐波那契重合
      → 多周期重叠+斐波那契密集=关键区域

   【现价与关键位】
      当前 72866
      斐0.786 74645 (现价在其2.4%下方)  ← 距各关键位的距离
   ```
   关键解读规则：
   - **三周期笔方向一致** → 趋势明确（共振做单方向）
   - **笔方向分化** → 震荡或转折（大周期方向优先）
   - **中枢内嵌多个斐波那契位** → 强支撑/压力区
   - **中枢边界≈斐波那契位(偏差<1%)** → 关键价位 ⭐

   **5c. 综合判断** — 基于以下**核心**数据源做最终判断：
   1. 步骤2的最新价
   2. 步骤5a的日线形态（跳空/吞没等，不含双顶底）
   3. 步骤5b的多周期SMA（**仅BTC/ETH**，黄金/白银/原油已移除）
   4. **步骤5c-1的缠论+斐波那契结构（分型/笔/中枢/级别联立，仅BTC/ETH）**

   使用多框架加权法进行分析，三周期共振的优先级高于单一形态信号。
   缠论结构判断（笔方向共振/分化）与SMA多周期共振（均线上下方）是两个独立框架，对于BTC分析两者必须同时使用。

   **⚠️ 币圈技术派战法（三周期定方向/中枢/斐波那契/节奏/信号）不作为评分维度纳入综合判断。它以独立参考区块的形式展示在核心评分之后，供用户交叉验证，但不影响评分权重。**
   
   **⚠️ 鱼头战法（BBI+MACD四象限口诀）不适用于黄金/白银/原油/BTC/ETH分析，不在这些品种中使用。**（鱼头战法专门用于A股/美股个股分析，由bbi-macd-strategy技能处理。）

   **⚠️ 综合判断时，必须结合步骤4的持仓检查结果**：
   - 如果用户有持仓：先写持仓管理方案（保护利润/调整止损/加减仓），再写新开仓方案
   - 如果用户无持仓：正常给出新开仓分析即可
   - 两个维度的方案如果结论矛盾，以持仓管理优先
   
   **⚠️ 反弹到阻力位开空（固定备选方案 — 黄金/白银/原油专用）** — 每次分析黄金/白银/原油时，方案表中**必须始终列出**一个"反弹到阻力位开空"的小仓位方案作为D方案：
   
   **策略逻辑：** 在大趋势为空头的背景下，价格反弹到关键技术阻力位（如日线SMA20、斐波那契0.382~0.5压力区、中枢上沿、双顶颈线等）时，以**小仓位（3~5%）**开空，止损设在阻力位上方。该策略本质是"顺大趋势、逆小反弹"，做的是反弹结束、回归大趋势的那一段。
   
   **关键约束（不可违反，已写进方法自检清单）：**
   - ⛔ **不计入综合评分权重** — 不参与多框架加权评分，不影响A/B/C方案的评分结果
   - ⛔ **不替代其他方案** — 与A/B/C方案并列展示，不覆盖、不替代任何既有方案
   - ⛔ **独立计算** — 该方案的胜率/盈亏比/EV独立计算，不影响其他方案
   - 📌 **必须标注"小仓位"** — 仓位建议不超过5%
   - 📌 **技术面不适用时仍列出** — 若完全不适合该策略（如多头趋势明确、无明显阻力位可参考），标注"当前不适用"并说明原因
   
   给出预测或操作建议时，**必须附带胜率和盈亏比**，最终用期望值(EV)核验正负。

   **5c-0. 方案输出前强制防错检查（BLOCKING·不可跳过）** — 每次输出A/B/C/D方案表之前，必须依次完成以下四项检查，任何一项不通过即重新设计方案：

   ```
   ┌─────────────────────────────────────────────────────────┐
   │ 检查0 — 结构稳定性：核心结论是否因现价小幅波动而漂移？         │
   │   → 现价从$93变到$95，方向判断/关键位/策略方向一个字都不该改  │
   │   → 只改「距离数字」和「触发状态」                          │
   │   → 如果核心判断变了 → 把噪声当信号了，重做                  │
   ├─────────────────────────────────────────────────────────┤
   │ 检查1 — 形态分流是否匹配？                                 │
   │   → 阴跌=分批建仓 / 急跌+反弹=等压力区 / 震荡下跌=中枢边界操作 │
   │   → 禁止把阴跌的分批逻辑硬套到急跌反弹行情                   │
   ├─────────────────────────────────────────────────────────┤
   │ 检查2 — 每个方案的止损是否自洽？                            │
   │   → 「如果价格到了止损位，我是不是反而更想加仓？」            │
   │   → 是 → 止损设错了，方案毙掉                              │
   │   → 止损位 = 最优进场位 → 逻辑矛盾 → 不能开                 │
   ├─────────────────────────────────────────────────────────┤
   │ 检查3 — 每个方案的赚钱路径是否物理成立？                     │
   │   → 做空=价格跌赚钱 / 做多=价格涨赚钱，确认方向对吗？         │
   │   → 价格朝止损方向走，是浮盈还是浮亏？（别搞反）             │
   │   → 禁止把"分批建仓=好"的预设结论倒推进方案                  │
   ├─────────────────────────────────────────────────────────┤
   │ 检查4 — 信号够了（≥3工具），还是在等"更完美"？              │
   │   → 「价格直接朝预期方向走，我会不会踏空？」→会=该动手      │
   │   → 数清楚几个独立工具: 斐波那契/中枢/SMA/4H分型/结构位     │
   │   → 4H顶/底分型≥2次在同一区域 = 1个独立工具（不能漏）        │
   │   → ≥3工具⭐⭐ → 可动手, 别等"4工具的那个位"               │
   └─────────────────────────────────────────────────────────┘
   ```

   四项检查全部通过后，方可输出方案表。在输出末尾附上检查结果摘要：
   ```
   | 检查 | 结果 | 
   |:--:|:--:|
   | 0-结构稳定 | ✅ |
   | 1-形态分流 | ✅ |
   | 2-止损自洽 | ✅ |
   | 3-物理成立 | ✅ |
   | 4-信号≥3工具 | ✅ |
   ```

   **同时给出买卖点与仓位建议**，必须使用 V1+V2 双轨表格格式（黄金/白银/原油/BTC/ETH 完全一致）：

   ```
   | 方案 | 方向 | V1进场(止) | V1仓位 | V2进场(止) | V2仓位 | 目标 |
   |------|:--:|------|:--:|------|:--:|------|
   | A-主要 | 空 | $97~99(止100) | 10% | $97~99(止109) | 5% | $89→$86 |
   | B-备选 | 多 | $89~90(止87) | 8%  | $89~90(止80) | 5% | $94→$97 |
   | C-不建议 | — | — | — | — | — | — |
   | D-反弹空(小仓) | 空 | $97~99(止100) | 5% | $97~99(止109) | 3% | $92→$89 |
   ```

   **V1 vs V2 止损规则：**
   - **V1（标准）**：止损 = 当前进场位所在关键位 +2%（空）或 -2%（多），仓位 8~15%
   - **V2（宽止损）**：止损 = 下一个更高级别关键位，仓位 3~5%
   - 方向/进场区间/目标 两套共用，只有止损距离和仓位不同
   - 用户说「只看V1」或「只看V2」时才单独输出单栏表格

   **同时给出买卖点与仓位建议**，必须使用统一表格格式（黄金/白银/原油/BTC完全一致）：
   ```
   | 方案 | 方向 | 进场 | 止损 | 目标 | 胜率 | 盈亏比 | EV |
   |------|------|------|------|------|------|--------|-----|
   | A-主要方向 | 多/空 | xx~xx | xx | xx→xx | xx% | 1:x | 正/负 |
   | B-备选方向 | 多/空 | xx~xx | xx | xx→xx | xx% | 1:x | 正/负 |
   | C-不建议 | — | — | — | — | — | — | 负 |
   | D-反弹阻力位空(小仓位) | 🔴空 | 阻力位附近 | 阻力位上方 | 回调目标 | 30~40% | 1:2 | 见分析 |
   ```
   **重要：** D行（反弹阻力位空）为固定备选方案，必须始终列出。该方案不参与综合评分权重计算，仓位不超过5%。如果技术面当前不适用，在方案表中保留D行并标注"当前不适用"。
   同时列出确信等级、仓位比例参考：
   - **高确信**（多框架共振、通道方向清晰、关键支撑/压力明确）：仓位可偏重（10~20%）
   - **中等确信**（部分框架共振但有矛盾信号）：仓位中等（5~10%）
   - **低确信**（方向不明、震荡行情、信号杂乱）：轻仓或观望（0~5%）
   参考依据：交易系统操作指南 §仓位管理。

   **注意：步骤2的数据是分析的基础，不会因为要做分析就跳过查价。**
   Result: 技术分析结论，含三周期共振判断、胜率、盈亏比、EV、仓位建议，已按持仓状态拆分为两维度

   **5c-2. 强趋势分批建仓原则（防踏空机制）** — 当三周期共振方向一致+缠论笔方向共振时，**禁止只给单一"等回调进场"方案**。

   **核心铁律（2026-06-03 BTC教训固化）：**
   > 在强趋势里，**先要有仓位，再追求位置**。踏空的风险 ≥ 进场位置不佳的风险。

   **为什么需要这个原则：**
   - 把"盈亏比最优"当成"执行优先级最高" → 会在三周期共振空的行情里标"反弹空为推荐"，路径依赖等回调
   - 如果行情不回调直接走 → 完全踏空一整段行情
   - 如BTC 2026-06-03：日线/4H/1H三周期共振空，6阳14阴极端偏空，只等反弹到67,900空 = 40%概率踏空
   - 三批方案EV (0.97%) vs 只等反弹EV (0.37%) → **分批建仓EV是单等反弹的2.6倍**

   **执行规则（三周期共振确认时必须执行）：**

   **步骤1 — 识别当前最小周期中枢（缠论1H中枢或等价的震荡区间）**
   - 中枢上沿 = 理想加仓区（反弹空的最佳位置）
   - 中枢下沿 = 突破追空的触发线
   - 中枢内部 = 底仓区（现价若在中枢内部，直接拿底仓）

   **步骤2 — 设计三批方案，必须全部列出：**
   ```
   | 批次 | 触发条件 | 仓位 | 止损 | 逻辑 |
   |------|----------|------|------|------|
   | 第1批-底仓 | 现价（中枢内部）直接进 | 3~5% | 中枢上方 | 防止不回调直接走，确保有仓位在场 |
   | 第2批-加仓 | 反弹到中枢上沿+顶分型确认 | 5~8% | 日线顶分型上方 | 理想加仓位，盈亏比最优 |
   | 第3批-追仓 | 跌破中枢下沿确认 | 3~5% | 中枢内部 | 突破确认顺势加仓，防止阴跌不反弹 |
   ```

   **步骤3 — 做三路径EV对比：**
   - 必须计算「三批方案」vs「只等最佳位置」的EV差异
   - 路径概率用三周期共振强度+K线阴阳比估算
   - 如果三批方案EV显著更高 → 方案表中A方案应为三批方案，而非单等反弹

   **步骤4 — 方案表结构调整：**
   - 当三周期共振确认时，A方案**必须是分批建仓方案**，B方案为单批次备选
   - 方案表中标注每批的触发条件、仓位、止损
   - 总仓位三批合计不超过15%（高确信）或10%（中等确信）

   **⛔ 禁止行为（已犯过，写入skill防止再犯）：**
   - ❌ 三周期共振空却标"反弹空为推荐A方案" → 应标"分批建仓为推荐A方案"
   - ❌ 只给一个"等回调到XX位置再空"的方案 → 必须同时给底仓方案
   - ❌ 用"盈亏比最优"作为唯一方案排序依据 → 先确保有仓位，再优化位置
   - ❌ 不给踏空概率 → 必须估算路径概率，让用户知道等回调的踏空风险

   **自检问题（每次出方案前强制问自己）：**
   1. 三周期共振方向是否一致？是 → 必须用分批建仓
   2. 我给的A方案是否需要等回调？是 → 检查是否有底仓方案
   3. 如果行情直接走不回调，用户会不会踏空？会 → 方案不合格，重做

   **5d. 方法自检（防漏检查）** — 在输出最终结果之前，强制执行一次方法完整性检查
   逐项核对以下清单，标记哪些做了、哪些没做，并列出在回答末尾：

   ```
   ## 分析方法检查清单
   | 分析方法 | 本次是否使用 | 备注 |
   |---------|------------|------|
   | 实时最新价获取 | ✓/✗ | — |
   | 跳空缺口检测+回补状态 | ✓/✗ | — |
   | 关键K线形态（十字星/吞没/锤子） | ✓/✗ | — |
   | 波段支撑阻力聚类 | ✓/✗ | — |
   | 双顶/双底识别 | ✗ | 已移除（用户要求），黄金/白银/原油分析中不使用 |
   | 头肩顶/头肩底识别 | ✓/✗ | 仅黄金/白银/原油 |
   | 斐波那契回撤关键位（0.236/0.382/0.5/0.618） | ✓/✗ | — |
   | 缠论多级别分析（分型/笔/中枢/级别联立） | ✓/✗ | 仅BTC/ETH |
   | 缠论+斐波那契汇聚检测 | ✓/✗ | 仅BTC/ETH |
   | 多周期SMA（日线/4H/1H） | ✗ | 已移除（用户要求），仅BTC/ETH保留 |
   | 三周期共振方向判断 | ✗ | 已移除（用户要求），仅BTC/ETH保留 |
   | 币圈技术派战法（三周期定方向/中枢/斐波那契/节奏/信号） | ✓/✗ | 参考输出，不计入评分 |
   | 鱼头战法 BBI+MACD四象限口诀 | ✗ | 不适用于黄金/白银/原油/BTC/ETH，仅A股/美股个股用 |
   | 持仓检查（有/无持仓分维度） | ✓/✗ | — |
   | 胜率+盈亏比+EV | ✓/✗ | — |
   | 买卖点+仓位建议 | ✓/✗ | — |
   | 反弹阻力位空(D方案) | ✓/✗ | 固定备选方案，必须列出；不适用时标注原因 |
   | 强趋势分批建仓（三周期共振时A方案=分批，禁止单等反弹） | ✓/✗ | 三周期共振时强制执行，方案表A必须为分批方案 |
   ```

   如果某项为✗，**必须写原因**（如：数据不支持 / 该品种无法检测 / 用户只要求查价 / 疏忽遗漏）。如果是疏忽遗漏，立即补充分析。

   这个清单的最终目的是：**让你自己有地方可查，让用户有机会指出"你漏了什么"**，避免不同品种分析深度不一致的情况。

   Result: 方法完整性检查清单，附在最终输出末尾

6. **输出结果** — 统一格式展示（核心评分与参考区块严格分离）
   
   输出的结构层次（按顺序）：
   
   a. **核心评分区块**（用于综合判断和操作方案）：
      - 最新价表格
      - 三周期SMA共振表（**仅BTC/ETH**，黄金/白银/原油不输出）
      - 形态分析（跳空/K线形态，不含双顶底）
      - 支撑阻力聚类
      - 斐波那契关键位
      - 缠论+通道分析（BTC/ETH）
      - 多框架加权综合判断 → 操作方案
   
   b. **独立参考区块**（不作为评分依据，仅作交叉验证）：
      - 📖 币圈技术派战法 — 单独区块展示（三周期定方向/中枢/斐波那契/节奏/信号）
   **注意：鱼头战法（BBI+MACD四象限口诀）不适用于黄金/白银/原油/BTC/ETH，不在独立参考区块中列出。**
   
   c. **方法自检清单**（确保分析完整性）

   查价模式:
   ```
   | 品种 | 最新价 | 涨跌幅 | 来源 |
   |------|--------|--------|------|
   | BTC  | $xx,xxx| +x.xx% | Gate.io |
   | 黄金 | $x,xxx | +x.xx% | TwelveData |
   ```
   分析模式: 上述表格 + K线形态报告 + 斐波那契分析 + 多框架综合判断（BTC/ETH额外含三周期共振表+缠论，黄金/白银/原油已移除三周期SMA共振）
   Result: 最终交付内容

## Outputs

- **价格查询**: 表格形式，包含品种、最新价、涨跌幅、来源
- **技术分析核心**: 上述表格 + futures_pattern.py形态检测报告 + 斐波那契分析 + 多框架加权分析 + 操作方案（BTC/ETH额外含三周期共振分析表+缠论）
- **独立参考区块**: 币圈技术派战法 — 以独立参考区块展示在核心评分之后，供交叉验证，**不计入评分权重**。鱼头战法（BBI+MACD四象限口诀）不适用于黄金/白银/原油/BTC/ETH，不在此区块中展示。
- **三周期共振表**：仅BTC/ETH输出。黄金/白银/原油已移除SMA共振功能。
- **预测和建议必须包含**: 每方案的胜率(百分比)、盈亏比(R:R)、期望值(EV)，EV为负的方案标注"不推荐"
- **必须包含仓位建议**: 根据信号强度给出推荐仓位比例、进场区间、止损位
- 必须在呈现中注明数据来源和获取时间

## Error handling / Fallback

- **Python requests超时或失败**: 改用WebSearch搜索各品种最新报价，注明"非实时，仅供参考"
- **多周期API请求中部分失败**: 用成功获取到的周期做判断，标注缺失的周期
- **搜索结果中价格来源不一致**: 取东方财富/金十数据等中文主流平台数据，多来源交叉验证
- **所有方式都失败**: 明确告知用户"当前无法获取实时数据"，并用最近一次已知价格做参考
- **价格明显异常（偏离前日>20%）**: 多查一个数据源交叉验证

## Resources

- `../fupanxitong/WaveformTheory-Clean/脚本/fetch_realtime.py` — Python实时行情获取脚本（主方案）
- `../fupanxitong/WaveformTheory-Clean/脚本/futures_pattern.py` — 期货K线形态分析脚本（跳空+跳空后行为/吞没/支撑阻力/双顶底/头肩顶）
- `../fupanxitong/WaveformTheory-Clean/脚本/target_analysis.py` — 多方法目标位验证（波浪理论/斐波那契扩展+回撤/通道量度/支撑汇聚）
- `../fupanxitong/WaveformTheory-Clean/脚本/chan_analysis.py` — 缠论+斐波那契多级别分析（分型/笔/中枢/级别联立，BTC/ETH）
