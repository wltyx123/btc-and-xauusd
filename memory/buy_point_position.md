---
name: buy-point-position-preference
description: 用户要求每次咨询个股(A股/美股)或黄金/白银/原油/BTC时，必须附带推荐买点和买入仓位建议
metadata:
  node_type: feedback
  type: feedback
  originSessionId: 6b0ad6d4-7c18-4be3-93a5-9b0d719172f7
---

用户明确要求：每次咨询一只票（A股/美股）或黄金/白银/原油/BTC时，必须给出推荐买点与买入仓位建议。

**执行方式：**
- 股票分析（stock-squeeze-golden-cross skill）：根据缩口水上金叉信号强度+四战法评分，定级为包吃/中性/打野，对应推荐仓位30-50%/15%/10-20%
- 商品分析（realtime-price skill）：根据多框架加权分析信号强度，给出进场区间、止损位、建议仓位比例
- 参考仓位管理框架：交易系统操作指南 §仓位管理（包吃/中性/打野三档分级+1/3分仓进场）

**Why:** 用户希望每次分析都带有可执行的交易计划，而不是纯技术分析报告。

**How to apply:** 在每次股票或商品的分析结论中，末尾加入「买卖点与仓位建议」板块，包含信号等级、推荐仓位、入场区间、止损位。
