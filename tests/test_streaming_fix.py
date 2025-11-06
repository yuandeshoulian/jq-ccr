#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试流式响应中的工具调用修复
"""
import requests
import json
import time

PROXY_URL = "http://localhost:5555"

def test_streaming_tool_use():
    """测试流式响应中的工具调用"""
    print("=" * 60)
    print("测试流式响应中的工具调用")
    print("=" * 60)

    payload = {
        "model": "claude-3-5-sonnet-20241022",
        "messages": [
            {
                "role": "user",
                "content": "请创建一个名为test_stream.txt的文件，内容是'Hello Streaming World'"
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
        "max_tokens": 1024,
        "stream": True  # 使用流式响应
    }

    try:
        print("发送流式请求...")
        response = requests.post(
            f"{PROXY_URL}/v1/messages",
            json=payload,
            headers={"Content-Type": "application/json"},
            stream=True,
            timeout=30
        )

        print(f"\n状态码: {response.status_code}\n")

        if response.status_code == 200:
            print("接收流式响应:")
            print("-" * 60)

            tool_use_found = False
            tool_use_id = None
            tool_use_name = None
            tool_input_json = ""

            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    print(line_str)

                    # 解析 SSE 格式
                    if line_str.startswith('data: '):
                        data_str = line_str[6:]
                        if data_str and data_str != '[DONE]':
                            try:
                                data = json.loads(data_str)

                                # 检查 content_block_start 中的 tool_use
                                if data.get('type') == 'content_block_start':
                                    content_block = data.get('content_block', {})
                                    if content_block.get('type') == 'tool_use':
                                        tool_use_found = True
                                        tool_use_id = content_block.get('id')
                                        tool_use_name = content_block.get('name')
                                        print(f"\n  ✓ 找到 tool_use:")
                                        print(f"    - ID: {tool_use_id}")
                                        print(f"    - Name: {tool_use_name}")
                                        print(f"    - Input in start: {content_block.get('input', '(not present)')}")

                                # 检查 input_json_delta
                                if data.get('type') == 'content_block_delta':
                                    delta = data.get('delta', {})
                                    if delta.get('type') == 'input_json_delta':
                                        partial_json = delta.get('partial_json', '')
                                        tool_input_json += partial_json
                                        print(f"\n  ✓ 收到 input_json_delta:")
                                        print(f"    - Partial JSON: {partial_json}")

                            except json.JSONDecodeError:
                                pass

            print("\n" + "-" * 60)
            print("\n结果:")
            if tool_use_found:
                print("✓ 找到 tool_use 块")
                print(f"  - ID: {tool_use_id}")
                print(f"  - Name: {tool_use_name}")
                if tool_input_json:
                    print(f"  - Input JSON (accumulated): {tool_input_json}")
                    try:
                        input_obj = json.loads(tool_input_json)
                        print(f"  - Input (parsed): {json.dumps(input_obj, indent=4, ensure_ascii=False)}")
                        print("  ✓ Input JSON 解析成功!")
                        return True
                    except json.JSONDecodeError as e:
                        print(f"  ✗ Input JSON 解析失败: {e}")
                        return False
                else:
                    print("  ✗ 没有收到 input_json_delta")
                    return False
            else:
                print("✗ 没有找到 tool_use")
                return False
        else:
            print(f"\n✗ 请求失败: {response.text}")
            return False

    except Exception as e:
        print(f"\n✗ 发生错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_streaming_tool_use()

    print("\n" + "=" * 60)
    if success:
        print("✓ 测试通过 - 流式工具调用格式正确")
    else:
        print("✗ 测试失败")
    print("=" * 60)
