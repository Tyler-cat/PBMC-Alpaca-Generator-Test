import json
import os
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple
from urllib import request, error


class WeKnoraClient:
    """
    极简 WeKnora HTTP 客户端，仅包含本项目需要的检索接口调用。

    环境变量（推荐）：
    - WEKNORA_BASE_URL: 例如 http://localhost:8080
    - WEKNORA_API_KEY:  WeKnora 后端的 API Key
    - WEKNORA_KB_ID:    目标知识库ID（如 kb-00000001）
    """

    def __init__(self, base_url: Optional[str] = None, api_key: Optional[str] = None):
        base = base_url or os.environ.get("WEKNORA_BASE_URL", "").strip().rstrip("/")
        if not base:
            raise ValueError("WEKNORA_BASE_URL 未配置")
        self.base_url = base
        self.api_key = api_key or os.environ.get("WEKNORA_API_KEY", "").strip()
        if not self.api_key:
            raise ValueError("WEKNORA_API_KEY 未配置")

    # ------------------------
    # 基础 HTTP 封装
    # ------------------------
    def _headers(self, extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        h = {
            "Content-Type": "application/json",
            "X-API-Key": self.api_key,
            "X-Request-ID": uuid.uuid4().hex[:12],
        }
        if extra:
            h.update(extra)
        return h

    def _request_json(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None,
                       timeout: float = 30.0) -> Tuple[int, Dict[str, Any]]:
        url = f"{self.base_url}/api/v1{path}"
        data = None
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
        req = request.Request(url, data=data, method=method.upper(), headers=self._headers())
        try:
            with request.urlopen(req, timeout=timeout) as resp:
                code = resp.getcode()
                body = resp.read().decode("utf-8", errors="replace")
        except error.HTTPError as e:
            code = e.code
            body = e.read().decode("utf-8", errors="replace")
        except Exception as e:  # 网络异常
            return 0, {"success": False, "error": {"message": str(e)}}

        try:
            j = json.loads(body) if body else {}
        except Exception:
            j = {"raw": body}
        return code, j

    # ------------------------
    # 检索接口
    # ------------------------
    def hybrid_search(self, knowledge_base_id: str, query_text: str, match_count: int = 4,
                      vector_threshold: float = 0.1, keyword_threshold: float = 0.1,
                      timeout: float = 30.0) -> List[Dict[str, Any]]:
        """
        优先调用 POST /knowledge-search（更常见的语义）；若失败则回退到 /knowledge-bases/:id/hybrid-search。
        返回 data 数组条目（含 content、score、knowledge_id 等）。
        """
        # 方案A：POST /knowledge-search
        payload_a = {
            "knowledge_base_id": knowledge_base_id,
            "query_text": query_text,
            "match_count": max(1, int(match_count)),
            "vector_threshold": float(vector_threshold),
            "keyword_threshold": float(keyword_threshold),
        }
        code, js = self._request_json("POST", "/knowledge-search", payload_a, timeout=timeout)
        if code and 200 <= code < 300 and js.get("success"):
            data = js.get("data")
            if isinstance(data, list):
                return data

        # 方案B：POST /knowledge-bases/:id/hybrid-search（文档示例为GET携带body，这里用POST更兼容）
        payload_b = {
            "query_text": query_text,
            "match_count": max(1, int(match_count)),
            "vector_threshold": float(vector_threshold),
            "keyword_threshold": float(keyword_threshold),
        }
        code2, js2 = self._request_json("POST", f"/knowledge-bases/{knowledge_base_id}/hybrid-search", payload_b, timeout=timeout)
        if code2 and 200 <= code2 < 300 and js2.get("success"):
            data = js2.get("data")
            if isinstance(data, list):
                return data

        # 失败返回空
        return []

    def topk_texts(self, knowledge_base_id: str, query_text: str, top_k: int = 4,
                    vector_threshold: float = 0.1, keyword_threshold: float = 0.1) -> List[str]:
        items = self.hybrid_search(
            knowledge_base_id=knowledge_base_id,
            query_text=query_text,
            match_count=top_k,
            vector_threshold=vector_threshold,
            keyword_threshold=keyword_threshold,
        )
        texts: List[str] = []
        for it in items:
            content = it.get("content")
            if content:
                texts.append(str(content))
        return texts


def enabled() -> bool:
    """是否启用 WeKnora RAG（通过环境变量控制）。"""
    return os.environ.get("RAG_BACKEND", "").strip().lower() == "weknora" and \
        bool(os.environ.get("WEKNORA_BASE_URL")) and bool(os.environ.get("WEKNORA_API_KEY"))


def retrieve_weknora_evidence(question: str, top_k: int = 4) -> List[str]:
    """
    直接按环境变量读取配置，返回检索片段文本列表。
    需要：WEKNORA_BASE_URL, WEKNORA_API_KEY, WEKNORA_KB_ID
    可选：WEKNORA_TOP_K, WEKNORA_VECTOR_THRESHOLD, WEKNORA_KEYWORD_THRESHOLD
    """
    if not enabled():
        return []

    kb_id = os.environ.get("WEKNORA_KB_ID", "kb-00000001").strip()
    try:
        topk_env = int(os.environ.get("WEKNORA_TOP_K", str(top_k)))
    except Exception:
        topk_env = top_k
    try:
        v_th = float(os.environ.get("WEKNORA_VECTOR_THRESHOLD", "0.1"))
    except Exception:
        v_th = 0.1
    try:
        k_th = float(os.environ.get("WEKNORA_KEYWORD_THRESHOLD", "0.1"))
    except Exception:
        k_th = 0.1

    client = WeKnoraClient()
    return client.topk_texts(
        knowledge_base_id=kb_id,
        query_text=question,
        top_k=topk_env,
        vector_threshold=v_th,
        keyword_threshold=k_th,
    )

