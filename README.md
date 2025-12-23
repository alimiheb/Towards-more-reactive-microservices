# Towards More Reactive Microservices

Welcome to our Software Architecture Lab repository. This project showcases a **loan management system** based on microservices architecture with both REST APIs and asynchronous messaging.

## Overview

This project demonstrates modern microservices patterns including:
- **API Gateway** - Single entry point for all client requests (nginx)
- **REST API** endpoints for synchronous communication
- **RabbitMQ** message queues for asynchronous event-driven workflows
- **Docker containerization** for easy deployment
- **Service orchestration** with Docker Compose

### Services Architecture

1. **API Gateway** (Port 80) - Single entry point, routes requests to appropriate services
2. **Banking App** - Client application that initiates loan requests
3. **Commercial Service** (Port 8001) - Handles commercial analysis and coordinates the loan process
4. **OCR Service** (Port 8002) - Simulates document processing and data extraction
5. **Risk Management Service** (Port 8003) - Performs risk assessment and credit approval

## Technologies Used

- **Nginx** - API Gateway and reverse proxy
- **Python 3.12** - Backend services
- **FastAPI** - REST API framework
- **RabbitMQ** - Message broker for asynchronous communication
- **Docker & Docker Compose** - Containerization and orchestration
- **Pika** - RabbitMQ client library

## Requirements

### Option 1: Using Docker (Recommended)
- Docker Desktop installed and running
- Docker Compose

### Option 2: Local Development
- Python 3.12+
- RabbitMQ installed and running locally

## Quick Start with Docker

**Run everything with one command:**

```bash
docker-compose up --build
```

This will:
1. Start RabbitMQ with management UI
2. Build and start all microservices
3. Run the banking app to send a test credit request

**Access Services:**
- **Dashboard**: http://localhost:9000 (Real-time message flow visualization)
- **API Gateway**: http://localhost (main entry point)
- RabbitMQ Management UI: http://localhost/rabbitmq (guest/guest)
- Commercial Service API: http://localhost/api/commercial/health
- OCR Service API: http://localhost/api/ocr/health
- Risk Management Service API: http://localhost/api/risk/health

**Direct Service Access** (bypassing gateway):
- Commercial Service: http://localhost:8001/health
- OCR Service: http://localhost:8002/health
- Risk Management Service: http://localhost:8003/health

**View Logs:**
```bash
docker-compose logs -f
```

**Stop Services:**
```bash
docker-compose down
```

## Local Development Setup

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Start RabbitMQ** (ensure it's running on localhost:5672)

3. **Run services in separate terminals:**
```bash
# Terminal 1 - Commercial Service
python commercial_service.py

# Terminal 2 - OCR Service
python ocr_service.py

# Terminal 3 - Risk Management Service
python risk_management_service.py

# Terminal 4 - Banking App (sends request)
python banking_app.py
```

## API Endpoints

### Via API Gateway (Recommended)

**Gateway Root:**
- `GET http://localhost/` - Gateway info and available endpoints
- `GET http://localhost/health` - Gateway health check

### Commercial Service
- `GET http://localhost/api/commercial/health` - Health check
- `POST http://localhost/api/commercial/credit-request` - Initiate credit request
  ```json
  {
    "customer_id": "CUST-12345",
    "amount": 50000.00,
    "purpose": "Business expansion"
  }
  ```

### OCR Service
- `GET http://localhost/api/ocr/health` - Health check
- `POST http://localhost/api/ocr/data-request` - Process document extraction
  ```json
  {
    "customer_id": "CUST-12345",
    "request_type": "commercial"
  }
  ```

### Risk Management Service
- `GET http://localhost/api/risk/health` - Health check
- `POST http://localhost/api/risk/ocr-data` - Perform risk assessment
  ```json
  {
    "customer_id": "CUST-12345",
    "document_verified": true,
    "extracted_info": {"income": 50000, "employment": "verified"}
  }
  ```

## Testing the APIs

**Using curl (via API Gateway):**
```bash
# Check gateway status
curl http://localhost/

# Check service health
curl http://localhost/api/commercial/health

# Submit credit request
curl -X POST http://localhost/api/commercial/credit-request \
  -H "Content-Type: application/json" \
  -d '{"customer_id": "CUST-001", "amount": 25000, "purpose": "Home renovation"}'
```

**Using Python:**
```python
import requests

# Via API Gateway
response = requests.post("http://localhost/api/commercial/credit-request", 
    json={"customer_id": "CUST-001", "amount": 25000, "purpose": "Home renovation"})
print(response.json())
```

## Architecture Benefits

### API Gateway Pattern
- **Single Entry Point** - All client requests go through one endpoint
- **Routing** - Intelligent request routing to backend services
- **Centralized Logging** - Track all requests in one place
- **Security** - Add authentication/authorization at gateway level
- **Load Balancing** - Distribute traffic across service instances

### Microservices Communication
- **Synchronous** - REST APIs for request/response patterns
- **Asynchronous** - RabbitMQ for event-driven workflows
- **Decoupling** - Services can evolve independently
