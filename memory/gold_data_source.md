---
name: gold_data_source
description: 黄金分析使用TwelveData XAU/USD现货数据（原生4H），白银/原油保持Yahoo Finance
metadata: 
  node_type: memory
  type: reference
  originSessionId: 98cd027f-e946-4136-b2d5-ab7904b29d62
---

黄金 K线数据源已切换到 TwelveData XAU/USD 现货：

| 品种 | K线数据源 | 4H | 价格类型 |
|------|------|:--:|------|
| 黄金 | TwelveData XAU/USD | ✅ 原生 | 现货 |
| 白银 | Yahoo Finance SI=F | ❌ 1H合成 | 期货 |
| 原油 | Yahoo Finance CL=F | ❌ 1H合成 | 期货 |

TwelveData API Key: `9a742bb599a24d389c3553a1b871970c`（免费）
- 日线: `time_series?symbol=XAU/USD&interval=1day&outputsize=150`
- 4H: `time_series?symbol=XAU/USD&interval=4h&outputsize=120`
- 周线: `time_series?symbol=XAU/USD&interval=1week&outputsize=20`
- 免费额度: 800次/天

白银和原油 TwelveData 免费版不支持 time_series，保持 Yahoo Finance。
