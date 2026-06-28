"""统一 API 客户端：封装所有 LLM 调用，含完整错误处理和重试。"""

from __future__ import annotations

import time
import logging
from typing import Any, Optional

import openai
from openai import APIError, RateLimitError, AuthenticationError, APITimeoutError

logger = logging.getLogger(__name__)


class APIClient:
    """
    统一 LLM API 调用客户端，统一处理：
    - 认证错误（401）
    - 限流错误（429）
    - 服务端错误（500-503）
    - 超时处理
    """

    DEFAULT_MAX_RETRIES: int = 3
    DEFAULT_TIMEOUT: int = 60

    def __init__(
        self,
        api_key: str,
        base_url: str,
        max_retries: int = DEFAULT_MAX_RETRIES,
        timeout: int = DEFAULT_TIMEOUT,
        model: str = "deepseek-chat",
    ):
        if not api_key:
            raise ValueError("API Key 不能为空，请检查 .env 配置")
        self.client = openai.OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=0,  # 我们自己实现重试，不使用 SDK 内置重试
        )
        self.max_retries = max_retries
        self.model = model

    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 4096,
        response_format: Optional[dict] = None,
        **kwargs,
    ) -> str:
        """
        调用 LLM 对话接口，自动处理各类异常。

        Args:
            messages: 对话消息列表
            temperature: 温度参数
            max_tokens: 最大输出 token 数
            response_format: 响应格式（如 {"type": "json_object"}）

        Returns:
            str: 模型输出的文本内容

        Raises:
            AuthenticationError: API Key 无效
            RateLimitError: 请求频率超限（多次重试后仍失败）
            APITimeoutError: 请求超时
            APIError: 其他 API 错误
        """
        call_kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_format:
            call_kwargs["response_format"] = response_format
        call_kwargs.update(kwargs)

        for attempt in range(self.max_retries + 1):
            try:
                response = self.client.chat.completions.create(**call_kwargs)
                content = response.choices[0].message.content
                if content is None:
                    logger.warning("LLM 返回空内容")
                    return ""
                return content

            except RateLimitError as e:
                retry_after_raw = None
                try:
                    retry_after_raw = int(e.response.headers.get("Retry-After", "30"))
                except (ValueError, TypeError):
                    retry_after_raw = 30
                wait_time = retry_after_raw or (2 ** attempt)
                logger.warning(
                    f"[API] 触发限流 (429)，等待 {wait_time}s 后重试（第{attempt+1}次）..."
                )
                if attempt < self.max_retries:
                    time.sleep(wait_time)
                else:
                    raise RateLimitError(
                        message=f"限流重试 {self.max_retries} 次后仍然失败",
                        response=e.response,
                        body=e.body,
                    )

            except AuthenticationError:
                logger.error("[API] 认证失败：API Key 无效或已过期")
                raise AuthenticationError(
                    message="API Key 无效或已过期，请检查 .env 中的 DEEPSEEK_API_KEY 配置"
                )

            except APITimeoutError as e:
                logger.warning(f"[API] 请求超时（第{attempt+1}次），重试...")
                if attempt >= self.max_retries:
                    raise

            except APIError as e:
                if 500 <= getattr(e, "status_code", 0) < 600:
                    wait_time = 2 ** attempt
                    logger.warning(
                        f"[API] 服务端错误 ({getattr(e, 'status_code', '?')})，"
                        f"等待 {wait_time}s 后重试..."
                    )
                    if attempt < self.max_retries:
                        time.sleep(wait_time)
                    else:
                        raise
                else:
                    raise

            except Exception as e:
                logger.error(f"[API] 未知错误: {e}")
                raise RuntimeError(f"API 调用遇到未知错误: {e}") from e

        raise RuntimeError(f"API 调用在 {self.max_retries} 次重试后仍然失败")

    def chat_with_history(
        self,
        history: list[dict[str, str]],
        system_prompt: str = "",
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs,
    ) -> str:
        """带系统提示的对话封装，方便 Agent 调用。"""
        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.extend(history)
        return self.chat(messages, temperature=temperature, max_tokens=max_tokens, **kwargs)


def create_client(
    model: str = "deepseek-chat",
    api_key: str = "",
    base_url: str = "https://api.deepseek.com",
    **kwargs,
) -> APIClient:
    """工厂函数：根据模型名自动创建对应的 API Client。"""
    from src.config import get_model_config

    cfg = get_model_config(model)
    key = api_key or cfg.get("api_key", "")
    url = base_url or cfg.get("base_url", "")

    client = APIClient(
        api_key=key,
        base_url=url,
        model=model,
        **kwargs,
    )
    return client
