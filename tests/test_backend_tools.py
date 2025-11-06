#!/usr/bin/env python3
"""
直接测试后端API的工具调用支持
"""
import requests
import json

# 从.env读取配置
BACKEND_URL = "https://apis.iflow.cn/v1"
API_KEY = "sk-08269af3f3bbb54d7388230fcf9cf240"
MODEL = "qwen3-max"

def test_backend_tool_calling():
    """直接测试后端API的工具调用"""
    print("=" * 60)
    print("直接测试后端API工具调用")
    print("=" * 60)
    print(f"Backend: {BACKEND_URL}")
    print(f"Model: {MODEL}")
    print()

    # 构造OpenAI格式的请求
    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": "创建一个名为test.txt的文件，内容是Hello World"
            }
        ],
        "tools": [
            {
                "type": "function",
                "function": {
                    "name": "Write",
                    "description": "Write content to a file",
                    "parameters": {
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
            }
        ],
        "max_tokens": 2048,
        "temperature": 1.0
    }

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }

    print("发送请求...")
    print(f"Request payload:\n{json.dumps(payload, indent=2, ensure_ascii=False)}\n")

    try:
        response = requests.post(
            f"{BACKEND_URL}/chat/completions",
            json=payload,
            headers=headers,
            timeout=30
        )

        print(f"Response Status: {response.status_code}\n")

        if response.status_code == 200:
            data = response.json()
            print(f"完整响应:\n{json.dumps(data, indent=2, ensure_ascii=False)}\n")

            # 检查是否有工具调用
            choices = data.get("choices", [])
            if choices:
                message = choices[0].get("message", {})
                tool_calls = message.get("tool_calls", [])

                if tool_calls:
                    print("✓ 后端API支持工具调用！")
                    print(f"收到 {len(tool_calls)} 个工具调用:\n")
                    for tc in tool_calls:
                        print(f"  ID: {tc.get('id')}")
                        print(f"  Type: {tc.get('type')}")
                        function = tc.get('function', {})
                        print(f"  Function Name: {function.get('name')}")
                        print(f"  Arguments: {function.get('arguments')}")
                        print()
                    return True
                else:
                    print("✗ 后端没有返回工具调用")
                    print(f"返回的消息内容: {message.get('content')}")
                    return False
        else:
            print(f"✗ 请求失败")
            print(f"错误信息: {response.text}")
            return False

    except Exception as e:
        print(f"✗ 发生错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_backend_tool_calling()
    print("\n" + "=" * 60)
    if success:
        print("结论: 后端API完全支持工具调用")
    else:
        print("结论: 后端API不支持或未正确返回工具调用")
    print("=" * 60)
