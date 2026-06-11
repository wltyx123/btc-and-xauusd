---
name: gateio-beijing-time
description: Gate.io API返回的K线/行情数据一律自动转为北京时间(UTC+8)显示
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 58e3f2ba-168d-4395-afda-b3789e0b828b
---

Gate.io 现货API返回的Unix时间戳是UTC秒，每次获取K线数据（data.py、chan_analysis.py）和实时行情（fetch_realtime.py）时，所有时间显示必须自动加8小时转为北京时间(UTC+8)。

**Why:** 用户在中国，UTC时间不直观。之前输出UTC时间导致用户需要手动心算+8。

**How to apply:**
- `gate_bot/data.py`: K线DataFrame的open_time/close_time自动+8h，日志时间用北京时间
- `scripts/chan_analysis.py`: fetch_klines()返回的time字段直接用北京时间，分析报告时间标注"北京时间"
- `scripts/fetch_realtime.py`: 查询时间显示北京时间
- 所有格式化输出中时间字段标注为"北京时间"而非"UTC"

Related: [[realtime_price_preference]] [[btc_chan_fib_analysis]]
