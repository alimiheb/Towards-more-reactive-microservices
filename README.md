# Reactive Loan-Processing Microservices

A loan-approval workflow split into independently deployable Python services that talk to each other both **synchronously (REST)** and **asynchronously (RabbitMQ)**, fronted by an **nginx API gateway** and observable through a **live WebSocket dashboard**. The whole system starts with one `docker compose up`.

Built as a software-architecture project to compare request/response and event-driven communication in the same system.

## What it does

A banking client submits a credit request. The request travels through three domain services — commercial analysis, document extraction (OCR) and risk management — until a credit decision is produced. Every message that crosses the broker is mirrored to a dashboard so the flow can be watched in real time.

## Architecture

```mermaid
flowchart LR
    Client[Banking app] -->|HTTP| GW[nginx API gateway :80]
    GW -->|/api/commercial| CS[Commercial service :8001]
    GW -->|/api/ocr| OCR[OCR service :8002]
    GW -->|/api/risk| RS[Risk management :8003]
    CS -- REST --> OCR
    OCR -- REST --> RS
    CS <-->|queues| MQ[(RabbitMQ)]
    OCR <-->|queues| MQ
    RS <-->|queues| MQ
    MQ --> DB[Flow dashboard :9000<br/>FastAPI + WebSocket]
```

| Component | Responsibility | Tech |
|---|---|---|
| API gateway | Single entry point, path-based routing, proxied RabbitMQ admin UI | nginx |
| Commercial service | Receives credit requests, orchestrates the workflow | FastAPI, pika |
| OCR service | Document data extraction (simulated) | FastAPI, pika |
| Risk management | Scores the request and approves/denies credit (simulated scoring) | FastAPI, pika |
| Flow dashboard | Consumes broker traffic and streams it to the browser | FastAPI, WebSocket |
| Message broker | Asynchronous, decoupled communication | RabbitMQ 3.12 |

## Engineering decisions

- **Two communication styles side by side.** Each service exposes a REST API *and* runs a RabbitMQ consumer in a background thread, so the same workflow can be driven synchronously or as an event chain — useful for comparing coupling, latency and failure behaviour.
- **Gateway as the only public surface.** Clients only know `http://localhost/api/...`; services are addressed by Docker DNS names on a private network, so they can be moved or scaled without client changes.
- **Health-gated startup.** RabbitMQ has a `rabbitmq-diagnostics ping` health check and dependent containers wait for it (`condition: service_healthy`), avoiding the classic "consumer starts before the broker" race.
- **Observability first.** The dashboard taps the message flow so the asynchronous path — normally invisible — can be inspected while the system runs.
- **One container per service.** Separate Dockerfiles keep images small and let each service be rebuilt and redeployed independently.

## Run it

```bash
docker compose up --build
```

| URL | What |
|---|---|
| http://localhost | Gateway info |
| http://localhost:9000 | Live message-flow dashboard |
| http://localhost/rabbitmq | RabbitMQ management UI (guest/guest, local only) |
| http://localhost/api/{commercial,ocr,risk}/health | Service health checks |

Submit a request through the gateway:

```bash
curl -X POST http://localhost/api/commercial/credit-request \
  -H "Content-Type: application/json" \
  -d '{"customer_id": "CUST-001", "amount": 25000, "purpose": "Home renovation"}'
```

Smoke-test the whole system (gateway, health of every service, end-to-end request):

```bash
python test_system.py
```

<details>
<summary>Run without Docker</summary>

Requires Python 3.12+ and a local RabbitMQ on `localhost:5672` (set `RABBITMQ_HOST` in the services to `localhost`).

```bash
pip install -r requirements.txt
python commercial_service.py      # terminal 1
python ocr_service.py             # terminal 2
python risk_management_service.py # terminal 3
python banking_app.py             # terminal 4 – declares queues and sends a request
```
</details>

## API

| Method | Path (via gateway) | Body |
|---|---|---|
| `POST` | `/api/commercial/credit-request` | `{customer_id, amount, purpose}` |
| `POST` | `/api/ocr/data-request` | `{customer_id, request_type}` |
| `POST` | `/api/risk/ocr-data` | `{customer_id, document_verified, extracted_info}` |
| `GET` | `/api/*/health` | – |

## Scope and limitations

This is an architecture study, not a production lending system: OCR extraction and risk scoring return fixed simulated values, queues use auto-ack, and credentials are local defaults. Natural next steps are durable queues with manual acks and dead-lettering, idempotent consumers, correlation IDs across REST and AMQP hops, and replacing the simulated scoring with a real model.

## Stack

Python 3.12 · FastAPI · Pydantic · RabbitMQ (pika) · nginx · Docker · Docker Compose · WebSocket
