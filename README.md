# Anthropic to OpenAI/Ollama Proxy

将Anthropic API协议转换为OpenAI兼容格式的代理服务，支持Claude Code使用OpenAI或Ollama作为后端。

> **🚀 [快速开始指南](QUICKSTART.md)** - 5分钟内快速上手!

## 功能特性

- ✅ **完整的Anthropic协议支持** - 完美兼容Claude Code
- ✅ **消息格式转换** - Anthropic ↔ OpenAI 自动转换
- ✅ **流式响应** - 支持真实流式和模拟流式
- ✅ **工具调用支持** - 转换工具定义和调用格式
- ✅ **多模态内容** - 支持文本和图片
- ✅ **Token计数** - `/v1/messages/count_tokens` 端点
- ✅ **模型映射** - 统一映射到单个后端模型

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境

复制配置文件：
```bash
cp .env.example .env
```

编辑 `.env` 文件：

```bash
# 后端类型
BACKEND_TYPE=openai  # 或 ollama

# 后端API地址
BACKEND_URL=https://your-api-url.com/v1

# API密钥（OpenAI需要）
OPENAI_API_KEY=sk-your-key

# 目标模型（所有Claude模型都会映射到这个模型）
TARGET_MODEL=gpt-4o

# 强制非流式（如果后端不支持SSE流式）
FORCE_NON_STREAM=true

# 日志级别
LOG_LEVEL=INFO
```

### 3. 启动服务

```bash
python anthropic_proxy.py
```

### 4. 在Claude Code中配置

在Claude Code设置中将API端点设置为：
```
http://localhost:5555
```

## 重要说明：工具调用支持

⚠️ **工具调用需要后端模型支持**

虽然本代理完整支持工具调用协议转换，但**工具调用能否正常工作取决于后端模型**：

### 支持工具调用的模型

- ✅ **OpenAI** - gpt-4o, gpt-4-turbo, gpt-3.5-turbo
- ✅ **Qwen** - qwen-plus, qwen-turbo, qwen-max (通过兼容API)
- ✅ **Claude (官方)** - 所有Claude 3.x和4.x模型
- ❓ **其他模型** - 需要测试验证

### 不支持或部分支持的情况

如果你的后端模型：
- 不支持 `tools` 参数
- 支持工具但不返回 `tool_calls`
- 返回的 `tool_calls` 参数为空对象

那么Claude Code的工具功能（文件操作、bash命令等）将无法正常工作。

### 诊断工具调用问题

1. **启用DEBUG日志**：
   ```bash
   LOG_LEVEL=DEBUG
   ```

2. **查看日志中的关键信息**：
   ```
   - "Tools enabled: X tools" - 工具定义已传递
   - "Backend response" - 检查返回的 tool_calls
   ```

3. **运行测试脚本**：
   ```bash
   python tests/test_tools.py
   ```

### 已知问题案例

**问题**: Write工具调用失败，提示缺少参数

**原因**: 后端模型返回的 `tool_calls` 中 `arguments` 为空：
```json
{
  "tool_calls": [{
    "function": {
      "name": "Write",
      "arguments": "{}"  // 空对象，缺少 file_path 和 content
    }
  }]
}
```

**解决方案**:
1. 使用支持工具调用的模型（如 OpenAI gpt-4o）
2. 或者使用官方Claude API
3. 或者检查后端API是否正确实现了工具调用

## 配置选项

### BACKEND_TYPE
- `openai` - OpenAI兼容API
- `ollama` - Ollama本地模型

### BACKEND_URL
后端API的基础URL，例如：
- OpenAI: `https://api.openai.com/v1`
- Ollama: `http://localhost:11434/v1`
- 其他: `https://your-api.com/v1`

### TARGET_MODEL
所有Claude模型请求都会映射到这个模型。例如：
- OpenAI: `gpt-4o`, `gpt-4-turbo`, `gpt-3.5-turbo`
- Ollama: `qwen2.5:32b`, `llama3.1:70b`, `mistral`
- 其他: 根据后端API支持的模型

### FORCE_NON_STREAM
- `true` - 使用模拟流式（向后端请求完整响应，然后模拟流式输出）
- `false` - 使用真实SSE流式

如果后端不支持SSE流式或流式响应有问题，设置为 `true`。

### SUPPRESS_EXTERNAL_INFO_LOGS
- `true`（默认）- 仅输出代理自身的 INFO 日志，并保留所有 WARNING/ERROR，减少 httpx 等第三方库的杂讯
- `false` - 不做额外处理，保留所有外部模块的日志等级

### LOG_LEVEL
- `DEBUG` - 显示完整的请求/响应日志（用于调试）
- `INFO` - 显示基本信息
- `WARNING` - 只显示警告和错误
- `ERROR` - 只显示错误

## API端点

### POST /v1/messages
主要的消息端点，兼容Anthropic Messages API。

### POST /v1/messages/count_tokens
Token计数端点（估算）。

### GET /v1/models
列出支持的Claude模型。

### GET /health
健康检查端点。

## 项目结构

```
jq-ccr/
├── anthropic_proxy.py      # 主代理服务器
├── .env                     # 环境变量配置 (需自行创建)
├── .env.example             # 配置示例
├── .gitignore              # Git忽略文件
├── requirements.txt         # Python依赖
├── README.md               # 本文档
├── QUICKSTART.md           # 快速开始指南
├── PROBLEM_ANALYSIS.md     # 问题分析报告
├── PROJECT_STATUS.md       # 项目状态总结
├── docs_index.md           # 文档索引
├── logs/                   # 日志文件目录
│   ├── proxy_debug.log     # 完整调试日志
│   ├── tool_calls.log      # 工具调用专用日志
│   ├── requests_all.txt    # 所有请求记录
│   ├── requests_tool_calls.txt  # 工具调用请求
│   └── requests_grouped.txt     # 分组请求
├── tests/                  # 测试文件
│   ├── test_proxy.py
│   ├── test_tools.py
│   ├── test_backend_tools.py
│   ├── test_write_tool.py
│   ├── test_with_logs.py
│   ├── test_streaming_fix.py
│   └── debug_tool_format.py
└── scripts/                # 工具脚本
    ├── save_requests.py    # 日志提取工具
    ├── move_logs.py        # 日志移动工具
    └── organize_files.py   # 文件整理工具
```

## 测试

### 基础测试
```bash
python tests/test_proxy.py
```

### 工具调用测试
```bash
python tests/test_tools.py
```

### Write工具测试
```bash
python tests/test_write_tool.py
```

### 流式修复测试
```bash
python tests/test_streaming_fix.py
```

## 工具脚本

### 提取日志数据
```bash
python scripts/save_requests.py
```

这将从 `logs/proxy_debug.log` 提取并生成:
- `logs/requests_all.txt` - 所有请求和响应
- `logs/requests_tool_calls.txt` - 工具调用相关记录
- `logs/requests_grouped.txt` - 按对话分组的记录

### 整理项目文件
```bash
python scripts/organize_files.py
```

自动整理测试文件、脚本和日志到对应目录

## 故障排除

### 1. 连接错误
检查 `BACKEND_URL` 是否正确，后端服务是否运行。

### 2. 认证错误
确认 `OPENAI_API_KEY` 正确（如果使用OpenAI）。

### 3. 流式响应问题
如果看到 "Stream closed by backend"，设置 `FORCE_NON_STREAM=true`。

### 4. 工具调用失败
- 检查后端模型是否支持工具调用
- 启用DEBUG日志查看详细信息
- 尝试使用已知支持工具调用的模型

### 5. 模型不支持
确认 `TARGET_MODEL` 在后端API中存在。

## 模型映射

代理支持以下Claude模型ID（都会映射到 `TARGET_MODEL`）：

**Claude 4.5 系列 (2025)**
- `claude-sonnet-4-5-20250929`
- `claude-opus-4-1`
- `claude-haiku-4-5`
- `claude-haiku-4-5-20251001`

**Claude 3.5 系列 (2024)**
- `claude-3-5-sonnet-20241022`
- `claude-3-5-sonnet-20240620`

**Claude 3 系列**
- `claude-3-opus-20240229`
- `claude-3-sonnet-20240229`
- `claude-3-haiku-20240307`

## 架构

```
Claude Code → Anthropic Protocol → Proxy → OpenAI Protocol → Backend API
              ←                   ←       ←                 ←
```

转换包括：
1. 消息格式（content结构）
2. 工具定义（input_schema → parameters）
3. 工具调用（tool_use → tool_calls）
4. 流式事件（message_start/delta → SSE）
5. 响应格式（stop_reason等）

## 常见使用场景

### 场景 1: 使用本地 Ollama 模型
适合希望完全本地运行,保护隐私的用户。

```bash
# 安装并启动 Ollama
ollama pull qwen2.5:32b
ollama serve

# 配置代理
BACKEND_TYPE=ollama
BACKEND_URL=http://localhost:11434/v1
TARGET_MODEL=qwen2.5:32b
FORCE_NON_STREAM=true
```

### 场景 2: 使用第三方 API 节省成本
使用国内 API 服务,成本更低且访问更快。

```bash
# 通义千问
BACKEND_TYPE=openai
BACKEND_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
TARGET_MODEL=qwen-plus
```

### 场景 3: 自建 API 服务
企业内网部署自己的 LLM 服务。

```bash
BACKEND_TYPE=openai
BACKEND_URL=http://internal-llm-server:8080/v1
TARGET_MODEL=custom-model
```

## 性能建议

- **响应速度**: 使用支持流式的模型和 `FORCE_NON_STREAM=false`
- **工具调用**: 使用 gpt-4o 或 qwen-plus 等支持工具调用的模型
- **成本优化**: 简单对话使用较小模型,工具调用使用大模型
- **日志管理**: 生产环境设置 `LOG_LEVEL=WARNING` 减少日志输出

## 安全建议

⚠️ **生产环境使用注意事项**:

1. **不要暴露到公网**: 默认监听 0.0.0.0,仅用于本地或内网
2. **保护 API Key**: .env 文件不要提交到版本控制
3. **使用 HTTPS**: 如需远程访问,使用反向代理(如 nginx)并启用 HTTPS
4. **限制访问**: 使用防火墙或反向代理限制访问来源
5. **监控日志**: 定期检查 logs/ 目录,及时发现异常

## 许可

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request!

## 问题反馈

如有问题,请检查 DEBUG 日志并提供:
1. 完整的错误信息
2. 相关的日志片段 (logs/proxy_debug.log)
3. 使用的后端类型和模型
4. 配置文件内容 (隐藏敏感信息)

## 相关链接

- 📖 [快速开始指南](QUICKSTART.md)
- 📖 [文档索引](docs_index.md)
- 🐛 [问题分析报告](PROBLEM_ANALYSIS.md)
- 📊 [项目状态](PROJECT_STATUS.md)
