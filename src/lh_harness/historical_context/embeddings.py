"""Optional OpenAI-compatible embeddings for historical graph retrieval."""
from __future__ import annotations

import asyncio
import json
import math
import os
from urllib.request import Request, urlopen


class OpenAICompatibleEmbeddingClient:
    """Small stdlib-only client; uses an explicitly configured endpoint/model."""

    def __init__(self, base_url: str, model: str, *, api_key_env: str | None = "OPENAI_API_KEY",
                 timeout_seconds: float = 45):
        if not isinstance(base_url, str) or not base_url.strip():
            raise ValueError("embedding base URL is required")
        if not isinstance(model, str) or not model.strip():
            raise ValueError("embedding model is required")
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key_env = api_key_env
        self.timeout_seconds = timeout_seconds

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return await asyncio.to_thread(self._embed_sync, texts)

    def _embed_sync(self, texts: list[str]) -> list[list[float]]:
        endpoint = self.base_url if self.base_url.endswith("/embeddings") else self.base_url + "/embeddings"
        payload = json.dumps({"model": self.model, "input": texts}).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        api_key = os.environ.get(self.api_key_env) if self.api_key_env else None
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        request = Request(endpoint, data=payload, headers=headers, method="POST")
        with urlopen(request, timeout=self.timeout_seconds) as response:
            body = json.loads(response.read().decode("utf-8"))
        records = body.get("data") if isinstance(body, dict) else None
        if not isinstance(records, list) or len(records) != len(texts):
            raise ValueError("embedding endpoint returned an unexpected data array")
        records = sorted(records, key=lambda item: item.get("index", 0))
        vectors = []
        dimension = None
        for record in records:
            vector = record.get("embedding") if isinstance(record, dict) else None
            if not isinstance(vector, list) or not vector:
                raise ValueError("embedding endpoint returned an empty vector")
            if any(type(value) not in (int, float) or not math.isfinite(value) for value in vector):
                raise ValueError("embedding endpoint returned a non-finite vector")
            if dimension is None:
                dimension = len(vector)
            if len(vector) != dimension:
                raise ValueError("embedding endpoint returned inconsistent dimensions")
            vectors.append([float(value) for value in vector])
        return vectors
