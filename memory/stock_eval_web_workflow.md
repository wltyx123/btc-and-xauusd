---
name: stock-eval-web-workflow
description: 用户要求评测个股+更新dailyOperations.txt时，必须以Web网页模式呈现结果（启动服务器+给URL），同时更新文本文件。黄金/白银/原油/BTC除外。
metadata: 
  node_type: memory
  type: feedback
  originSessionId: a47df06a-0104-4fc1-ba90-ea9b2d33649e
---

用户要求评测个股并更新dailyOperations.txt时，必须执行完整工作流：
1. 获取K线数据（脚本/fetch_wave_data.py）
2. 运行综合评分（strategy_eval + comprehensive_eval）
3. 更新dailyOperations.txt（保留持仓记录 + 追加评测 + 追加Web链接）
4. 运行 sync_holdings.py 同步持仓到 持仓/仓位总览.md
5. 启动/确认Web服务器（server/app.py）运行
6. 给用户主看板URL（http://127.0.0.1:8002/），其中包含每个持仓的综合评分+加减仓建议

**Why:** 用户更习惯在浏览器中查看可视化评分页面，而不是纯文本。主看板现在已整合四战法+综合评分+操作建议，一个页面看全。

**How to apply:** 每次用户说"我今日操作已更新"或"评测+更新"时：
1. 更新 dailyOperations.txt
2. 运行 sync_holdings.py 同步持仓
3. 确保服务器在运行
4. 直接给主看板URL http://127.0.0.1:8002/ 
5. 同时给个股评分URL方便查看详情
黄金/白银/原油/BTC不走这个流程，用realtime-price即可。
