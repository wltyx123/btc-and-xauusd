---
name: coin_only_analysis
description: 黄金/白银/原油/BTC/ETH只用币圈技术派V1+V2分析，不用其他框架
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 98cd027f-e946-4136-b2d5-ab7904b29d62
---

黄金/白银/原油/BTC/ETH 评测**只用币圈技术派 V1 + V2**。

- realtime-price 技能只负责获取最新价和K线形态数据
- 分析部分（方向/斐波那契/中枢/信号/方案）全部由 coin-technique V1+V2 处理
- 不再使用多框架加权评分
- 输出格式：结构分析一次 → V1方案表 → V2方案表，两个独立区块

**Why:** 用户要求精简，币圈技术派战法本身就是完整的交易框架，不需要叠加其他评分系统。

**How to apply:** 每次评测黄金/白银/原油/BTC/ETH时，realtime-price只拉数据，coin-technique做全部分析。
