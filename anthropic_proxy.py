"""
Anthropic API Proxy Server
Converts Anthropic protocol to OpenAI/Ollama compatible API calls
"""
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
import httpx
import json
import asyncio
from typing import AsyncGenerator, Optional, Dict, Any, List, Tuple
import time
import os
import logging
from pydantic import BaseModel
from dotenv import load_dotenv


class ProxyLogFilter(logging.Filter):
    """
    Reduce noisy third-party INFO logs while keeping warnings/errors.
    Allows INFO logs only from the proxy module by default.
    """

    def __init__(self, allowed_prefixes: List[str], passthrough_level: int = logging.WARNING):
        super().__init__()
        self.allowed_prefixes = tuple(allowed_prefixes)
        self.passthrough_level = passthrough_level

    def filter(self, record: logging.LogRecord) -> bool:
        if record.levelno >= self.passthrough_level:
            return True
        return record.name.startswith(self.allowed_prefixes)


# Load environment variables from .env file
load_dotenv()


def configure_logging() -> logging.Logger:
    log_level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    log_level = getattr(logging, log_level_name, logging.INFO)

    # 创建格式化器
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # 配置根日志记录器
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # 确保logs目录存在
    log_dir = 'logs'
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    # 文件处理器 - 记录详细的调试信息
    file_handler = logging.FileHandler(os.path.join(log_dir, 'proxy_debug.log'), mode='a', encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    # 创建专用的工具调用日志文件
    tool_log_handler = logging.FileHandler(os.path.join(log_dir, 'tool_calls.log'), mode='a', encoding='utf-8')
    tool_log_handler.setLevel(logging.DEBUG)
    tool_log_handler.setFormatter(formatter)

    logger_name = "anthropic_proxy"
    logger_instance = logging.getLogger(logger_name)
    logger_instance.setLevel(log_level)
    logger_instance.addHandler(tool_log_handler)

    suppress_external = os.getenv("SUPPRESS_EXTERNAL_INFO_LOGS", "true").lower() != "false"
    if suppress_external:
        allowed_prefixes = [logger_name, __name__]
        root_logger.addFilter(ProxyLogFilter(allowed_prefixes))

        # Additionally quiet common HTTP client libraries unless explicitly overridden
        for noisy_logger in ["httpx", "httpcore", "urllib3"]:
            logging.getLogger(noisy_logger).setLevel(logging.WARNING)

    logger_instance.info("Logging configured - writing to proxy_debug.log and tool_calls.log")
    return logger_instance


logger = configure_logging()

app = FastAPI(title="Anthropic to OpenAI/Ollama Proxy")

# Configuration
class ProxyConfig:
    def __init__(self):
        # Backend type: "openai" or "ollama"
        self.BACKEND_TYPE = os.getenv("BACKEND_TYPE", "ollama")

        # Backend API endpoint
        default_url = "http://localhost:11434/v1" if self.BACKEND_TYPE == "ollama" else "https://api.openai.com/v1"
        self.BACKEND_URL = os.getenv("BACKEND_URL", default_url)

        # API Key for OpenAI (not needed for Ollama)
        self.OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

        # Target model - all Claude models will be mapped to this single model
        # For OpenAI: gpt-4o, gpt-4-turbo, gpt-3.5-turbo, etc.
        # For Ollama: qwen2.5:32b, llama3.1:70b, mistral, etc.
        default_model = "gpt-4o" if self.BACKEND_TYPE == "openai" else "qwen2.5:32b"
        self.TARGET_MODEL = os.getenv("TARGET_MODEL", default_model)

        # Force non-streaming backend (simulate streaming on client side)
        # Set to "true" if backend doesn't support streaming properly
        self.FORCE_NON_STREAM = os.getenv("FORCE_NON_STREAM", "false").lower() == "true"
        # Whether to validate tool calls and block when required params missing
        self.VALIDATE_TOOL_CALLS = os.getenv("VALIDATE_TOOL_CALLS", "true").lower() != "false"

config = ProxyConfig()


def convert_anthropic_to_openai_tools(anthropic_tools: List[Dict]) -> List[Dict]:
    """Convert Anthropic tools format to OpenAI functions format"""
    openai_tools = []

    logger.debug(f"Converting {len(anthropic_tools)} Anthropic tools to OpenAI format")

    for i, tool in enumerate(anthropic_tools):
        logger.debug(f"Tool {i}: {json.dumps(tool, ensure_ascii=False)}")

        if tool.get("type") == "function" or "name" in tool:
            # Already in a compatible format or Anthropic's tool format
            openai_tool = {
                "type": "function",
                "function": {
                    "name": tool.get("name"),
                    "description": tool.get("description", ""),
                    "parameters": tool.get("input_schema", tool.get("parameters", {}))
                }
            }
            openai_tools.append(openai_tool)
            logger.debug(f"Converted to: {json.dumps(openai_tool, ensure_ascii=False)}")
        else:
            logger.warning(f"Skipped tool (no name or type=function): {tool}")

    logger.debug(f"Converted {len(openai_tools)} tools successfully")
    return openai_tools


def _stringify_tool_result_content(content: Any) -> str:
    """Convert Anthropic tool_result content blocks into a string OpenAI can accept."""
    if content is None:
        return ""

    if isinstance(content, str):
        return content

    if isinstance(content, (int, float, bool)):
        return str(content)

    if isinstance(content, dict):
        # Prefer common text-like fields
        if isinstance(content.get("text"), str):
            return content["text"]

        if isinstance(content.get("output_text"), str):
            return content["output_text"]

        if "content" in content:
            nested = _stringify_tool_result_content(content["content"])
            if nested:
                return nested

        if "json" in content:
            try:
                return json.dumps(content["json"], ensure_ascii=False)
            except TypeError:
                return str(content["json"])

        return json.dumps(content, ensure_ascii=False)

    if isinstance(content, list):
        parts = [
            part_text for item in content
            if (part_text := _stringify_tool_result_content(item))
        ]
        return "\n".join(parts)

    return str(content)


def _stringify_anthropic_text_content(content: Any) -> str:
    """Flatten Anthropic text content blocks into a string."""
    if content is None:
        return ""

    if isinstance(content, str):
        return content

    if isinstance(content, dict):
        if content.get("type") == "text":
            return content.get("text", "")
        if "content" in content:
            return _stringify_anthropic_text_content(content["content"])
        return ""

    if isinstance(content, list):
        parts: List[str] = []
        for item in content:
            text = _stringify_anthropic_text_content(item)
            if text:
                parts.append(text)
        return "\n".join(parts)

    return str(content)


def convert_anthropic_to_openai_messages(anthropic_messages: List[Dict]) -> List[Dict]:
    """Convert Anthropic message format to OpenAI format"""
    openai_messages = []

    for msg in anthropic_messages:
        role = msg.get("role")
        content = msg.get("content")

        # Handle different content formats
        if isinstance(content, str):
            openai_messages.append({
                "role": role,
                "content": content
            })
        elif isinstance(content, list):
            # Handle multi-part content (text + images + tool_use + tool_result)
            text_parts = []
            tool_calls = []

            for part in content:
                if part.get("type") == "text":
                    text_parts.append(part.get("text", ""))

                elif part.get("type") == "image":
                    # Convert Anthropic image format to OpenAI format
                    image_source = part.get("source", {})
                    if image_source.get("type") == "base64":
                        # For now, append as text description since OpenAI handles images differently
                        text_parts.append(f"[Image: {image_source.get('media_type', 'image')}]")

                elif part.get("type") == "tool_use":
                    # Convert Anthropic tool_use to OpenAI tool_calls format
                    tool_calls.append({
                        "id": part.get("id", f"call_{int(time.time())}"),
                        "type": "function",
                        "function": {
                            "name": part.get("name"),
                            "arguments": json.dumps(part.get("input", {}))
                        }
                    })

                elif part.get("type") == "tool_result":
                    # Tool results become tool role messages in OpenAI
                    tool_content = _stringify_tool_result_content(part.get("content"))

                    if part.get("is_error"):
                        tool_content = json.dumps({
                            "is_error": part["is_error"],
                            "content": tool_content
                        }, ensure_ascii=False)

                    tool_message = {
                        "role": "tool",
                        "tool_call_id": part.get("tool_use_id"),
                        "content": tool_content
                    }

                    openai_messages.append(tool_message)
                    continue

            # Build the message
            if tool_calls:
                # Assistant message with tool calls
                msg = {
                    "role": "assistant",
                    "tool_calls": tool_calls
                }
                # Some APIs require content field even if empty
                if text_parts:
                    msg["content"] = " ".join(text_parts)
                else:
                    msg["content"] = ""  # Use empty string instead of None
                openai_messages.append(msg)
            elif text_parts:
                openai_messages.append({
                    "role": role,
                    "content": " ".join(text_parts)
                })

    return openai_messages


def _extract_required_map(openai_request: Dict) -> Dict[str, List[str]]:
    """Build map of tool name -> required parameter list from OpenAI request tools schema"""
    required_map: Dict[str, List[str]] = {}
    for t in openai_request.get("tools", []):
        func = t.get("function", {})
        name = func.get("name")
        if not name:
            continue
        params_schema = func.get("parameters", {})
        required = params_schema.get("required", []) if isinstance(params_schema, dict) else []
        if isinstance(required, list):
            required_map[name] = required
    return required_map


def _validate_and_block_tool_calls(openai_response: Dict, required_map: Dict[str, List[str]]):
    """Validate tool calls in response; raise HTTPException(400) if required params missing.

    This enforces that the model must supply all required parameters defined in schema.
    """
    try:
        choices = openai_response.get("choices", [])
        if not choices:
            return
        message = choices[0].get("message", {})
        tool_calls = message.get("tool_calls", [])
        if not tool_calls:
            return

        errors: List[Dict[str, Any]] = []
        for tc in tool_calls:
            function = tc.get("function", {})
            name = function.get("name")
            if not name:
                continue
            required = required_map.get(name, [])
            # Parse arguments JSON string
            arg_str = function.get("arguments", "{}")
            try:
                args_obj = json.loads(arg_str) if arg_str else {}
            except json.JSONDecodeError:
                logger.warning(f"Tool '{name}' arguments not valid JSON: {arg_str[:120]}")
                args_obj = {}

            missing = [r for r in required if r not in args_obj]
            if missing:
                logger.warning(f"Tool call validation failed for '{name}', missing required params: {missing}")
                errors.append({"tool": name, "missing": missing, "provided": list(args_obj.keys())})

        if errors:
            # Construct structured error response
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "tool_missing_required_params",
                    "message": "One or more tool calls missing required parameters.",
                    "violations": errors
                }
            )
    except HTTPException:
        # Re-raise HTTPException directly
        raise
    except Exception as e:
        logger.error(f"Unexpected error during tool call validation: {e}")
        # Fail closed: do not block in case of validator internal error
        return


def convert_openai_to_anthropic_response(openai_response: Dict, model: str) -> Dict:
    """Convert OpenAI response format to Anthropic format"""
    choice = openai_response.get("choices", [{}])[0]
    message = choice.get("message", {})

    # Build content blocks
    content = []

    # Add text content if present
    text_content = message.get("content")
    if text_content:
        content.append({
            "type": "text",
            "text": text_content
        })

    # Add tool calls if present
    tool_calls = message.get("tool_calls", [])
    logger.info(f"[NON-STREAM] Converting {len(tool_calls)} tool calls to Anthropic format")

    for i, tool_call in enumerate(tool_calls):
        function = tool_call.get("function", {})
        arguments_str = function.get("arguments", "{}")

        logger.info(f"[NON-STREAM] Tool call {i+1}:")
        logger.info(f"  - ID: {tool_call.get('id')}")
        logger.info(f"  - Name: {function.get('name')}")
        logger.info(f"  - Arguments (raw string): {arguments_str}")

        try:
            arguments = json.loads(arguments_str)
            logger.info(f"  - Arguments (parsed): {json.dumps(arguments, ensure_ascii=False)}")
            logger.info(f"  - Arguments type: {type(arguments)}")
        except json.JSONDecodeError as e:
            logger.error(f"  - Failed to parse arguments: {e}")
            arguments = {}

        tool_use_block = {
            "type": "tool_use",
            "id": tool_call.get("id", f"toolu_{int(time.time())}"),
            "name": function.get("name"),
            "input": arguments
        }

        logger.info(f"  - Created tool_use block: {json.dumps(tool_use_block, ensure_ascii=False)}")
        content.append(tool_use_block)

    # Determine stop reason
    finish_reason = choice.get("finish_reason")
    if finish_reason == "tool_calls":
        stop_reason = "tool_use"
    elif finish_reason == "stop":
        stop_reason = "end_turn"
    elif finish_reason == "length":
        stop_reason = "max_tokens"
    else:
        stop_reason = finish_reason

    return {
        "id": openai_response.get("id", f"msg_{int(time.time())}"),
        "type": "message",
        "role": "assistant",
        "content": content,
        "model": model,
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {
            "input_tokens": openai_response.get("usage", {}).get("prompt_tokens", 0),
            "output_tokens": openai_response.get("usage", {}).get("completion_tokens", 0)
        }
    }


async def simulate_stream_from_complete(openai_response: Dict, model: str) -> AsyncGenerator[str, None]:
    """
    Simulate streaming response from a complete OpenAI response
    Used when backend doesn't support streaming
    """
    try:
        choice = openai_response.get("choices", [{}])[0]
        message = choice.get("message", {})
        content = message.get("content", "")
        tool_calls = message.get("tool_calls", [])

        # Send initial message_start event
        yield f"event: message_start\ndata: {json.dumps({'type': 'message_start', 'message': {'id': f'msg_{int(time.time())}', 'type': 'message', 'role': 'assistant', 'content': [], 'model': model, 'usage': {'input_tokens': 0, 'output_tokens': 0}}})}\n\n"

        block_index = 0

        # Stream text content if present
        if content:
            # Send content_block_start event
            yield f"event: content_block_start\ndata: {json.dumps({'type': 'content_block_start', 'index': block_index, 'content_block': {'type': 'text', 'text': ''}})}\n\n"

            # Stream content in chunks
            chunk_size = 20  # Characters per chunk
            for i in range(0, len(content), chunk_size):
                chunk = content[i:i+chunk_size]
                yield f"event: content_block_delta\ndata: {json.dumps({'type': 'content_block_delta', 'index': block_index, 'delta': {'type': 'text_delta', 'text': chunk}})}\n\n"
                await asyncio.sleep(0.01)  # Small delay to simulate streaming

            # Send content_block_stop event
            yield f"event: content_block_stop\ndata: {json.dumps({'type': 'content_block_stop', 'index': block_index})}\n\n"
            block_index += 1

        # Stream tool calls if present
        if tool_calls:
            logger.info(f"[SIMULATED-STREAM] Converting {len(tool_calls)} tool calls to Anthropic format")

        for i, tool_call in enumerate(tool_calls):
            function = tool_call.get("function", {})
            arguments_str = function.get("arguments", "{}")

            logger.info(f"[SIMULATED-STREAM] Tool call {i+1}:")
            logger.info(f"  - ID: {tool_call.get('id')}")
            logger.info(f"  - Name: {function.get('name')}")
            logger.info(f"  - Arguments (raw string): {arguments_str}")

            try:
                arguments = json.loads(arguments_str)
                logger.info(f"  - Arguments (parsed): {json.dumps(arguments, ensure_ascii=False)}")
                logger.info(f"  - Arguments type: {type(arguments)}")
            except json.JSONDecodeError as e:
                logger.error(f"  - Failed to parse arguments: {e}")
                arguments = {}

            # Create tool_use block without input (input will be sent via delta events)
            tool_use_block_start = {
                "type": "tool_use",
                "id": tool_call.get("id", f"toolu_{int(time.time())}"),
                "name": function.get("name")
            }

            logger.info(f"  - Created tool_use_block_start: {json.dumps(tool_use_block_start, ensure_ascii=False)}")
            logger.info(f"  - Will send input via input_json_delta: {arguments_str}")

            # Send content_block_start without input
            yield f"event: content_block_start\ndata: {json.dumps({'type': 'content_block_start', 'index': block_index, 'content_block': tool_use_block_start})}\n\n"

            # Send input as input_json_delta event
            if arguments_str:
                yield f"event: content_block_delta\ndata: {json.dumps({'type': 'content_block_delta', 'index': block_index, 'delta': {'type': 'input_json_delta', 'partial_json': arguments_str}})}\n\n"

            # Send content_block_stop
            yield f"event: content_block_stop\ndata: {json.dumps({'type': 'content_block_stop', 'index': block_index})}\n\n"
            block_index += 1

        # Determine stop reason
        finish_reason = choice.get("finish_reason")
        if finish_reason == "tool_calls":
            stop_reason = "tool_use"
        elif finish_reason == "stop":
            stop_reason = "end_turn"
        elif finish_reason == "length":
            stop_reason = "max_tokens"
        else:
            stop_reason = "end_turn"

        # Get usage info
        usage = openai_response.get("usage", {})
        output_tokens = usage.get("completion_tokens", int(len(content.split()) * 1.3) if content else 0)

        # Send message_delta event
        yield f"event: message_delta\ndata: {json.dumps({'type': 'message_delta', 'delta': {'stop_reason': stop_reason, 'stop_sequence': None}, 'usage': {'output_tokens': int(output_tokens)}})}\n\n"

        # Send message_stop event
        yield f"event: message_stop\ndata: {json.dumps({'type': 'message_stop'})}\n\n"

    except Exception as e:
        logger.error(f"Error simulating stream: {str(e)}", exc_info=True)
        yield f"event: error\ndata: {json.dumps({'type': 'error', 'error': {'type': 'api_error', 'message': str(e)}})}\n\n"


async def stream_openai_to_anthropic(response: httpx.Response, model: str) -> AsyncGenerator[str, None]:
    """Stream OpenAI SSE format to Anthropic format"""

    try:
        # Send initial message_start event
        yield f"event: message_start\ndata: {json.dumps({'type': 'message_start', 'message': {'id': f'msg_{int(time.time())}', 'type': 'message', 'role': 'assistant', 'content': [], 'model': model, 'usage': {'input_tokens': 0, 'output_tokens': 0}}})}\n\n"

        accumulated_text = ""
        tool_calls: Dict[int, Dict[str, Any]] = {}
        input_tokens = 0
        output_tokens = 0
        text_block_started = False
        block_index = 0

        try:
            line_count = 0
            async for line in response.aiter_lines():
                line_count += 1
                if not line or line.strip() == "":
                    continue

                # Log first few lines for debugging
                if line_count <= 3:
                    logger.info(f"Stream line {line_count}: {line[:200]}")

                if line.startswith("data: "):
                    data_str = line[6:]

                    if data_str == "[DONE]":
                        logger.info("Received [DONE] marker")
                        break

                    try:
                        data = json.loads(data_str)

                        # Extract token from OpenAI streaming response
                        delta = data.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        delta_tool_calls = delta.get("tool_calls", [])
                        usage_payload = data.get("usage")

                        if content:
                            accumulated_text += content
                            if not text_block_started:
                                # Send content_block_start event on first text token
                                yield f"event: content_block_start\ndata: {json.dumps({'type': 'content_block_start', 'index': block_index, 'content_block': {'type': 'text', 'text': ''}})}\n\n"
                                text_block_started = True

                            # Send content_block_delta event
                            yield f"event: content_block_delta\ndata: {json.dumps({'type': 'content_block_delta', 'index': 0, 'delta': {'type': 'text_delta', 'text': content}})}\n\n"

                        if delta_tool_calls:
                            for call in delta_tool_calls:
                                idx = call.get("index", 0)
                                entry = tool_calls.setdefault(idx, {
                                    "id": None,
                                    "type": "function",
                                    "name": None,
                                    "arguments": ""
                                })

                                if call.get("id"):
                                    entry["id"] = call["id"]

                                function_payload = call.get("function", {})
                                if function_payload.get("name"):
                                    entry["name"] = function_payload["name"]

                                if "arguments" in function_payload:
                                    entry["arguments"] += function_payload["arguments"]

                        # Check for usage info (some providers send it in streaming)
                        if usage_payload:
                            input_tokens = usage_payload.get("prompt_tokens", input_tokens)
                            output_tokens = usage_payload.get("completion_tokens", output_tokens)

                        # Check for usage info (some providers send it in streaming)
                        elif "usage" in data:
                            usage_payload = data["usage"]
                            input_tokens = usage_payload.get("prompt_tokens", input_tokens)
                            output_tokens = usage_payload.get("completion_tokens", output_tokens)

                    except json.JSONDecodeError as e:
                        logger.warning(f"Failed to parse streaming data: {data_str[:100]}")
                        continue

            logger.info(f"Stream ended after {line_count} lines, accumulated {len(accumulated_text)} chars")

        except httpx.StreamClosed:
            logger.warning(f"Stream closed by backend after {line_count} lines")
        except Exception as e:
            logger.error(f"Error during streaming: {str(e)}", exc_info=True)

        if text_block_started:
            yield f"event: content_block_stop\ndata: {json.dumps({'type': 'content_block_stop', 'index': 0})}\n\n"
            block_index = 1
        else:
            block_index = 0

        # Emit tool call content blocks if present
        if tool_calls:
            logger.info(f"[STREAM] Converting {len(tool_calls)} tool calls to Anthropic format")

            for idx in sorted(tool_calls.keys()):
                call = tool_calls[idx]
                arguments_payload = call.get("arguments", "")

                logger.info(f"[STREAM] Tool call {idx+1}:")
                logger.info(f"  - ID: {call.get('id')}")
                logger.info(f"  - Name: {call.get('name')}")
                logger.info(f"  - Arguments (raw string): {arguments_payload}")

                try:
                    arguments = json.loads(arguments_payload) if arguments_payload else {}
                    logger.info(f"  - Arguments (parsed): {json.dumps(arguments, ensure_ascii=False)}")
                    logger.info(f"  - Arguments type: {type(arguments)}")
                except json.JSONDecodeError as e:
                    logger.error(f"  - Failed to decode tool arguments: {e}")
                    logger.error(f"  - Arguments string was: {arguments_payload[:200]}")
                    arguments = {}

                # Create tool_use block without input (input will be sent via delta events)
                tool_block_start = {
                    "type": "tool_use",
                    "id": call.get("id", f"toolu_{int(time.time())}_{idx}"),
                    "name": call.get("name")
                }

                logger.info(f"  - Created tool_block_start: {json.dumps(tool_block_start, ensure_ascii=False)}")
                logger.info(f"  - Will send input via input_json_delta: {arguments_payload}")

                # Send content_block_start without input
                yield f"event: content_block_start\ndata: {json.dumps({'type': 'content_block_start', 'index': block_index, 'content_block': tool_block_start})}\n\n"

                # Send input as input_json_delta event
                if arguments_payload:
                    yield f"event: content_block_delta\ndata: {json.dumps({'type': 'content_block_delta', 'index': block_index, 'delta': {'type': 'input_json_delta', 'partial_json': arguments_payload}})}\n\n"

                # Send content_block_stop
                yield f"event: content_block_stop\ndata: {json.dumps({'type': 'content_block_stop', 'index': block_index})}\n\n"
                block_index += 1

        # Estimate tokens if not provided
        if output_tokens == 0:
            output_tokens = len(accumulated_text.split()) * 1.3  # Rough estimate

        # Send message_delta event
        yield f"event: message_delta\ndata: {json.dumps({'type': 'message_delta', 'delta': {'stop_reason': 'end_turn', 'stop_sequence': None}, 'usage': {'output_tokens': int(output_tokens)}})}\n\n"

        # Send message_stop event
        yield f"event: message_stop\ndata: {json.dumps({'type': 'message_stop'})}\n\n"

    except Exception as e:
        logger.error(f"Fatal error in stream conversion: {str(e)}", exc_info=True)
        # Send error event
        yield f"event: error\ndata: {json.dumps({'type': 'error', 'error': {'type': 'api_error', 'message': str(e)}})}\n\n"


@app.post("/v1/messages")
async def create_message(request: Request):
    """
    Anthropic messages endpoint
    Converts request to OpenAI format and proxies to backend
    """
    try:
        # Parse Anthropic request
        body = await request.json()
        logger.info(f"Received request for model: {body.get('model')}")

        # Log full request for debugging
        logger.debug(f"Request body: {json.dumps(body, ensure_ascii=False)}")

        # Extract parameters
        model = body.get("model", "claude-3-5-sonnet-20241022")
        messages = body.get("messages", [])
        max_tokens = body.get("max_tokens", 4096)
        temperature = body.get("temperature", 1.0)
        stream = body.get("stream", False)
        system = body.get("system", "")
        tools = body.get("tools", [])
        tool_choice = body.get("tool_choice", None)

        # Use configured target model (ignore Claude model name)
        backend_model = config.TARGET_MODEL
        logger.info(f"Mapping to backend model: {backend_model}")

        # Convert messages
        openai_messages = convert_anthropic_to_openai_messages(messages)

        # Add system message if provided
        if system:
            openai_messages.insert(0, {
                "role": "system",
                "content": _stringify_anthropic_text_content(system)
            })

        # Prepare OpenAI request
        openai_request = {
            "model": backend_model,
            "messages": openai_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": stream
        }

        # Add tools if provided
        if tools:
            openai_tools = convert_anthropic_to_openai_tools(tools)
            if openai_tools:
                openai_request["tools"] = openai_tools

                # Convert tool_choice if provided
                if tool_choice:
                    if isinstance(tool_choice, dict):
                        # Anthropic format: {"type": "tool", "name": "function_name"}
                        if tool_choice.get("type") == "tool":
                            openai_request["tool_choice"] = {
                                "type": "function",
                                "function": {"name": tool_choice.get("name")}
                            }
                        elif tool_choice.get("type") == "any":
                            openai_request["tool_choice"] = "required"
                        elif tool_choice.get("type") == "auto":
                            openai_request["tool_choice"] = "auto"
                    elif tool_choice == "auto":
                        openai_request["tool_choice"] = "auto"
                    elif tool_choice == "any":
                        openai_request["tool_choice"] = "required"

                logger.info(f"Tools enabled: {len(openai_tools)} tools")

        # Log converted request for debugging
        logger.debug(f"OpenAI request: {json.dumps(openai_request, ensure_ascii=False)}")

        # Set up headers
        headers = {
            "Content-Type": "application/json"
        }

        if config.BACKEND_TYPE == "openai" and config.OPENAI_API_KEY:
            headers["Authorization"] = f"Bearer {config.OPENAI_API_KEY}"

        logger.info(f"Forwarding to: {config.BACKEND_URL}/chat/completions")

        # Make request to backend
        async with httpx.AsyncClient(timeout=300.0) as client:
            if stream and not config.FORCE_NON_STREAM:
                # Handle streaming response
                try:
                    async with client.stream(
                        "POST",
                        f"{config.BACKEND_URL}/chat/completions",
                        json=openai_request,
                        headers=headers
                    ) as response:
                        # Check status code first
                        if response.status_code != 200:
                            error_text = await response.aread()
                            error_message = error_text.decode() if error_text else "Unknown error"
                            logger.error(f"Backend API error (status {response.status_code}): {error_message}")
                            raise HTTPException(
                                status_code=response.status_code,
                                detail=f"Backend API error: {error_message}"
                            )

                        logger.info("Starting real streaming response")
                        return StreamingResponse(
                            stream_openai_to_anthropic(response, model),
                            media_type="text/event-stream"
                        )
                except Exception as e:
                    logger.warning(f"Streaming failed: {str(e)}, falling back to simulated streaming")
                    # Fall through to simulated streaming below

            if stream:
                # Use simulated streaming (request complete response, then stream it)
                logger.info("Using simulated streaming (FORCE_NON_STREAM=true or streaming failed)")
                openai_request["stream"] = False  # Request complete response
                response = await client.post(
                    f"{config.BACKEND_URL}/chat/completions",
                    json=openai_request,
                    headers=headers
                )

                if response.status_code != 200:
                    raise HTTPException(
                        status_code=response.status_code,
                        detail=f"Backend API error: {response.text}"
                    )

                openai_response = response.json()

                # Log full response for debugging
                logger.debug(f"Backend response: {json.dumps(openai_response, ensure_ascii=False)}")

                # Log tool calls specifically
                choices = openai_response.get("choices", [])
                if choices:
                    message = choices[0].get("message", {})
                    tool_calls = message.get("tool_calls", [])
                    if tool_calls:
                        logger.info(f"Tool calls received: {len(tool_calls)}")
                        for tc in tool_calls:
                            logger.info(f"  Tool: {tc.get('function', {}).get('name')}")
                            logger.info(f"  Arguments: {tc.get('function', {}).get('arguments')}")
                    else:
                        logger.info("No tool calls in backend response")

                # Validate tool calls (simulated streaming path)
                if config.VALIDATE_TOOL_CALLS:
                    required_map = _extract_required_map(openai_request)
                    _validate_and_block_tool_calls(openai_response, required_map)

                return StreamingResponse(
                    simulate_stream_from_complete(openai_response, model),
                    media_type="text/event-stream"
                )
            else:
                # Handle non-streaming response
                response = await client.post(
                    f"{config.BACKEND_URL}/chat/completions",
                    json=openai_request,
                    headers=headers
                )

                if response.status_code != 200:
                    raise HTTPException(
                        status_code=response.status_code,
                        detail=f"Backend API error: {response.text}"
                    )

                openai_response = response.json()

                # Log full response for debugging
                logger.debug(f"Backend response: {json.dumps(openai_response, ensure_ascii=False)}")

                # Log tool calls specifically
                choices = openai_response.get("choices", [])
                if choices:
                    message = choices[0].get("message", {})
                    tool_calls = message.get("tool_calls", [])
                    if tool_calls:
                        logger.info(f"Tool calls received: {len(tool_calls)}")
                        for tc in tool_calls:
                            logger.info(f"  Tool: {tc.get('function', {}).get('name')}")
                            logger.info(f"  Arguments: {tc.get('function', {}).get('arguments')}")
                    else:
                        logger.info("No tool calls in backend response")

                # Validate tool calls (non-streaming path)
                if config.VALIDATE_TOOL_CALLS:
                    required_map = _extract_required_map(openai_request)
                    _validate_and_block_tool_calls(openai_response, required_map)

                anthropic_response = convert_openai_to_anthropic_response(openai_response, model)

                # Log the final response being sent to client
                logger.info(f"[RESPONSE] Sending Anthropic response to client:")
                logger.info(f"  - Response: {json.dumps(anthropic_response, ensure_ascii=False)}")

                return JSONResponse(anthropic_response)

    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Internal error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@app.post("/v1/messages/count_tokens")
async def count_tokens(request: Request):
    """
    Count tokens endpoint (returns estimated token count)
    """
    try:
        body = await request.json()
        messages = body.get("messages", [])
        system = body.get("system", "")

        # Simple estimation: ~4 chars per token
        total_chars = len(system)
        for msg in messages:
            content = msg.get("content", "")
            if isinstance(content, str):
                total_chars += len(content)
            elif isinstance(content, list):
                for part in content:
                    if part.get("type") == "text":
                        total_chars += len(part.get("text", ""))

        estimated_tokens = int(total_chars / 4)

        return JSONResponse({
            "input_tokens": estimated_tokens
        })
    except Exception as e:
        logger.error(f"Error counting tokens: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/v1/models")
async def list_models():
    """List available models (Anthropic format)"""
    # Return common Claude model names that all map to the same backend model
    claude_models = [
        # Claude 4.5 series (2025)
        "claude-sonnet-4-5-20250929",
        "claude-opus-4-1",
        "claude-haiku-4-5",
        "claude-haiku-4-5-20251001",
        # Claude 3.5 series (2024)
        "claude-3-5-sonnet-20241022",
        "claude-3-5-sonnet-20240620",
        # Claude 3 series
        "claude-3-opus-20240229",
        "claude-3-sonnet-20240229",
        "claude-3-haiku-20240307"
    ]
    return {
        "data": [
            {"id": model, "type": "model"}
            for model in claude_models
        ]
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "backend_type": config.BACKEND_TYPE,
        "backend_url": config.BACKEND_URL,
        "target_model": config.TARGET_MODEL
    }


if __name__ == "__main__":
    import uvicorn
    print("=" * 60)
    print("Anthropic Proxy Server")
    print("=" * 60)
    print(f"Port: 5555")
    print(f"Backend Type: {config.BACKEND_TYPE}")
    print(f"Backend URL: {config.BACKEND_URL}")
    print(f"Target Model: {config.TARGET_MODEL}")
    print(f"Force Non-Stream: {config.FORCE_NON_STREAM}")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=5555)
