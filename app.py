from flask import Flask, request, jsonify, render_template_string
from fetcher import fetch_stock_data, compute_moving_averages, detect_crossovers, check_alert
import json

app = Flask(__name__)

# In-memory alert registry
alerts = {}  # ticker -> threshold

DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Stock Monitor</title>
    <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
    <style>
        body { font-family: Arial, sans-serif; margin: 0; background: #0d1117; color: #c9d1d9; }
        .header { background: #161b22; padding: 16px 30px; border-bottom: 1px solid #30363d; }
        h1 { color: #58a6ff; margin: 0; }
        .container { padding: 20px 30px; }
        .controls { display: flex; gap: 10px; margin: 20px 0; flex-wrap: wrap; }
        input, select, button { padding: 9px 14px; border-radius: 6px; border: 1px solid #30363d; background: #21262d; color: #c9d1d9; font-size: 14px; }
        button { background: #238636; border-color: #2ea043; cursor: pointer; }
        button:hover { background: #2ea043; }
        .card { background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 16px; margin: 12px 0; }
        .signal-buy { color: #3fb950; font-weight: bold; }
        .signal-sell { color: #f85149; font-weight: bold; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 8px 12px; text-align: left; border-bottom: 1px solid #30363d; font-size: 13px; }
        th { color: #8b949e; }
        #chart { width: 100%; height: 450px; }
    </style>
</head>
<body>
    <div class="header"><h1>📈 Stock Monitor</h1></div>
    <div class="container">
        <div class="controls">
            <input type="text" id="ticker" placeholder="Ticker (e.g. AAPL, RELIANCE.NS)" value="AAPL" />
            <select id="period">
                <option value="1mo">1 Month</option>
                <option value="3mo" selected>3 Months</option>
                <option value="6mo">6 Months</option>
                <option value="1y">1 Year</option>
            </select>
            <button onclick="loadStock()">Load</button>
        </div>
        <div class="card">
            <div id="chart"></div>
        </div>
        <div class="card">
            <h3>📊 MA Crossover Signals</h3>
            <div id="signals"></div>
        </div>
        <div class="card">
            <h3>🔔 Price Alert</h3>
            <input type="number" id="alertThreshold" placeholder="Alert threshold price" step="0.01"/>
            <button onclick="setAlert()">Set Alert</button>
            <button onclick="checkAlertStatus()">Check Now</button>
            <div id="alertResult" style="margin-top:10px"></div>
        </div>
    </div>
    <script>
        let currentTicker = 'AAPL';

        async function loadStock() {
            currentTicker = document.getElementById('ticker').value.toUpperCase();
            const period = document.getElementById('period').value;

            const res = await fetch(`/api/stock/${currentTicker}?period=${period}`);
            const data = await res.json();
            if (data.error) { alert(data.error); return; }

            // Plot candlestick + MAs
            const dates = data.dates;
            const candlestick = {
                x: dates, open: data.open, high: data.high, low: data.low, close: data.close,
                type: 'candlestick', name: currentTicker
            };
            const ma20 = { x: dates, y: data.ma20, type: 'scatter', name: 'MA20', line: {color: '#f0a500'} };
            const ma50 = { x: dates, y: data.ma50, type: 'scatter', name: 'MA50', line: {color: '#58a6ff'} };

            Plotly.newPlot('chart', [candlestick, ma20, ma50], {
                paper_bgcolor: '#161b22', plot_bgcolor: '#0d1117',
                font: {color: '#c9d1d9'}, xaxis: {gridcolor: '#30363d'},
                yaxis: {gridcolor: '#30363d'}, title: `${currentTicker} Price Chart`
            });

            // Show signals
            const sigDiv = document.getElementById('signals');
            if (!data.signals.length) {
                sigDiv.innerHTML = '<p style="color:#8b949e">No crossover signals in this period.</p>';
            } else {
                sigDiv.innerHTML = '<table><tr><th>Date</th><th>Signal</th><th>Price</th><th>MA20</th><th>MA50</th></tr>' +
                    data.signals.map(s => `<tr>
                        <td>${s.date}</td>
                        <td class="${s.type.includes('BUY') ? 'signal-buy' : 'signal-sell'}">${s.type}</td>
                        <td>$${s.price}</td><td>$${s.ma_short}</td><td>$${s.ma_long}</td>
                    </tr>`).join('') + '</table>';
            }
        }

        async function setAlert() {
            const threshold = document.getElementById('alertThreshold').value;
            await fetch(`/api/alert/${currentTicker}`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({threshold: parseFloat(threshold)})
            });
            document.getElementById('alertResult').textContent = `Alert set at $${threshold} for ${currentTicker}`;
        }

        async function checkAlertStatus() {
            const res = await fetch(`/api/alert/${currentTicker}/check`);
            const data = await res.json();
            const div = document.getElementById('alertResult');
            div.innerHTML = `Current: <b>$${data.current_price}</b> | Threshold: $${data.threshold} | 
                <span style="color:${data.alert_triggered?'#3fb950':'#f85149'}">${data.alert_triggered ? '🔔 ALERT TRIGGERED!' : '⏳ Not yet'}</span>`;
        }

        loadStock();
    </script>
</body>
</html>
"""

@app.route('/')
def home():
    return render_template_string(DASHBOARD_HTML)

@app.route('/api/stock/<ticker>')
def get_stock(ticker):
    period = request.args.get('period', '3mo')
    try:
        df = fetch_stock_data(ticker, period)
        df = compute_moving_averages(df)
        signals = detect_crossovers(df)

        return jsonify({
            'ticker': ticker,
            'dates': [d.strftime('%Y-%m-%d') for d in df.index],
            'open': df['Open'].tolist(),
            'high': df['High'].tolist(),
            'low': df['Low'].tolist(),
            'close': df['Close'].tolist(),
            'volume': df['Volume'].tolist(),
            'ma20': df['MA20'].tolist(),
            'ma50': df['MA50'].tolist(),
            'signals': signals
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/alert/<ticker>', methods=['POST'])
def set_alert(ticker):
    data = request.get_json()
    alerts[ticker] = data.get('threshold', 0)
    return jsonify({'message': f'Alert set for {ticker} at {alerts[ticker]}'}), 201

@app.route('/api/alert/<ticker>/check')
def check_alert_status(ticker):
    if ticker not in alerts:
        return jsonify({'error': 'No alert set for this ticker'}), 404
    return jsonify(check_alert(ticker, alerts[ticker]))

@app.route('/api/alerts')
def list_alerts():
    return jsonify(alerts)

if __name__ == '__main__':
    app.run(debug=True)
