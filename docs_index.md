# 文档索引

## 📚 主要文档

### 快速入门
- **[快速开始指南 (QUICKSTART.md)](QUICKSTART.md)** - 5分钟快速上手
  - 安装依赖
  - 配置后端
  - 启动服务
  - 测试验证

### 完整文档
- **[README.md](README.md)** - 完整项目文档
  - 功能特性
  - 详细配置说明
  - API 端点
  - 故障排除
  - 模型映射

### 问题分析
- **[PROBLEM_ANALYSIS.md](PROBLEM_ANALYSIS.md)** - 工具调用问题分析
  - 问题描述
  - 根本原因
  - 解决方案
  - 日志证据

### 项目状态
- **[PROJECT_STATUS.md](PROJECT_STATUS.md)** - 项目状态总结
  - 已完成工作
  - 待处理事项
  - 技术改进点
  - 参考资料

## 🗂️ 项目结构

```
jq-ccr/
├── 📄 文档
│   ├── README.md               # 完整文档
│   ├── QUICKSTART.md           # 快速开始
│   ├── PROBLEM_ANALYSIS.md     # 问题分析
│   ├── PROJECT_STATUS.md       # 项目状态
│   └── docs_index.md           # 本文档
│
├── 🔧 核心文件
│   ├── anthropic_proxy.py      # 主代理服务器
│   ├── .env                    # 环境配置
│   └── .env.example            # 配置示例
│
├── 📊 日志文件 (logs/)
│   ├── proxy_debug.log         # 完整调试日志
│   ├── tool_calls.log          # 工具调用日志
│   ├── requests_all.txt        # 所有请求记录
│   ├── requests_tool_calls.txt # 工具调用记录
│   └── requests_grouped.txt    # 分组记录
│
├── 🧪 测试文件 (tests/)
│   ├── test_proxy.py           # 基础功能测试
│   ├── test_tools.py           # 工具调用测试
│   ├── test_backend_tools.py   # 后端工具测试
│   ├── test_write_tool.py      # Write工具测试
│   ├── test_with_logs.py       # 日志测试
│   ├── test_streaming_fix.py   # 流式修复测试
│   └── debug_tool_format.py    # 格式调试
│
└── 🛠️ 工具脚本 (scripts/)
    ├── save_requests.py        # 日志提取
    ├── cleanup.py              # 文件清理
    ├── move_logs.py            # 日志移动
    └── organize_files.py       # 文件整理
```

## 🎯 快速导航

### 我想...

#### 快速上手
→ 阅读 [QUICKSTART.md](QUICKSTART.md)

#### 配置不同的后端
→ 查看 [QUICKSTART.md#步骤-2-配置后端](QUICKSTART.md#步骤-2-配置后端)

#### 解决工具调用问题
→ 阅读 [PROBLEM_ANALYSIS.md](PROBLEM_ANALYSIS.md)

#### 查看完整配置选项
→ 查看 [README.md#配置选项](README.md#配置选项)

#### 查看日志和调试
→ 查看 [QUICKSTART.md#高级配置](QUICKSTART.md#高级配置)

#### 了解项目改进
→ 阅读 [PROJECT_STATUS.md](PROJECT_STATUS.md)

#### 运行测试
→ 查看 [README.md#测试](README.md#测试)

#### 提取请求数据
→ 运行 `python scripts/save_requests.py`

## 📖 按主题浏览

### 安装与配置
- [安装依赖](QUICKSTART.md#步骤-1-安装依赖-1分钟)
- [配置 OpenAI 后端](QUICKSTART.md#选项-a-使用-openai-兼容-api)
- [配置 Ollama 后端](QUICKSTART.md#选项-b-使用-ollama-本地模型)
- [配置 Claude Code](QUICKSTART.md#步骤-4-配置-claude-code-1分钟)

### 功能说明
- [功能特性](README.md#功能特性)
- [API 端点](README.md#api端点)
- [工具调用支持](README.md#重要说明工具调用支持)
- [模型映射](README.md#模型映射)

### 问题诊断
- [常见问题](QUICKSTART.md#常见问题)
- [故障排除](README.md#故障排除)
- [工具调用问题](PROBLEM_ANALYSIS.md)
- [日志分析](PROJECT_STATUS.md#2-增强的日志系统-)

### 开发与测试
- [项目结构](README.md#项目结构)
- [测试文档](README.md#测试)
- [工具脚本](README.md#工具脚本)
- [技术参考](PROJECT_STATUS.md#技术参考)

## 🔍 关键概念

### 协议转换
代理服务器负责在 Anthropic 和 OpenAI 协议之间进行转换:

```
Claude Code (Anthropic) → Proxy → Backend (OpenAI)
                        ←        ←
```

详见: [README.md#架构](README.md#架构)

### 流式响应
支持两种流式模式:
- **真实流式**: 直接转发后端的 SSE 流
- **模拟流式**: 获取完整响应后模拟流式输出

详见: [QUICKSTART.md#q-响应很慢或卡住](QUICKSTART.md#q-响应很慢或卡住)

### 工具调用
将 Anthropic 的 `tool_use` 转换为 OpenAI 的 `function calling`:

```json
// Anthropic format
{
  "type": "tool_use",
  "id": "...",
  "name": "Write",
  "input": {...}
}

// OpenAI format
{
  "type": "function",
  "id": "...",
  "function": {
    "name": "Write",
    "arguments": "{...}"
  }
}
```

详见: [PROBLEM_ANALYSIS.md](PROBLEM_ANALYSIS.md)

## 💡 提示

- 🆕 新用户? 从 [QUICKSTART.md](QUICKSTART.md) 开始
- 🔧 遇到问题? 查看 [README.md#故障排除](README.md#故障排除)
- 📊 需要调试? 启用 DEBUG 日志并查看 `logs/` 目录
- 🧪 测试功能? 运行 `tests/` 目录下的测试脚本

## 📝 文档维护

- **最后更新**: 2025-11-06
- **版本**: 1.0
- **主要贡献**: 修复工具调用参数传递问题,完善日志系统

---

**返回**: [README.md](README.md) | **快速开始**: [QUICKSTART.md](QUICKSTART.md)
