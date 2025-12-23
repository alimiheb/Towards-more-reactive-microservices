import json
import pika
import requests
import time

RABBITMQ_HOST = "rabbitmq"  # Will be "localhost" in dev, "rabbitmq" in Docker
COMMERCIAL_SERVICE_URL = "http://commercial_service:8001"


def setup_queues():
    """Create necessary RabbitMQ queues"""
    try:
        with pika.BlockingConnection(
            pika.ConnectionParameters(host=RABBITMQ_HOST)
        ) as connection:
            channel = connection.channel()
            
            # Creates the necessary queues needed for the other services to work 
            for i in range(7):
                channel.queue_declare(queue=f"topic{i+1}")
            
            print("✓ RabbitMQ queues created successfully")
    except Exception as e:
        print(f"Error setting up queues: {e}")


def send_credit_request_via_rest():
    """Send credit request via REST API"""
    credit_request = {
        "customer_id": "CUST-12345",
        "amount": 50000.00,
        "purpose": "Business expansion"
    }
    
    try:
        print(f"\n🏦 Banking App: Sending credit request via REST API")
        print(f"   Customer: {credit_request['customer_id']}")
        print(f"   Amount: ${credit_request['amount']}")
        print(f"   Purpose: {credit_request['purpose']}\n")
        
        response = requests.post(
            f"{COMMERCIAL_SERVICE_URL}/credit-request",
            json=credit_request,
            timeout=5
        )
        
        if response.status_code == 200:
            print(f"✓ Response: {response.json()}")
        else:
            print(f"✗ Error: {response.status_code}")
            
    except requests.exceptions.ConnectionError:
        print("✗ Could not connect to Commercial Service. Is it running?")
    except Exception as e:
        print(f"✗ Error: {e}")


def send_credit_request_via_rabbitmq():
    """Send credit request via RabbitMQ (legacy method)"""
    try:
        with pika.BlockingConnection(
            pika.ConnectionParameters(host=RABBITMQ_HOST)
        ) as connection:
            channel = connection.channel()
            
            data = {
                "from": "banking_app",
                "to": "commercial_service",
                "msg": "Credit request",
            }

            data_json = json.dumps(data)

            channel.basic_publish(exchange="", routing_key="topic1", body=data_json)
            print(f"{data['from']}: {data['msg']} -> {data['to']}")
    except Exception as e:
        print(f"Error sending via RabbitMQ: {e}")


def main():
    print("=" * 60)
    print("🚀 Banking Microservices Application")
    print("=" * 60)
    
    # Setup RabbitMQ queues
    setup_queues()
    
    # Wait a bit for services to be ready
    time.sleep(2)
    
    # Send credit request via REST API
    send_credit_request_via_rest()
    
    # Optionally also send via RabbitMQ
    # send_credit_request_via_rabbitmq()


if __name__ == "__main__":
    main()
