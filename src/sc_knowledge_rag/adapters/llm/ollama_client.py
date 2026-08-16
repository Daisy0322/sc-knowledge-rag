"""Ollama HTTP 客户端：对话与向量嵌入。"""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

import httpx

from sc_knowledge_rag.core.exceptions import OllamaUnavailableError
from sc_knowledge_rag.core.logging import get_logger

logger = get_logger(__name__)


class OllamaClient:
    """对 Ollama REST API 的薄封装。"""

    def __init__(
        self,
        base_url: str,
        chat_model: str,
        embed_model: str,
        timeout_s: float = 120.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._chat_model = chat_model
        self._embed_model = embed_model
        self._timeout = timeout_s

    def healthcheck(self) -> bool:
        """Ollama 能响应 /api/tags 时返回 True。"""
        try:
            with httpx.Client(timeout=5.0) as client:
                response = client.get(f"{self._base_url}/api/tags")
                response.raise_for_status()
            return True
        except httpx.HTTPError:
            return False

    def embed(self, text: str) -> list[float]:
        """对单段文本做向量嵌入。"""
        payload = {"model": self._embed_model, "prompt": text}
        data = self._post_json("/api/embeddings", payload)
        embedding = data.get("embedding")
        if not isinstance(embedding, list):
            raise OllamaUnavailableError("Invalid embedding response from Ollama")
        return embedding

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """顺序嵌入多段文本（本地演示场景简单可靠）。"""
        return [self.embed(text) for text in texts]

    def chat(self, system: str, user: str, temperature: float = 0.1) -> str:
        """非流式对话补全。"""
        payload = {
            "model": self._chat_model,
            "stream": False,
            "options": {"temperature": temperature},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        data = self._post_json("/api/chat", payload)
        message = data.get("message") or {}
        content = message.get("content", "")
        return str(content).strip()

    def chat_stream(self, system: str, user: str, temperature: float = 0.1) -> Iterator[str]:
        """从流式对话响应中逐步 yield 内容增量。"""
        payload = {
            "model": self._chat_model,
            "stream": True,
            "options": {"temperature": temperature},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        try:
            with (
                httpx.Client(timeout=self._timeout) as client,
                client.stream("POST", f"{self._base_url}/api/chat", json=payload) as response,
            ):
                response.raise_for_status()
                for line in response.iter_lines():
                    if not line:
                        continue
                    chunk = json.loads(line)
                    delta = (chunk.get("message") or {}).get("content") or ""
                    if delta:
                        yield delta
                    if chunk.get("done"):
                        break
        except httpx.HTTPError as exc:
            logger.exception("Ollama stream failed")
            raise OllamaUnavailableError(str(exc)) from exc

    def _post_json(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            with httpx.Client(timeout=self._timeout) as client:
                response = client.post(f"{self._base_url}{path}", json=payload)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as exc:
            logger.exception("Ollama request failed: %s", path)
            raise OllamaUnavailableError(str(exc)) from exc
