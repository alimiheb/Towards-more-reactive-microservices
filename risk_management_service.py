import json
import threading
from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn
import pika

app = FastAPI()

# RabbitMQ connection parameters
RABBITMQ_HOST = "rabbitmq"


class OCRData(BaseModel):
    customer_id: str
    document_verified: bool
    extracted_info: dict


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "risk_management_service"}


@app.post("/ocr-data")
def process_ocr_data(data: OCRData):
    """REST endpoint to receive OCR data and perform risk assessment"""
    print(f"Risk Management: Processing data for customer {data.customer_id}")
    
    # Simulate risk assessment
    risk_score = 85  # Mock score
    approved = risk_score > 70
    
    result = {
        "customer_id": data.customer_id,
        "risk_score": risk_score,
        "approved": approved,
        "message": "Credit approved!" if approved else "Credit denied"
    }
    
    print(f"Risk Management Service: {result['message']} (Score: {risk_score})")
    
    return result


def rabbitmq_consumer():
    """Background thread to consume RabbitMQ messages"""
    try:
        with pika.BlockingConnection(pika.ConnectionParameters(RABBITMQ_HOST)) as connection:
            channel = connection.channel()

            def receive_commercial_service_request(ch, method, properties, body):
                data = {"from": "risk_management_service", "to": "ocr_service", "msg": "Data request"}
                
                body = json.loads(body)
                print(
                    f"{data['from']}: {body['msg']} received. Requesting data from {data['to']}"
                )

                data_json = json.dumps(data)

                channel.basic_publish(
                    exchange="", routing_key="topic6", body=data_json
                )

            def receive_ocr_data(ch, method, properties, body):
                data = {"from": "risk_management_service", "to": "credit_service", "msg": "Credit approved!"}
            
                body = json.loads(body)
                print(f"{data['from']}: {body['msg']} Received. Processing...")
                
                print(
                    f"{data['from']}: {data['msg']} -> {data['to']}"
                )       

            channel.basic_consume(
                queue="topic2", on_message_callback=receive_commercial_service_request, auto_ack=True
            )
            channel.basic_consume(
                queue="topic7", on_message_callback=receive_ocr_data, auto_ack=True
            )

            print("Risk Management Service: Waiting for RabbitMQ messages...")
            channel.start_consuming()
    except Exception as e:
        print(f"RabbitMQ connection error: {e}")


if __name__ == "__main__":
    # Start RabbitMQ consumer in background thread
    consumer_thread = threading.Thread(target=rabbitmq_consumer, daemon=True)
    consumer_thread.start()
    
    # Start FastAPI server
    uvicorn.run(app, host="0.0.0.0", port=8003)
