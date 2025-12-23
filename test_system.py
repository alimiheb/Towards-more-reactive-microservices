"""
Test script to verify the microservices are working
"""
import requests
import time

API_GATEWAY = "http://localhost"

def test_gateway():
    """Test if API Gateway is accessible"""
    print("🔍 Testing API Gateway...")
    try:
        response = requests.get(f"{API_GATEWAY}/")
        if response.status_code == 200:
            print("✅ API Gateway is running")
            print(f"   Response: {response.json()}")
            return True
        else:
            print(f"❌ API Gateway returned status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Cannot connect to API Gateway: {e}")
        return False


def test_service_health(service_name, path):
    """Test if a service health endpoint is accessible"""
    print(f"🔍 Testing {service_name}...")
    try:
        response = requests.get(f"{API_GATEWAY}{path}")
        if response.status_code == 200:
            print(f"✅ {service_name} is healthy")
            print(f"   Response: {response.json()}")
            return True
        else:
            print(f"❌ {service_name} returned status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Cannot connect to {service_name}: {e}")
        return False


def test_credit_request():
    """Test the full credit request workflow"""
    print("\n🏦 Testing Credit Request Workflow...")
    
    credit_request = {
        "customer_id": "TEST-001",
        "amount": 10000.00,
        "purpose": "Test loan"
    }
    
    try:
        response = requests.post(
            f"{API_GATEWAY}/api/commercial/credit-request",
            json=credit_request,
            timeout=10
        )
        
        if response.status_code == 200:
            print("✅ Credit request submitted successfully")
            print(f"   Response: {response.json()}")
            return True
        else:
            print(f"❌ Credit request failed with status {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error submitting credit request: {e}")
        return False


def main():
    print("=" * 60)
    print("🚀 Banking Microservices System Test")
    print("=" * 60)
    print()
    
    # Test API Gateway
    if not test_gateway():
        print("\n❌ Tests failed - API Gateway not accessible")
        return
    
    print()
    
    # Test all services
    services = [
        ("Commercial Service", "/api/commercial/health"),
        ("OCR Service", "/api/ocr/health"),
        ("Risk Management Service", "/api/risk/health")
    ]
    
    all_healthy = True
    for name, path in services:
        if not test_service_health(name, path):
            all_healthy = False
        time.sleep(0.5)
    
    if not all_healthy:
        print("\n⚠️ Some services are not healthy")
    
    print()
    
    # Test credit request workflow
    test_credit_request()
    
    print("\n" + "=" * 60)
    print("✅ All tests completed!")
    print("=" * 60)
    print("\n💡 Check RabbitMQ UI at http://localhost/rabbitmq")
    print("   Username: guest")
    print("   Password: guest")


if __name__ == "__main__":
    main()
