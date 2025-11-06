#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
整理项目文件结构
"""
import os
import shutil
import glob

def organize_files():
    # 创建目录
    dirs = ['logs', 'tests', 'scripts']
    for d in dirs:
        if not os.path.exists(d):
            os.makedirs(d)
            print(f"[OK] 创建目录: {d}")

    # 移动测试文件到tests目录
    test_files = glob.glob('test_*.py') + glob.glob('debug_*.py')
    for f in test_files:
        if os.path.exists(f):
            dest = os.path.join('tests', f)
            try:
                shutil.move(f, dest)
                print(f"[OK] 移动测试文件: {f} -> {dest}")
            except Exception as e:
                print(f"[ERROR] 移动 {f} 失败: {e}")

    # 移动工具脚本到scripts目录
    script_files = ['save_requests.py', 'move_logs.py', 'organize_files.py']
    for f in script_files:
        if f == 'organize_files.py':
            # 当前脚本稍后处理
            continue
        if os.path.exists(f):
            dest = os.path.join('scripts', f)
            try:
                shutil.move(f, dest)
                print(f"[OK] 移动脚本: {f} -> {dest}")
            except Exception as e:
                print(f"[ERROR] 移动 {f} 失败: {e}")

    # 尝试移动日志文件(如果没有被占用)
    log_files = ['proxy_debug.log', 'tool_calls.log', 'requests_all.txt',
                 'requests_tool_calls.txt', 'requests_grouped.txt']
    for f in log_files:
        if os.path.exists(f):
            dest = os.path.join('logs', f)
            try:
                shutil.copy2(f, dest)  # 先复制
                print(f"[OK] 复制日志: {f} -> {dest}")
                print(f"[INFO] 原文件保留,请手动删除: {f}")
            except Exception as e:
                print(f"[SKIP] 日志文件 {f}: {e}")

    print("\n[OK] 文件整理完成!")
    print("\n提示:")
    print("  - 测试文件已移至 tests/ 目录")
    print("  - 工具脚本已移至 scripts/ 目录")
    print("  - 如果日志文件被占用,已创建副本到 logs/ 目录")
    print("  - 请停止代理服务器后手动删除根目录下的旧日志文件")

if __name__ == "__main__":
    organize_files()
