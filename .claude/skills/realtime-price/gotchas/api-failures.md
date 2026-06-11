# API故障模式及备选方案

## Gate.io BTC/ETH API（Python requests）

| 故障模式 | 症状 | 备选方案 |
|---------|------|---------|
| 网络超时 | requests抛Timeout异常 | 重试1次，不行走WebSearch |
| 连接被重置 | ConnectionError | 走WebSearch备用 |
| 价格明显异常 | 偏离前日>20% | 用WebSearch交叉验证 |

## Gold-API（黄金XAUUSD / 白银XAGUSD）

| 故障模式 | 症状 | 备选方案 |
|---------|------|---------|
| 请求失败 | HTTP非200 | 用WebSearch搜索最新报价 |
| 免费额度用完 | 返回配额错误 | 切换WebSearch |
| API不可达 | 连接超时 | 走WebSearch备用 |

## 原油 WTI（TradingEconomics页面抓取）

| 故障模式 | 症状 | 备选方案 |
|---------|------|---------|
| 页面结构变化 | 正则匹配不到价格 | 改用WebSearch搜索"WTI原油 最新价格" |
| 页面加载失败 | HTTP非200 | 改用东方财富或金十数据 |
| 价格明显延迟 | 与用户软件差>$1 | 标注"数据有延迟，仅供参考" |

## 通用备用方案

当Python requests全部失败时，统一使用WebSearch搜索各品种最新报价，格式：
- BTC: 搜索"BTCUSDT 最新价格 实时"
- XAUUSD: 搜索"XAUUSD 黄金 最新价格 实时"
- XAGUSD: 搜索"XAGUSD 白银 最新价格 实时"
- WTI: 搜索"WTI原油 CL00Y 最新价格 实时"

WebSearch数据注明来源和时间，标注"非实时，仅供参考"。
