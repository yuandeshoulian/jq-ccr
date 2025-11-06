#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
清理根目录的临时文件和旧日志
"""
import os
import glob

def cleanup_root():
    """清理根目录的临时文件"""

    # 需要删除的文件模式
    patterns_to_delete = [
        '*.log',           # 日志文件
        'requests_*.txt',  # 请求记录文件
        'text.txt',        # 测试文件
        'test_*.txt',      # 测试生成的文本文件
    ]

    deleted = []
    skipped = []

    for pattern in patterns_to_delete:
        files = glob.glob(pattern)
        for f in files:
            try:
                # 检查文件是否被占用
                if os.path.exists(f):
                    os.remove(f)
                    deleted.append(f)
                    print(f"[OK] 删除: {f}")
            except PermissionError:
                skipped.append(f)
                print(f"[SKIP] 文件被占用: {f}")
            except Exception as e:
                skipped.append(f)
                print(f"[ERROR] 删除失败 {f}: {e}")

    print("\n" + "=" * 60)
    print(f"清理完成:")
    print(f"  - 已删除: {len(deleted)} 个文件")
    print(f"  - 跳过: {len(skipped)} 个文件")

    if skipped:
        print(f"\n被占用的文件:")
        for f in skipped:
            print(f"  - {f}")
        print(f"\n提示: 请停止相关进程后再次运行此脚本")

if __name__ == "__main__":
    print("清理根目录的临时文件和旧日志...")
    print("=" * 60)
    cleanup_root()
