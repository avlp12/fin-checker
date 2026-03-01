#!/usr/bin/env python3
"""
Fin-Checker 웹 인터페이스 (Flask)
http://localhost:5050
"""

from flask import Flask, render_template_string, request, jsonify
from fin_checker import fetch_stock, resolve_code, convert_fx, fetch_rates, STOCK_MAP

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Fin-Checker</title>
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  background: #0d1117; color: #e6edf3;
  min-height: 100vh;
}
.container { max-width: 800px; margin: 0 auto; padding: 20px; }
h1 { text-align: center; margin: 30px 0 10px; font-size: 2em; }
.subtitle { text-align: center; color: #8b949e; margin-bottom: 30px; }

.tabs {
  display: flex; gap: 10px; margin-bottom: 20px;
  border-bottom: 1px solid #30363d;
}
.tab {
  padding: 10px 20px; cursor: pointer;
  border: none; background: none; color: #8b949e;
  font-size: 1em; border-bottom: 2px solid transparent;
}
.tab.active { color: #58a6ff; border-bottom-color: #58a6ff; }

.section { display: none; }
.section.active { display: block; }

.search-box {
  display: flex; gap: 10px; margin-bottom: 20px;
}
input, select {
  padding: 10px 14px; border: 1px solid #30363d;
  background: #161b22; color: #e6edf3; border-radius: 6px;
  font-size: 1em;
}
input:focus { border-color: #58a6ff; outline: none; }
input.wide { flex: 1; }
button {
  padding: 10px 20px; background: #238636; color: white;
  border: none; border-radius: 6px; cursor: pointer; font-size: 1em;
}
button:hover { background: #2ea043; }

.result-card {
  background: #161b22; border: 1px solid #30363d;
  border-radius: 8px; padding: 20px; margin-top: 20px;
}
.result-card h2 { color: #58a6ff; margin-bottom: 15px; }
.row { display: flex; justify-content: space-between; padding: 8px 0;
  border-bottom: 1px solid #21262d; }
.row:last-child { border: none; }
.label { color: #8b949e; }
.value { color: #e6edf3; font-weight: 600; }

.fx-result {
  text-align: center; font-size: 1.8em; padding: 30px;
  color: #3fb950;
}
.fx-from { color: #58a6ff; }

.rate-table { width: 100%; border-collapse: collapse; }
.rate-table th { text-align: left; color: #8b949e; padding: 10px;
  border-bottom: 1px solid #30363d; }
.rate-table td { padding: 10px; border-bottom: 1px solid #21262d; }

.quick-list {
  display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 15px;
}
.quick-btn {
  padding: 4px 10px; background: #21262d; border: 1px solid #30363d;
  border-radius: 12px; cursor: pointer; color: #8b949e; font-size: 0.85em;
}
.quick-btn:hover { background: #30363d; color: #e6edf3; }

.loading { color: #8b949e; text-align: center; padding: 20px; }
</style>
</head>
<body>
<div class="container">
  <h1>📊 Fin-Checker</h1>
  <p class="subtitle">한국 기업 밸류 확인 + 환율 변환기</p>

  <div class="tabs">
    <button class="tab active" onclick="switchTab('stock')">🏢 종목 조회</button>
    <button class="tab" onclick="switchTab('fx')">💱 환율 변환</button>
    <button class="tab" onclick="switchTab('rates')">📋 환율표</button>
  </div>

  <!-- 종목 조회 -->
  <div id="stock-section" class="section active">
    <div class="quick-list">
      {% for name, code in stocks %}
      <span class="quick-btn" onclick="searchStock('{{code}}')">{{name}}</span>
      {% endfor %}
    </div>
    <div class="search-box">
      <input class="wide" id="stock-input" placeholder="종목코드 (예: 005930) 또는 이름 (예: 삼성전자)"
        onkeydown="if(event.key==='Enter')searchStock()">
      <button onclick="searchStock()">조회</button>
    </div>
    <div id="stock-result"></div>
  </div>

  <!-- 환율 변환 -->
  <div id="fx-section" class="section">
    <div class="search-box">
      <input id="fx-amount" type="number" value="1000000" style="width:150px">
      <select id="fx-from">
        <option value="KRW" selected>KRW 원</option>
        <option value="USD">USD 달러</option>
        <option value="JPY">JPY 엔</option>
        <option value="CNY">CNY 위안</option>
        <option value="EUR">EUR 유로</option>
      </select>
      <span style="color:#8b949e;padding:10px">→</span>
      <select id="fx-to">
        <option value="USD" selected>USD 달러</option>
        <option value="KRW">KRW 원</option>
        <option value="JPY">JPY 엔</option>
        <option value="CNY">CNY 위안</option>
        <option value="EUR">EUR 유로</option>
      </select>
      <button onclick="convertFx()">변환</button>
    </div>
    <div id="fx-result"></div>
  </div>

  <!-- 환율표 -->
  <div id="rates-section" class="section">
    <div id="rates-result"><p class="loading">로딩 중...</p></div>
  </div>
</div>

<script>
function switchTab(tab) {
  document.querySelectorAll('.tab').forEach((t,i) => t.classList.remove('active'));
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  document.getElementById(tab+'-section').classList.add('active');
  event.target.classList.add('active');
  if (tab === 'rates') loadRates();
}

async function searchStock(code) {
  const q = code || document.getElementById('stock-input').value.trim();
  if (!q) return;
  document.getElementById('stock-result').innerHTML = '<p class="loading">조회 중...</p>';
  const r = await fetch('/api/stock?q=' + encodeURIComponent(q));
  const d = await r.json();
  if (d.error) {
    document.getElementById('stock-result').innerHTML = '<p class="loading">'+d.error+'</p>';
    return;
  }
  let html = '<div class="result-card"><h2>'+d.name+' ('+d.code+')</h2>';
  const fields = [
    ['현재가', d.price], ['전일대비', d.change],
    ['시가총액', d.market_cap], ['PER', d.per], ['PBR', d.pbr],
    ['배당수익률', d.dividend], ['52주 최고', d.high_52w],
    ['52주 최저', d.low_52w], ['외국인 비율', d.foreign_ratio]
  ];
  fields.forEach(([l,v]) => {
    if (v) html += '<div class="row"><span class="label">'+l+'</span><span class="value">'+v+'</span></div>';
  });
  html += '</div>';
  document.getElementById('stock-result').innerHTML = html;
}

async function convertFx() {
  const amt = document.getElementById('fx-amount').value;
  const from = document.getElementById('fx-from').value;
  const to = document.getElementById('fx-to').value;
  document.getElementById('fx-result').innerHTML = '<p class="loading">변환 중...</p>';
  const r = await fetch('/api/fx?amount='+amt+'&from='+from+'&to='+to);
  const d = await r.json();
  document.getElementById('fx-result').innerHTML =
    '<div class="result-card"><div class="fx-result">' +
    '<span class="fx-from">' + Number(d.amount).toLocaleString('ko-KR', {maximumFractionDigits:2}) + ' ' + d.from + '</span>' +
    ' → ' + Number(d.result).toLocaleString('ko-KR', {maximumFractionDigits:2}) + ' ' + d.to +
    '</div></div>';
}

async function loadRates() {
  const r = await fetch('/api/rates');
  const d = await r.json();
  let html = '<table class="rate-table"><tr><th>통화</th><th>1 외화 = ? KRW</th></tr>';
  for (const [cur, rate] of Object.entries(d)) {
    const krw = (1/rate).toFixed(2);
    html += '<tr><td>'+cur+'</td><td>'+Number(krw).toLocaleString('ko-KR')+'원</td></tr>';
  }
  html += '</table>';
  document.getElementById('rates-result').innerHTML = '<div class="result-card">'+html+'</div>';
}
</script>
</body>
</html>
"""

@app.route("/")
def index():
    stocks = list(STOCK_MAP.items())[:15]  # 퀵 버튼용 상위 15개
    return render_template_string(HTML, stocks=stocks)

@app.route("/api/stock")
def api_stock():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify({"error": "종목코드 또는 이름을 입력하세요"})
    try:
        code = resolve_code(q)
        data = fetch_stock(code)
        return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route("/api/fx")
def api_fx():
    amount = float(request.args.get("amount", 0))
    from_cur = request.args.get("from", "KRW")
    to_cur = request.args.get("to", "USD")
    try:
        result = convert_fx(amount, from_cur, to_cur)
        return jsonify({
            "amount": amount, "from": from_cur.upper(),
            "to": to_cur.upper(), "result": round(result, 2)
        })
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route("/api/rates")
def api_rates():
    try:
        rates = fetch_rates("KRW")
        filtered = {c: rates.get(c) for c in ["USD", "JPY", "CNY", "EUR"] if rates.get(c)}
        return jsonify(filtered)
    except Exception as e:
        return jsonify({"error": str(e)})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5050, debug=True)
