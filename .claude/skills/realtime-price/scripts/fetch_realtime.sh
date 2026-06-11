#!/bin/bash
# 批量获取四品种实时价格
# 用法: bash scripts/fetch_realtime.sh [btc] [gold] [silver] [oil]
# 参数: 需要查的品种，不传则全查

set -e

fetch_btc() {
  local result
  result=$(curl -s --max-time 10 "https://api.gateio.ws/api/v4/spot/tickers?currency_pair=BTC_USDT" 2>/dev/null)
  if [ $? -eq 0 ] && echo "$result" | grep -q "last"; then
    echo "BTC|$(echo "$result" | grep -o '"last":"[^"]*"' | head -1 | cut -d'"' -f4)|Gate.io API"
  else
    echo "BTC|FAIL|"
  fi
}

fetch_gold() {
  local result
  result=$(curl -s --max-time 10 "https://api.gold-api.com/price/XAU" 2>/dev/null)
  if [ $? -eq 0 ] && echo "$result" | grep -q "price"; then
    echo "XAUUSD|$(echo "$result" | grep -o '"price":[0-9.]*' | cut -d: -f2)|Gold-API"
  else
    echo "XAUUSD|FAIL|"
  fi
}

fetch_btc
fetch_gold
