import json
import threading
from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn
import pika
import requests

app = FastAPI()

# RabbitMQ connection parameters
RABBITMQ_HOST = "rabbitmq"


class DataRequest(BaseModel):
    customer_id: str
    request_type: str


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "ocr_service"}


@app.post("/data-request")
def process_data_request(request: DataRequest):
    """REST endpoint to process data extraction requests"""
    print(f"OCR Service: Processing data request for customer {request.customer_id}")
    
    # Simulate OCR processing
    extracted_data = {
        "customer_id": request.customer_id,
        "document_verified": True,
        "extracted_info": {"income": 50000, "employment": "verified"}
    }
    
    # Forward to the requesting service
    if request.request_type == "commercial":
        # Send back to commercial service via RabbitMQ
        return {"status": "processed", "data": extracted_data}
    elif request.request_type == "risk":
        # Send to risk management service
        try:
            response = requests.post(
                "http://risk_management_service:8003/ocr-data",
                json=extracted_data
            )
            return {"status": "forwarded_to_risk"}
        except Exception as e:
            return {"status": "error", "message": str(e)}
    
    return {"status": "processed", "data": extracted_data}


def rabbitmq_consumer():
    """Background thread to consume RabbitMQ messages"""
    try:
        with pika.BlockingConnection(pika.ConnectionParameters(RABBITMQ_HOST)) as connection:
            channel = connection.channel()

            def receive_commercial_service_request(ch, method, properties, body):
                data = {"from": "ocr_service", "to": "commercial_service", "msg": "Forward data"}
                
                body = json.loads(body)
                
                print(
                    f"{data['from']}: {body['msg']} received. Requesting data from DFS"
                )
                print(
                    f"{data['from']}: {data['msg']} -> {data['to']}"
                )

                data_json = json.dumps(data)

                channel.basic_publish(
                    exchange="", routing_key="topic5", body=data_json
                )

            def receive_risk_management_service_request(ch, method, properties, body):
                data = {"from": "ocr_service", "to": "risk_management_service", "msg": "Forward data"}
            
                body = json.loads(body)
                
                print(
                    f"{data['from']}: {body['msg']} received. Requesting data from DFS"
                )
                print(
                    f"{data['from']}: {data['msg']} -> {data['to']}"
                )

                data_json = json.dumps(data)

                channel.basic_publish(
                    exchange="", routing_key="topic7", body=data_json
                )
                        

            channel.basic_consume(
                queue="topic4", on_message_callback=receive_commercial_service_request, auto_ack=True
            )
            channel.basic_consume(
                queue="topic6", on_message_callback=receive_risk_management_service_request, auto_ack=True
            )

            print("OCR Service: Waiting for RabbitMQ messages...")
            channel.start_consuming()
    except Exception as e:
        print(f"RabbitMQ connection error: {e}")


if __name__ == "__main__":
    # Start RabbitMQ consumer in background thread
    consumer_thread = threading.Thread(target=rabbitmq_consumer, daemon=True)
    consumer_thread.start()
    
    # Start FastAPI server
    uvicorn.run(app, host="0.0.0.0", port=8002)
