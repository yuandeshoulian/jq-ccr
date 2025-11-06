# 快速开始指南

5分钟内让 Claude Code 使用你自己的 AI 后端!

## 步骤 1: 安装依赖 (1分钟)

```bash
pip install fastapi uvicorn httpx python-dotenv
```

或者使用 requirements.txt:
```bash
pip install -r requirements.txt
```

## 步骤 2: 配置后端 (2分钟)

编辑 `.env` 文件:

### 选项 A: 使用 OpenAI 兼容 API

```bash
# 后端类型
BACKEND_TYPE=openai

# 后端地址 (替换成你的 API 地址)
BACKEND_URL=https://your-api.com/v1

# API Key (替换成你的密钥)
OPENAI_API_KEY=sk-your-api-key-here

# 目标模型 (替换成后端支持的模型)
TARGET_MODEL=gpt-4o

# 如果后端不支持流式,设置为 true
FORCE_NON_STREAM=false
```

### 选项 B: 使用 Ollama 本地模型

```bash
# 后端类型
BACKEND_TYPE=ollama

# 本地 Ollama 地址
BACKEND_URL=http://localhost:11434/v1

# Ollama 不需要 API Key
OPENAI_API_KEY=

# 使用本地模型
TARGET_MODEL=qwen2.5:32b

# Ollama 可能需要关闭流式
FORCE_NON_STREAM=true
```

### 常用后端配置示例

**通义千问 (Qwen)**
```bash
BACKEND_TYPE=openai
BACKEND_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
OPENAI_API_KEY=sk-your-dashscope-key
TARGET_MODEL=qwen-plus
FORCE_NON_STREAM=false
```

**智谱 AI (ChatGLM)**
```bash
BACKEND_TYPE=openai
BACKEND_URL=https://open.bigmodel.cn/api/paas/v4
OPENAI_API_KEY=your-zhipu-key
TARGET_MODEL=glm-4
FORCE_NON_STREAM=false
```

**DeepSeek**
```bash
BACKEND_TYPE=openai
BACKEND_URL=https://api.deepseek.com/v1
OPENAI_API_KEY=your-deepseek-key
TARGET_MODEL=deepseek-chat
FORCE_NON_STREAM=false
```

## 步骤 3: 启动代理服务器 (10秒)

```bash
python anthropic_proxy.py
```

看到以下输出表示启动成功:
```
============================================================
Anthropic Proxy Server
============================================================
Port: 5555
Backend Type: openai
Backend URL: https://your-api.com/v1
Target Model: gpt-4o
Force Non-Stream: False
============================================================
INFO:     Started server process
INFO:     Uvicorn running on http://0.0.0.0:5555
```

## 步骤 4: 配置 Claude Code (1分钟)

### 方式 1: 使用配置文件 (推荐)

创建或编辑 Claude Code 配置文件:

**Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
**macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
**Linux**: `~/.config/Claude/claude_desktop_config.json`

添加以下内容:
```json
{
  "anthropic": {
    "baseURL": "http://localhost:5555"
  }
}
```

### 方式 2: 使用环境变量

设置环境变量:
```bash
# Windows (PowerShell)
$env:ANTHROPIC_BASE_URL="http://localhost:5555"

# Linux/macOS
export ANTHROPIC_BASE_URL="http://localhost:5555"
```

然后启动 Claude Code。

## 步骤 5: 测试 (1分钟)

### 测试基本对话

在 Claude Code 中发送消息:
```
你好,请介绍一下你自己
```

### 测试工具调用

在 Claude Code 中测试文件操作:
```
请创建一个名为 hello.txt 的文件,内容是 "Hello from my AI backend!"
```

如果能成功创建文件,说明工具调用正常工作!

## 常见问题

### Q: 连接失败怎么办?

**检查清单**:
1. ✅ 代理服务器是否在运行? (看到 Uvicorn running 日志)
2. ✅ 端口 5555 是否被占用? (尝试更改端口)
3. ✅ Claude Code 配置是否正确? (检查 baseURL)
4. ✅ 防火墙是否阻止连接?

### Q: 工具调用失败怎么办?

**检查工具调用支持**:
```bash
# 运行测试脚本
python tests/test_backend_tools.py
```

如果后端不支持工具调用,尝试:
1. 使用支持工具调用的模型 (如 gpt-4o, qwen-plus)
2. 或使用官方 Claude API

### Q: 响应很慢或卡住?

尝试关闭流式:
```bash
FORCE_NON_STREAM=true
```

### Q: 看到乱码或编码错误?

检查日志文件编码:
```bash
LOG_LEVEL=DEBUG
```

## 高级配置

### 启用详细日志

编辑 `.env`:
```bash
LOG_LEVEL=DEBUG
```

日志文件位置:
- `logs/proxy_debug.log` - 完整日志
- `logs/tool_calls.log` - 工具调用日志

### 查看请求详情

```bash
python scripts/save_requests.py
```

生成的文件:
- `logs/requests_all.txt` - 所有请求
- `logs/requests_tool_calls.txt` - 工具调用记录

### 参数验证

如果遇到工具调用参数问题,启用验证:
```bash
VALIDATE_TOOL_CALLS=true
```

## 性能优化

### 使用更快的模型

```bash
# 对于简单任务,使用更小的模型
TARGET_MODEL=gpt-3.5-turbo  # OpenAI
TARGET_MODEL=qwen-turbo     # 通义千问
```

### 调整超时设置

代理默认超时 300 秒,如需调整请修改 `anthropic_proxy.py`:
```python
async with httpx.AsyncClient(timeout=300.0) as client:
```

## 下一步

- 📖 阅读完整文档: [README.md](README.md)
- 🔍 查看问题分析: [PROBLEM_ANALYSIS.md](PROBLEM_ANALYSIS.md)
- 📊 项目状态: [PROJECT_STATUS.md](PROJECT_STATUS.md)
- 🧪 运行测试: `python tests/test_proxy.py`

## 需要帮助?

1. 检查 `logs/proxy_debug.log` 查看详细错误
2. 运行 `python tests/test_backend_tools.py` 测试后端
3. 查看 [README.md](README.md) 的故障排除部分
4. 提交 Issue 并附上日志文件

---

**提示**: 大多数问题都是由于后端配置不正确或模型不支持工具调用导致的。
先确保基本对话能正常工作,再测试工具调用功能。
