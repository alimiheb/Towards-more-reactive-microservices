import json
import threading
from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn
import pika
import requests

app = FastAPI()

# RabbitMQ connection parameters
RABBITMQ_HOST = "rabbitmq"  # Will be "localhost" in dev, "rabbitmq" in Docker


class CreditRequest(BaseModel):
    customer_id: str
    amount: float
    purpose: str


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "commercial_service"}


@app.post("/credit-request")
def process_credit_request(request: CreditRequest):
    """REST endpoint to initiate a credit request"""
    print(f"Commercial Service: Received credit request for customer {request.customer_id}")
    
    # Forward to OCR service via REST
    try:
        response = requests.post(
            "http://ocr_service:8002/data-request",
            json={"customer_id": request.customer_id, "request_type": "commercial"}
        )
        return {"status": "processing", "customer_id": request.customer_id}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def rabbitmq_consumer():
    """Background thread to consume RabbitMQ messages"""
    try:
        with pika.BlockingConnection(pika.ConnectionParameters(RABBITMQ_HOST)) as connection:
            channel = connection.channel()

            def receive_credit_request(ch, method, properties, body):
                data = {"from": "commercial_service", "to": "ocr_service", "msg": "Data request"}
                
                body = json.loads(body)
                print(
                    f"{data['from']}: {body['msg']} received. Requesting data from {data['to']}"
                )

                data_json = json.dumps(data)

                channel.basic_publish(
                    exchange="", routing_key="topic4", body=data_json
                )

            def receive_ocr_data(ch, method, properties, body):
                data = {"from": "commercial_service", "to": "risk_management_service", "msg": "Forward credit request"}
            
                body = json.loads(body)
                print(f"{data['from']}: {body['msg']} Received. Processing...")
                
                print(
                    f"{data['from']}: {data['msg']} -> {data['to']}"
                )

                data_json = json.dumps(data)

                channel.basic_publish(
                    exchange="", routing_key="topic2", body=data_json
                )
                        

            channel.basic_consume(
                queue="topic1", on_message_callback=receive_credit_request, auto_ack=True
            )
            channel.basic_consume(
                queue="topic5", on_message_callback=receive_ocr_data, auto_ack=True
            )

            print("Commercial Service: Waiting for RabbitMQ messages...")
            channel.start_consuming()
    except Exception as e:
        print(f"RabbitMQ connection error: {e}")


if __name__ == "__main__":
    # Start RabbitMQ consumer in background thread
    consumer_thread = threading.Thread(target=rabbitmq_consumer, daemon=True)
    consumer_thread.start()
    
    # Start FastAPI server
    uvicorn.run(app, host="0.0.0.0", port=8001)
