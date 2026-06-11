---
name: realtime-price-preference
description: 用户要求所有涉及黄金、白银、原油、BTC、ETH的价格查询和技术分析，必须先通过API/网页获取最新实时价格，不能使用搜索结果的延迟数据
metadata:
  node_type: memory
  type: user
  originSessionId: 6b0ad6d4-7c18-4be3-93a5-9b0d719172f7
---

用户明确要求：在讨论或分析黄金(XAUUSD)、白银(XAGUSD)、原油(WTI/CL)、BTC、ETH这五个品种时——无论是单纯查最新价还是做技术分析/走势判断——**必须先通过实时数据源获取最新价格**，不能用网页搜索可能延迟的数据。

实际可用的数据获取方式（已验证）：

**✅ Python requests（主方案）— 混合多数据源：**
- BTC: Gate.io `https://api.gateio.ws/api/v4/spot/tickers?currency_pair=BTC_USDT` 实时Tick
- ETH: Gate.io `https://api.gateio.ws/api/v4/spot/tickers?currency_pair=ETH_USDT` 实时Tick
- XAUUSD: TwelveData `XAU/USD` + 用户免费Key（`TD_KEY`），现货价
- XAGUSD: Gold-API `https://api.gold-api.com/price/XAG`（TwelveData需付费）
- WTI: Yahoo Finance chart API `CL=F` (NYMEX美原油连续)，TwelveData需付费

**❌ 不通的方式：**
- curl调Binance/CoinGecko API ❌ 网络超时
- WebFetch抓英为财情 ❌ 域名被屏蔽
- WebSearch搜索 ✅ 通但有延迟，作为备用

**执行方式：** 使用python直接运行脚本路径（避免Shell编码问题）：
```bash
"c:/Program Files/Python312/python.exe" "C:/Users/Administrator/fupanxitong/WaveformTheory-Clean/脚本/fetch_realtime.py"
```

**BTC/ETH缠论分析：**
```
python "脚本/chan_analysis.py"          # BTC
python "脚本/chan_analysis.py" ETHUSDT  # ETH
```

**关键发现：** curl不通但Python requests可以通，因为Python用的是不同的网络栈。

已创建专属skill: `realtime-price`，当用户提到这五个品种时触发。已调整为Python requests为主方案。

**胜率与盈亏比要求：** 用户要求涉及这五个品种的预测或操作建议，**必须附带胜率(%)、盈亏比(R:R)、期望值(EV)**。EV为负的方案标注"不推荐"，不做模糊推荐。
