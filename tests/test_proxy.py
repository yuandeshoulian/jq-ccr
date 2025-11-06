#!/usr/bin/env python3
"""
Simple test script for the Anthropic proxy
"""
import requests
import json

# Test configuration
PROXY_URL = "http://localhost:5555"

def test_health():
    """Test health endpoint"""
    print("Testing /health endpoint...")
    try:
        response = requests.get(f"{PROXY_URL}/health")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_models():
    """Test models endpoint"""
    print("\nTesting /v1/models endpoint...")
    try:
        response = requests.get(f"{PROXY_URL}/v1/models")
        print(f"Status: {response.status_code}")
        data = response.json()
        print(f"Available models: {len(data.get('data', []))}")
        for model in data.get('data', [])[:3]:
            print(f"  - {model['id']}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_simple_message():
    """Test simple non-streaming message"""
    print("\nTesting /v1/messages endpoint (non-streaming)...")
    try:
        payload = {
            "model": "claude-3-5-sonnet-20241022",
            "messages": [
                {
                    "role": "user",
                    "content": "Say 'Hello, World!' and nothing else."
                }
            ],
            "max_tokens": 100,
            "stream": False
        }

        response = requests.post(
            f"{PROXY_URL}/v1/messages",
            json=payload,
            headers={"Content-Type": "application/json"}
        )

        print(f"Status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            content = data.get('content', [{}])[0].get('text', '')
            print(f"Response text: {content[:100]}")
            return True
        else:
            print(f"Error: {response.text}")
            return False

    except Exception as e:
        print(f"Error: {e}")
        return False

def test_streaming_message():
    """Test streaming message"""
    print("\nTesting /v1/messages endpoint (streaming)...")
    try:
        payload = {
            "model": "claude-3-5-sonnet-20241022",
            "messages": [
                {
                    "role": "user",
                    "content": "Count from 1 to 5."
                }
            ],
            "max_tokens": 100,
            "stream": True
        }

        response = requests.post(
            f"{PROXY_URL}/v1/messages",
            json=payload,
            headers={"Content-Type": "application/json"},
            stream=True
        )

        print(f"Status: {response.status_code}")

        if response.status_code == 200:
            chunks = 0
            for line in response.iter_lines():
                if line:
                    chunks += 1
                    decoded = line.decode('utf-8')
                    if decoded.startswith('data: '):
                        print(f"Chunk {chunks}: {decoded[:80]}...")
                    if chunks >= 5:  # Just show first 5 chunks
                        print("...")
                        break
            print(f"Received {chunks} chunks")
            return True
        else:
            print(f"Error: {response.text}")
            return False

    except Exception as e:
        print(f"Error: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("Anthropic Proxy Test Suite")
    print("=" * 60)

    results = []

    results.append(("Health Check", test_health()))
    results.append(("Models List", test_models()))
    results.append(("Simple Message", test_simple_message()))
    results.append(("Streaming Message", test_streaming_message()))

    print("\n" + "=" * 60)
    print("Test Results:")
    print("=" * 60)

    for test_name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status} - {test_name}")

    total = len(results)
    passed = sum(1 for _, p in results if p)
    print(f"\nTotal: {passed}/{total} tests passed")
