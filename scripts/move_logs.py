#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
移动日志文件到logs目录
"""
import os
import shutil

# 需要移动的文件列表
files_to_move = [
    'proxy_debug.log',
    'tool_calls.log',
    'requests_all.txt',
    'requests_tool_calls.txt',
    'requests_grouped.txt'
]

log_dir = 'logs'

# 确保logs目录存在
if not os.path.exists(log_dir):
    os.makedirs(log_dir)
    print(f"[OK] 创建目录: {log_dir}")

# 移动文件
for filename in files_to_move:
    if os.path.exists(filename):
        dest = os.path.join(log_dir, filename)
        shutil.move(filename, dest)
        print(f"[OK] 移动: {filename} -> {dest}")
    else:
        print(f"[SKIP] 文件不存在: {filename}")

print("\n[OK] 完成!")
