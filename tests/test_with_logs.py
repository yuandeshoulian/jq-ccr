#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试工具调用并查看详细日志
"""
import requests
import json
import time
import os

PROXY_URL = "http://localhost:5555"

def clear_logs():
    """清空日志文件"""
    for log_file in ['proxy_debug.log', 'tool_calls.log']:
        if os.path.exists(log_file):
            os.remove(log_file)
            print(f"已清空 {log_file}")

def test_write_tool():
    """测试 Write 工具调用"""
    print("=" * 60)
    print("测试 Write 工具调用")
    print("=" * 60)

    payload = {
        "model": "claude-3-5-sonnet-20241022",
        "messages": [
            {
                "role": "user",
                "content": "请创建一个名为test.txt的文件，内容是'Hello World'"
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
        "stream": False
    }

    try:
        print("发送请求...")
        response = requests.post(
            f"{PROXY_URL}/v1/messages",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=30
        )

        print(f"\n状态码: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"\n收到的响应:")
            print(json.dumps(data, indent=2, ensure_ascii=False))

            # 检查 tool_use
            content = data.get("content", [])
            tool_uses = [c for c in content if c.get("type") == "tool_use"]

            if tool_uses:
                print(f"\n✓ 找到 {len(tool_uses)} 个工具调用:")
                for i, tool_use in enumerate(tool_uses):
                    print(f"\n  工具 {i+1}:")
                    print(f"    - ID: {tool_use.get('id')}")
                    print(f"    - Name: {tool_use.get('name')}")
                    print(f"    - Input: {tool_use.get('input')}")
                    print(f"    - Input 类型: {type(tool_use.get('input'))}")

                    # 验证 input 是否为字典
                    if isinstance(tool_use.get('input'), dict):
                        print("    ✓ input 是字典对象")
                        print(f"    - file_path: {tool_use.get('input', {}).get('file_path')}")
                        print(f"    - content: {tool_use.get('input', {}).get('content')}")
                    else:
                        print("    ✗ input 不是字典对象!")
                return True
            else:
                print("\n✗ 没有找到工具调用")
                return False
        else:
            print(f"\n✗ 请求失败: {response.text}")
            return False

    except Exception as e:
        print(f"\n✗ 发生错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def print_logs():
    """打印日志文件内容"""
    print("\n" + "=" * 60)
    print("tool_calls.log 内容:")
    print("=" * 60)

    if os.path.exists('tool_calls.log'):
        with open('tool_calls.log', 'r', encoding='utf-8') as f:
            content = f.read()
            if content:
                print(content)
            else:
                print("(空)")
    else:
        print("(文件不存在)")

if __name__ == "__main__":
    # 清空旧日志
    clear_logs()
    print()

    # 等待一下确保日志文件被创建
    time.sleep(0.5)

    # 运行测试
    success = test_write_tool()

    # 等待日志写入
    time.sleep(0.5)

    # 打印日志
    print_logs()

    print("\n" + "=" * 60)
    if success:
        print("✓ 测试通过")
    else:
        print("✗ 测试失败")
    print("=" * 60)
    print("\n请检查以下日志文件获取详细信息:")
    print("  - proxy_debug.log  (完整调试日志)")
    print("  - tool_calls.log   (工具调用专用日志)")
