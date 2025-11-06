#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从日志中提取并保存所有的请求和响应数据
"""
import re
import json
from datetime import datetime

def extract_requests_from_log(log_file):
    """从日志文件中提取所有请求和响应"""
    with open(log_file, 'r', encoding='utf-8') as f:
        content = f.read()

    requests = []

    # 提取所有请求体
    request_pattern = r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}).*?Request body: ({.*?})\n'
    for match in re.finditer(request_pattern, content, re.DOTALL):
        timestamp = match.group(1)
        try:
            request_body = json.loads(match.group(2))
            requests.append({
                'timestamp': timestamp,
                'type': 'request',
                'data': request_body
            })
        except json.JSONDecodeError:
            pass

    # 提取所有 OpenAI 请求
    openai_request_pattern = r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}).*?OpenAI request: ({.*?})\n'
    for match in re.finditer(openai_request_pattern, content, re.DOTALL):
        timestamp = match.group(1)
        try:
            openai_request = json.loads(match.group(2))
            requests.append({
                'timestamp': timestamp,
                'type': 'openai_request',
                'data': openai_request
            })
        except json.JSONDecodeError:
            pass

    # 提取所有后端响应
    backend_response_pattern = r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}).*?Backend response: ({.*?})\n'
    for match in re.finditer(backend_response_pattern, content, re.DOTALL):
        timestamp = match.group(1)
        try:
            backend_response = json.loads(match.group(2))
            requests.append({
                'timestamp': timestamp,
                'type': 'backend_response',
                'data': backend_response
            })
        except json.JSONDecodeError:
            pass

    # 提取所有发送给客户端的响应
    client_response_pattern = r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}).*?\[RESPONSE\] Sending Anthropic response to client:.*?Response: ({.*?})\n'
    for match in re.finditer(client_response_pattern, content, re.DOTALL):
        timestamp = match.group(1)
        try:
            client_response = json.loads(match.group(2))
            requests.append({
                'timestamp': timestamp,
                'type': 'client_response',
                'data': client_response
            })
        except json.JSONDecodeError:
            pass

    return sorted(requests, key=lambda x: x['timestamp'])

def save_requests(requests, output_file):
    """保存请求数据到文件"""
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("请求和响应数据汇总\n")
        f.write(f"提取时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"总计条目: {len(requests)}\n")
        f.write("=" * 80 + "\n\n")

        for i, req in enumerate(requests, 1):
            f.write(f"\n{'=' * 80}\n")
            f.write(f"条目 {i} - {req['type'].upper()}\n")
            f.write(f"时间: {req['timestamp']}\n")
            f.write(f"{'-' * 80}\n")
            f.write(json.dumps(req['data'], indent=2, ensure_ascii=False))
            f.write("\n")

def save_tool_calls_only(requests, output_file):
    """只保存包含工具调用的请求和响应"""
    tool_call_requests = []

    for req in requests:
        data = req['data']

        # 检查是否包含工具调用
        has_tool = False

        if req['type'] == 'request' and data.get('tools'):
            has_tool = True

        if req['type'] == 'backend_response':
            choices = data.get('choices', [])
            if choices:
                message = choices[0].get('message', {})
                if message.get('tool_calls'):
                    has_tool = True

        if req['type'] == 'client_response':
            content = data.get('content', [])
            for item in content:
                if item.get('type') == 'tool_use':
                    has_tool = True
                    break

        if has_tool:
            tool_call_requests.append(req)

    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("工具调用相关的请求和响应\n")
        f.write(f"提取时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"总计条目: {len(tool_call_requests)}\n")
        f.write("=" * 80 + "\n\n")

        for i, req in enumerate(tool_call_requests, 1):
            f.write(f"\n{'=' * 80}\n")
            f.write(f"条目 {i} - {req['type'].upper()}\n")
            f.write(f"时间: {req['timestamp']}\n")
            f.write(f"{'-' * 80}\n")
            f.write(json.dumps(req['data'], indent=2, ensure_ascii=False))
            f.write("\n")

def save_grouped_by_conversation(requests, output_file):
    """按对话分组保存"""
    conversations = []
    current_conv = []

    for req in requests:
        if req['type'] == 'request':
            if current_conv:
                conversations.append(current_conv)
            current_conv = [req]
        else:
            current_conv.append(req)

    if current_conv:
        conversations.append(current_conv)

    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("按对话分组的请求和响应\n")
        f.write(f"提取时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"总计对话: {len(conversations)}\n")
        f.write("=" * 80 + "\n\n")

        for conv_num, conv in enumerate(conversations, 1):
            f.write(f"\n{'#' * 80}\n")
            f.write(f"对话 {conv_num}\n")
            f.write(f"{'#' * 80}\n\n")

            for i, req in enumerate(conv, 1):
                f.write(f"\n{'=' * 80}\n")
                f.write(f"步骤 {i} - {req['type'].upper()}\n")
                f.write(f"时间: {req['timestamp']}\n")
                f.write(f"{'-' * 80}\n")
                f.write(json.dumps(req['data'], indent=2, ensure_ascii=False))
                f.write("\n")

if __name__ == "__main__":
    import sys
    import io
    import os

    # 设置输出编码为 UTF-8
    if sys.stdout.encoding != 'utf-8':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    # 使用logs目录
    log_dir = "logs"
    log_file = os.path.join(log_dir, "proxy_debug.log")

    print("正在从日志文件中提取数据...")
    print(f"日志文件: {log_file}\n")

    try:
        requests = extract_requests_from_log(log_file)
        print(f"[OK] 成功提取 {len(requests)} 条记录\n")

        # 保存所有请求到logs目录
        output_all = os.path.join(log_dir, "requests_all.txt")
        save_requests(requests, output_all)
        print(f"[OK] 已保存所有请求到: {output_all}")

        # 只保存工具调用相关的
        output_tools = os.path.join(log_dir, "requests_tool_calls.txt")
        save_tool_calls_only(requests, output_tools)
        print(f"[OK] 已保存工具调用请求到: {output_tools}")

        # 按对话分组保存
        output_grouped = os.path.join(log_dir, "requests_grouped.txt")
        save_grouped_by_conversation(requests, output_grouped)
        print(f"[OK] 已保存分组请求到: {output_grouped}")

        print("\n" + "=" * 80)
        print("统计信息:")
        print("=" * 80)

        type_counts = {}
        for req in requests:
            req_type = req['type']
            type_counts[req_type] = type_counts.get(req_type, 0) + 1

        for req_type, count in sorted(type_counts.items()):
            print(f"  {req_type}: {count} 条")

        print("\n提取完成!")

    except FileNotFoundError:
        print(f"[ERROR] 错误: 找不到日志文件 {log_file}")
    except Exception as e:
        print(f"[ERROR] 发生错误: {str(e)}")
        import traceback
        traceback.print_exc()
