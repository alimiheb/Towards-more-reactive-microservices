"""
Real-time Microservices Flow Dashboard
Visualizes message flow between services
"""
from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import asyncio
import pika
import json
import threading
from datetime import datetime
from collections import deque

app = FastAPI()

# Store recent messages
message_history = deque(maxlen=50)
active_connections = []

# HTML Dashboard
HTML_DASHBOARD = """
<!DOCTYPE html>
<html>
<head>
    <title>Banking Microservices Dashboard</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #333;
            padding: 20px;
        }
        .container {
            max-width: 1400px;
            margin: 0 auto;
        }
        h1 {
            color: white;
            text-align: center;
            margin-bottom: 30px;
            font-size: 2.5em;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .service-card {
            background: white;
            border-radius: 15px;
            padding: 20px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.3);
            transition: transform 0.3s;
        }
        .service-card:hover {
            transform: translateY(-5px);
        }
        .service-card h2 {
            color: #667eea;
            margin-bottom: 15px;
            font-size: 1.3em;
        }
        .status {
            display: inline-block;
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 0.9em;
            font-weight: bold;
        }
        .status.active {
            background: #10b981;
            color: white;
        }
        .status.inactive {
            background: #ef4444;
            color: white;
        }
        .flow-container {
            background: white;
            border-radius: 15px;
            padding: 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.3);
            margin-bottom: 20px;
        }
        .flow-container h2 {
            color: #667eea;
            margin-bottom: 20px;
            font-size: 1.5em;
        }
        .message-flow {
            max-height: 600px;
            overflow-y: auto;
            padding: 10px;
        }
        .message-item {
            display: flex;
            align-items: center;
            padding: 15px;
            margin-bottom: 10px;
            border-radius: 10px;
            background: #f3f4f6;
            border-left: 4px solid #667eea;
            animation: slideIn 0.3s ease-out;
        }
        @keyframes slideIn {
            from {
                opacity: 0;
                transform: translateX(-20px);
            }
            to {
                opacity: 1;
                transform: translateX(0);
            }
        }
        .message-item .time {
            color: #6b7280;
            font-size: 0.85em;
            margin-right: 15px;
            min-width: 80px;
        }
        .message-item .from {
            background: #3b82f6;
            color: white;
            padding: 5px 12px;
            border-radius: 15px;
            font-size: 0.85em;
            margin-right: 10px;
        }
        .message-item .arrow {
            color: #667eea;
            margin: 0 10px;
            font-weight: bold;
        }
        .message-item .to {
            background: #8b5cf6;
            color: white;
            padding: 5px 12px;
            border-radius: 15px;
            font-size: 0.85em;
            margin-right: 15px;
        }
        .message-item .msg {
            color: #374151;
            flex: 1;
        }
        .stats {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 15px;
            margin-top: 20px;
        }
        .stat-box {
            background: #f3f4f6;
            padding: 15px;
            border-radius: 10px;
            text-align: center;
        }
        .stat-box .number {
            font-size: 2em;
            font-weight: bold;
            color: #667eea;
        }
        .stat-box .label {
            color: #6b7280;
            font-size: 0.9em;
            margin-top: 5px;
        }
        .clear-btn {
            background: #ef4444;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 8px;
            cursor: pointer;
            font-size: 1em;
            margin-top: 15px;
        }
        .clear-btn:hover {
            background: #dc2626;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🏦 Banking Microservices Dashboard</h1>
        
        <div class="grid">
            <div class="service-card">
                <h2>🚪 API Gateway</h2>
                <span class="status active" id="gateway-status">Active</span>
                <p style="margin-top: 10px; color: #6b7280;">Port: 80</p>
            </div>
            <div class="service-card">
                <h2>💼 Commercial Service</h2>
                <span class="status active" id="commercial-status">Active</span>
                <p style="margin-top: 10px; color: #6b7280;">Port: 8001</p>
            </div>
            <div class="service-card">
                <h2>📄 OCR Service</h2>
                <span class="status active" id="ocr-status">Active</span>
                <p style="margin-top: 10px; color: #6b7280;">Port: 8002</p>
            </div>
            <div class="service-card">
                <h2>⚖️ Risk Management</h2>
                <span class="status active" id="risk-status">Active</span>
                <p style="margin-top: 10px; color: #6b7280;">Port: 8003</p>
            </div>
        </div>

        <div class="flow-container">
            <h2>📊 Message Flow</h2>
            <div class="stats">
                <div class="stat-box">
                    <div class="number" id="total-messages">0</div>
                    <div class="label">Total Messages</div>
                </div>
                <div class="stat-box">
                    <div class="number" id="active-services">4</div>
                    <div class="label">Active Services</div>
                </div>
                <div class="stat-box">
                    <div class="number" id="last-activity">-</div>
                    <div class="label">Last Activity</div>
                </div>
            </div>
            <button class="clear-btn" onclick="clearMessages()">Clear Messages</button>
            <div class="message-flow" id="message-flow">
                <p style="text-align: center; color: #6b7280; padding: 20px;">
                    Waiting for messages... Send a credit request to see the flow!
                </p>
            </div>
        </div>
    </div>

    <script>
        let ws;
        let messageCount = 0;

        function connect() {
            ws = new WebSocket(`ws://${window.location.host}/ws`);
            
            ws.onopen = () => {
                console.log('WebSocket connected');
            };
            
            ws.onmessage = (event) => {
                const data = JSON.parse(event.data);
                addMessage(data);
            };
            
            ws.onclose = () => {
                console.log('WebSocket disconnected, reconnecting...');
                setTimeout(connect, 2000);
            };
        }

        function addMessage(data) {
            const flow = document.getElementById('message-flow');
            
            // Remove placeholder
            if (messageCount === 0) {
                flow.innerHTML = '';
            }
            
            messageCount++;
            document.getElementById('total-messages').textContent = messageCount;
            
            const now = new Date();
            const timeStr = now.toLocaleTimeString();
            document.getElementById('last-activity').textContent = timeStr;
            
            const messageDiv = document.createElement('div');
            messageDiv.className = 'message-item';
            messageDiv.innerHTML = `
                <span class="time">${timeStr}</span>
                <span class="from">${data.from}</span>
                <span class="arrow">→</span>
                <span class="to">${data.to}</span>
                <span class="msg">${data.msg}</span>
            `;
            
            flow.insertBefore(messageDiv, flow.firstChild);
            
            // Keep only last 50 messages
            while (flow.children.length > 50) {
                flow.removeChild(flow.lastChild);
            }
        }

        function clearMessages() {
            document.getElementById('message-flow').innerHTML = `
                <p style="text-align: center; color: #6b7280; padding: 20px;">
                    Messages cleared. Send a credit request to see the flow!
                </p>
            `;
            messageCount = 0;
            document.getElementById('total-messages').textContent = '0';
        }

        // Connect on load
        connect();
    </script>
</body>
</html>
"""

@app.get("/")
async def get():
    """Serve the dashboard HTML"""
    return HTMLResponse(HTML_DASHBOARD)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await websocket.accept()
    active_connections.append(websocket)
    
    # Send existing message history
    for msg in message_history:
        await websocket.send_text(json.dumps(msg))
    
    try:
        while True:
            await asyncio.sleep(1)
    except:
        active_connections.remove(websocket)

def rabbitmq_listener():
    """Listen to all RabbitMQ queues and broadcast to dashboard"""
    try:
        connection = pika.BlockingConnection(pika.ConnectionParameters("rabbitmq"))
        channel = connection.channel()
        
        def callback(ch, method, properties, body):
            try:
                data = json.loads(body)
                data['timestamp'] = datetime.now().isoformat()
                message_history.append(data)
                
                # Broadcast to all WebSocket connections
                for ws in active_connections[:]:
                    try:
                        asyncio.run(ws.send_text(json.dumps(data)))
                    except:
                        active_connections.remove(ws)
            except Exception as e:
                print(f"Error processing message: {e}")
        
        # Listen to all topics
        for i in range(1, 8):
            try:
                channel.queue_declare(queue=f"topic{i}", passive=True)
                channel.basic_consume(
                    queue=f"topic{i}",
                    on_message_callback=callback,
                    auto_ack=True
                )
            except:
                pass
        
        print("Dashboard: Listening to RabbitMQ queues...")
        channel.start_consuming()
    except Exception as e:
        print(f"RabbitMQ listener error: {e}")

if __name__ == "__main__":
    import uvicorn
    
    # Start RabbitMQ listener in background
    listener_thread = threading.Thread(target=rabbitmq_listener, daemon=True)
    listener_thread.start()
    
    print("🎨 Starting Dashboard on http://localhost:8090")
    uvicorn.run(app, host="0.0.0.0", port=8090)