---
name: btc_eth_chan_fib_analysis
description: BTC/ETH缠论+斐波那契分析，chan_analysis用子波段 vs Grand Fibonacci用大结构波段
metadata: 
  node_type: memory
  type: project
  originSessionId: 9640aace-4dd3-4d2f-83af-8704080a0956
---

BTC和ETH分析使用 `脚本/chan_analysis.py` 做缠论+斐波那契多级别分析。

**chan_analysis.py 的斐波那契 vs Grand Fibonacci（2026-06-05 澄清）：**
- chan_analysis.py 取的是**最近一次显著波段**（如 82,479→72,512，跨度~19天），属于**子波段级别**
- Grand Fibonacci（币圈技术派战法V2）取的是**整个可用历史的最高最低**（如 60,000→82,800，跨度~90天），用于**大结构目标定位**
- 两者服务于不同级别，不矛盾，需同时使用：
  - Grand Fib → 大级别支撑/阻力目标（50%位=71,400 vs 趋势线=共振区）
  - chan_analysis → 子波段结构 + 中枢 + 笔方向共振
  - Tactical Fib → 4H反弹进场压力区（独立于以上两者）

**调用方式：**
- BTC: `python "脚本/chan_analysis.py"`（默认BTCUSDT）
- ETH: `python "脚本/chan_analysis.py" ETHUSDT`

**Why:** 用户要求缠论+斐波那契结合。后发现chan_analysis用的子波段与大结构波段不同，需区分使用。
**How to apply:** BTC/ETH分析时调用 `python "脚本/chan_analysis.py"`，同时用币圈技术派V2的Grand Fibonacci做为大结构参考。黄金/白银/原油跳过chan_analysis。
