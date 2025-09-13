#!/usr/bin/env python3
# -*- coding: utf-8 -*-

try:
    import dotenv
    print(f"python-dotenv已安装，版本: {dotenv.__version__}")
except ImportError as e:
    print(f"python-dotenv未安装: {e}")
    
# 检查是否在requirements.txt中
try:
    with open('requirements.txt', 'r') as f:
        content = f.read()
        if 'python-dotenv' in content:
            print("python-dotenv在requirements.txt中存在")
        else:
            print("python-dotenv在requirements.txt中不存在")
except FileNotFoundError:
    print("requirements.txt文件不存在")