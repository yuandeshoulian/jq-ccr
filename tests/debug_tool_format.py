#!/usr/bin/env python3
"""
调试工具调用格式转换
用于检查从后端到前端的数据格式转换是否正确
"""
import json

# 模拟从后端OpenAI API收到的响应
openai_response = {
    "id": "chatcmpl-123",
    "choices": [{
        "message": {
            "role": "assistant",
            "content": "我需要创建文件",
            "tool_calls": [{
                "id": "call_123",
                "type": "function",
                "function": {
                    "name": "Write",
                    "arguments": '{"file_path": "test.txt", "content": "Hello World"}'
                }
            }]
        },
        "finish_reason": "tool_calls"
    }],
    "usage": {
        "prompt_tokens": 100,
        "completion_tokens": 50
    }
}

print("=" * 60)
print("OpenAI格式(后端返回):")
print("=" * 60)
print(json.dumps(openai_response, indent=2, ensure_ascii=False))
print()

# 模拟 convert_openai_to_anthropic_response 函数的转换
choice = openai_response.get("choices", [{}])[0]
message = choice.get("message", {})

content = []

# Add text content if present
text_content = message.get("content")
if text_content:
    content.append({
        "type": "text",
        "text": text_content
    })

# Add tool calls if present
tool_calls = message.get("tool_calls", [])
for tool_call in tool_calls:
    function = tool_call.get("function", {})
    try:
        arguments = json.loads(function.get("arguments", "{}"))
        print("✓ 成功解析 arguments:")
        print(f"  arguments 字符串: {function.get('arguments')}")
        print(f"  解析后的对象: {arguments}")
        print(f"  对象类型: {type(arguments)}")
    except json.JSONDecodeError as e:
        print(f"✗ 解析 arguments 失败: {e}")
        arguments = {}

    tool_use_block = {
        "type": "tool_use",
        "id": tool_call.get("id", f"toolu_123"),
        "name": function.get("name"),
        "input": arguments
    }
    content.append(tool_use_block)
    print(f"  tool_use block: {json.dumps(tool_use_block, indent=2, ensure_ascii=False)}")

print()
print("=" * 60)
print("Anthropic格式(前端应该收到):")
print("=" * 60)

anthropic_response = {
    "id": "msg_123",
    "type": "message",
    "role": "assistant",
    "content": content,
    "model": "claude-3-5-sonnet-20241022",
    "stop_reason": "tool_use",
    "stop_sequence": None,
    "usage": {
        "input_tokens": 100,
        "output_tokens": 50
    }
}

print(json.dumps(anthropic_response, indent=2, ensure_ascii=False))
print()

# 验证 tool_use 中的 input 字段
print("=" * 60)
print("验证 tool_use 格式:")
print("=" * 60)
for item in content:
    if item.get("type") == "tool_use":
        print(f"✓ 找到 tool_use:")
        print(f"  - id: {item.get('id')}")
        print(f"  - name: {item.get('name')}")
        print(f"  - input: {item.get('input')}")
        print(f"  - input 类型: {type(item.get('input'))}")

        if isinstance(item.get('input'), dict):
            print("  ✓ input 是字典对象 (正确)")
            print(f"  - file_path: {item.get('input', {}).get('file_path')}")
            print(f"  - content: {item.get('input', {}).get('content')}")
        else:
            print("  ✗ input 不是字典对象 (错误!)")
