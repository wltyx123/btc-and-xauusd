---
name: coin_v1_v2_dual_output
description: 每次评测原油/黄金/白银/BTC/ETH自动输出V1+V2双轨方案表
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 98cd027f-e946-4136-b2d5-ab7904b29d62
---

每次用户说「评测/分析 + 品种名」时，方案表**自动同时给出 V1 和 V2 两套方案**。

- **V1（标准）**：止损 = 当前关键位 ±2%，仓位 8~15%
- **V2（宽止损）**：止损 = 下一个更高级别关键位，仓位 3~5%
- 结构分析（方向/中枢/斐波那契/节奏）共用，只分析一次
- 方案表双栏：V1进场(止) / V1仓位 / V2进场(止) / V2仓位 / 目标
- 用户说「只看V1」或「只看V2」时才单独输出

**Why:** 回测验证了宽止损能过滤正常波动扫损，与标准止损是互补关系，不是替代关系。

**How to apply:** 每次出方案表时自动列出两栏，已写入 coin-technique SKILL.md 和 realtime-price SKILL.md。
