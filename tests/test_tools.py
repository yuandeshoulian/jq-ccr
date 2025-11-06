#!/usr/bin/env python3
"""
Test tool calling support in the Anthropic proxy
"""
import requests
import json

PROXY_URL = "http://localhost:5555"

def test_tool_calling():
    """Test tool calling with weather example"""
    print("Testing tool calling...")

    payload = {
        "model": "claude-3-5-sonnet-20241022",
        "messages": [
            {
                "role": "user",
                "content": "What's the weather like in San Francisco?"
            }
        ],
        "tools": [
            {
                "name": "get_weather",
                "description": "Get the current weather in a given location",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "location": {
                            "type": "string",
                            "description": "The city and state, e.g. San Francisco, CA"
                        },
                        "unit": {
                            "type": "string",
                            "enum": ["celsius", "fahrenheit"],
                            "description": "The unit of temperature"
                        }
                    },
                    "required": ["location"]
                }
            }
        ],
        "max_tokens": 1024,
        "stream": False
    }

    try:
        response = requests.post(
            f"{PROXY_URL}/v1/messages",
            json=payload,
            headers={"Content-Type": "application/json"}
        )

        print(f"Status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"\nResponse:")
            print(json.dumps(data, indent=2))

            # Check if tool was called
            content = data.get("content", [])
            tool_uses = [c for c in content if c.get("type") == "tool_use"]

            if tool_uses:
                print(f"\n✓ Tool calling works! Found {len(tool_uses)} tool use(s)")
                for tool_use in tool_uses:
                    print(f"  - Tool: {tool_use.get('name')}")
                    print(f"  - Input: {json.dumps(tool_use.get('input'))}")
                return True
            else:
                print("\n✗ No tool calls found in response")
                return False
        else:
            print(f"Error: {response.text}")
            return False

    except Exception as e:
        print(f"Error: {e}")
        return False


def test_tool_result():
    """Test sending tool results back"""
    print("\n\nTesting tool result handling...")

    payload = {
        "model": "claude-3-5-sonnet-20241022",
        "messages": [
            {
                "role": "user",
                "content": "What's the weather like in San Francisco?"
            },
            {
                "role": "assistant",
                "content": [
                    {
                        "type": "text",
                        "text": "Let me check the weather for you."
                    },
                    {
                        "type": "tool_use",
                        "id": "toolu_123",
                        "name": "get_weather",
                        "input": {
                            "location": "San Francisco, CA",
                            "unit": "fahrenheit"
                        }
                    }
                ]
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": "toolu_123",
                        "content": "72°F, sunny with light clouds"
                    }
                ]
            }
        ],
        "tools": [
            {
                "name": "get_weather",
                "description": "Get the current weather in a given location",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "location": {"type": "string"},
                        "unit": {"type": "string"}
                    },
                    "required": ["location"]
                }
            }
        ],
        "max_tokens": 1024,
        "stream": False
    }

    try:
        response = requests.post(
            f"{PROXY_URL}/v1/messages",
            json=payload,
            headers={"Content-Type": "application/json"}
        )

        print(f"Status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"\nResponse:")
            content = data.get("content", [])
            for item in content:
                if item.get("type") == "text":
                    print(f"Text: {item.get('text')}")

            print("\n✓ Tool result handling works!")
            return True
        else:
            print(f"Error: {response.text}")
            return False

    except Exception as e:
        print(f"Error: {e}")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("Tool Calling Test Suite")
    print("=" * 60)

    results = []
    results.append(("Tool Calling", test_tool_calling()))
    results.append(("Tool Result Handling", test_tool_result()))

    print("\n" + "=" * 60)
    print("Test Results:")
    print("=" * 60)

    for test_name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status} - {test_name}")

    total = len(results)
    passed = sum(1 for _, p in results if p)
    print(f"\nTotal: {passed}/{total} tests passed")
