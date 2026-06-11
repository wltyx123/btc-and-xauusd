---
name: comprehensive-scoring-system
description: 综合加权评分系统，将缩口水上金叉+四战法+B1/B2/B3买点+趋势位置统一为加权评分，通过Web页面展示
metadata:
  node_type: project
  type: project
  originSessionId: 6b0ad6d4-7c18-4be3-93a5-9b0d719172f7
---

已创建综合加权评分系统，将缩口水上金叉、四战法、B1/B2/B3买点类型、趋势位置四个框架统一为加权评分。

**评分维度与权重：**
- 缩口水上金叉 (25%) — 4子条件各25分：MACD水上金叉、BOLL中轨不破、缩口蓄势、季线向上
- 波浪+MACD (15%)
- PURE MACD (10%)
- 标准战法/B1/B2 (15%)
- 碗大战法 (10%)
- B1/B2/B3买点类型 (15%) — B1:85分、B2:65分、超卖区:35分
- 趋势与位置 (10%)

**总分映射：** ≥80包吃(30-50%) / ≥65中性(15%) / ≥50 B2级(20%) / <50打野(10-20%)

**访问方式：** http://127.0.0.1:8002/eval?code=XXXXXX（Web页面，含评分条和仓位建议）
**JSON API：** http://127.0.0.1:8002/api/eval?code=XXXXXX

**文件位置：** `server/comprehensive_eval.py` + `server/templates/comprehensive_eval.html`
