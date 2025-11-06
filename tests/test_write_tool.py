#!/usr/bin/env python3
"""
Test Write tool calling (simulating Claude Code behavior)
"""
import requests
import json

PROXY_URL = "http://localhost:5555"

def test_write_file_request():
    """Simulate Claude Code requesting to write a file"""
    print("=" * 60)
    print("Test 1: Initial request with Write tool available")
    print("=" * 60)

    payload = {
        "model": "claude-sonnet-4-5-20250929",
        "messages": [
            {
                "role": "user",
                "content": "Create a file called test.txt with the content 'Hello World'"
            }
        ],
        "tools": [
            {
                "name": "Write",
                "description": "Write content to a file",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "The absolute path to the file"
                        },
                        "content": {
                            "type": "string",
                            "description": "The content to write"
                        }
                    },
                    "required": ["file_path", "content"]
                }
            }
        ],
        "max_tokens": 2048,
        "stream": False
    }

    try:
        response = requests.post(
            f"{PROXY_URL}/v1/messages",
            json=payload,
            headers={"Content-Type": "application/json"}
        )

        print(f"\nStatus: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"\nResponse:")
            print(json.dumps(data, indent=2, ensure_ascii=False))

            # Check for tool use
            content = data.get("content", [])
            tool_uses = [c for c in content if c.get("type") == "tool_use"]

            if tool_uses:
                print(f"\n✓ Model wants to use tool!")
                for tool_use in tool_uses:
                    print(f"  Tool: {tool_use.get('name')}")
                    print(f"  ID: {tool_use.get('id')}")
                    print(f"  Input: {json.dumps(tool_use.get('input'), indent=2)}")

                # Simulate sending tool result back
                test_tool_result(data)
                return True
            else:
                print("\n✗ No tool use in response")
                return False
        else:
            print(f"Error: {response.text}")
            return False

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_tool_result(previous_response):
    """Test sending tool result back"""
    print("\n" + "=" * 60)
    print("Test 2: Sending tool result back")
    print("=" * 60)

    # Extract tool use from previous response
    tool_uses = [c for c in previous_response.get("content", []) if c.get("type") == "tool_use"]

    if not tool_uses:
        print("No tool uses found")
        return False

    tool_use = tool_uses[0]

    payload = {
        "model": "claude-sonnet-4-5-20250929",
        "messages": [
            {
                "role": "user",
                "content": "Create a file called test.txt with the content 'Hello World'"
            },
            {
                "role": "assistant",
                "content": previous_response.get("content", [])
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_use.get("id"),
                        "content": "File written successfully"
                    }
                ]
            }
        ],
        "tools": [
            {
                "name": "Write",
                "description": "Write content to a file",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "file_path": {"type": "string"},
                        "content": {"type": "string"}
                    },
                    "required": ["file_path", "content"]
                }
            }
        ],
        "max_tokens": 2048,
        "stream": False
    }

    try:
        response = requests.post(
            f"{PROXY_URL}/v1/messages",
            json=payload,
            headers={"Content-Type": "application/json"}
        )

        print(f"\nStatus: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"\nResponse:")
            content = data.get("content", [])
            for item in content:
                if item.get("type") == "text":
                    print(f"Assistant: {item.get('text')}")

            print("\n✓ Tool result processed successfully!")
            return True
        else:
            print(f"Error: {response.text}")
            return False

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    test_write_file_request()
