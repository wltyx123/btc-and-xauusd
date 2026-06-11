---
name: bbi-macd-strategy
description: BBI+MACD多空联立战法 — 每次个股分析自动应用，四象限口诀判定，结果单独列出
metadata: 
  node_type: memory
  type: reference
  originSessionId: bd278f2b-16c0-4358-b66d-fe2cbbf09871
---

# BBI+MACD多空联立战法记忆

每次分析A股/美股个股时，必须自动应用BBI+MACD多空联立战法，结果以独立参考区块单独列出展示（不可混在普通分析文字中）。

**定位：独立参考区块，不参与任何评分权重计算。** 鱼头战法（BBI+MACD四象限口诀）仅用于A股/美股个股，不用于黄金/白银/原油/BTC/ETH。其结论仅供交叉验证参考，不影响综合评分的加权计算，不属于四战法（波浪+MACD / PURE MACD / 标准战法 / 碗大战法）评分体系。

## 四句口诀（四象限矩阵）

| 价格位置 | MACD金叉/双金叉 | MACD死叉 |
|---------|----------------|----------|
| BBI上方(多头) | **Rule 1: 大胆进场** | **Rule 3: 继续持有** |
| BBI下方(空头) | **Rule 4: 不要进场** | **Rule 2: 果断离场** |

## 输出格式（必须单独区块）

```
━━━ BBI+MACD多空联立战法 ━━━
当前价格: XX.XX
BBI均线:  XX.XX  →  价格在BBI【上方/下方】
MACD状态: 【金叉/死叉/双金叉】

判定结果: 【Rule 1/2/3/4】
操作建议: 【大胆进场 / 果断离场 / 继续持有 / 不要进场】
```

## 关联

- [[stock_squeeze_golden_cross]] — 每次个股分析时会同步触发此战法
- [[buy_point_position]] — 进场建议参考此战法的信号等级
