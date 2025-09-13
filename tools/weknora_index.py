#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
将 ./papers 目录下的 .txt 文件上传到 WeKnora 知识库，触发其内部动态分块与向量索引构建。

前置：
- 已启动 WeKnora，并在其 Web UI/初始化向导中完成模型配置
- 已具备 API Key 与目标知识库ID

环境变量：
- RAG_BACKEND=weknora  （可选，仅用于与主流程保持一致）
- WEKNORA_BASE_URL      例如 http://localhost:8080
- WEKNORA_API_KEY       从 WeKnora "租户"/初始化中获取
- WEKNORA_KB_ID         例如 kb-00000001

用法：
- python tools/weknora_index.py             # 逐一上传 papers/*.txt
- python tools/weknora_index.py --list      # 列出知识库已存在的知识条目

注意：
- 该脚本仅依赖标准库；若上传失败，请检查 WeKnora 端日志与权限配置。
"""

import os
import sys
import json
from pathlib import Path
from typing import Dict, Any, List, Tuple
from urllib import request as urlrequest, error as urlerror

ROOT = Path(__file__).resolve().parents[1]
PAPERS_DIR = ROOT / "papers"


def _headers(api_key: str, content_type: str) -> Dict[str, str]:
    return {
        "X-API-Key": api_key,
        "Content-Type": content_type,
    }


def _request_json(method: str, base_url: str, path: str, api_key: str, body: bytes, content_type: str) -> Tuple[int, Dict[str, Any]]:
    url = f"{base_url.rstrip('/')}/api/v1{path}"
    req = urlrequest.Request(url, data=body, method=method.upper(), headers=_headers(api_key, content_type))
    try:
        with urlrequest.urlopen(req, timeout=60) as resp:
            code = resp.getcode()
            data = resp.read().decode("utf-8", errors="replace")
    except urlerror.HTTPError as e:
        code = e.code
        data = e.read().decode("utf-8", errors="replace")
    except Exception as e:
        return 0, {"success": False, "error": {"message": str(e)}}
    try:
        return code, json.loads(data) if data else {}
    except Exception:
        return code, {"raw": data}


def _encode_multipart(fields: Dict[str, str], files: List[Tuple[str, str, bytes]]) -> Tuple[bytes, str]:
    """手工构造 multipart/form-data 请求体。
    fields: 普通字段 (name -> value)
    files:  文件字段列表 (fieldname, filename, content)
    返回: (body_bytes, content_type_header)
    """
    boundary = "----WebKitFormBoundary" + os.urandom(8).hex()
    crlf = "\r\n"
    parts: List[bytes] = []

    for name, value in fields.items():
        parts.append((f"--{boundary}{crlf}"f"Content-Disposition: form-data; name=\"{name}\"{crlf}{crlf}{value}{crlf}").encode("utf-8"))

    for field, filename, content in files:
        header = (
            f"--{boundary}{crlf}"
            f"Content-Disposition: form-data; name=\"{field}\"; filename=\"{filename}\"{crlf}"
            f"Content-Type: text/plain; charset=utf-8{crlf}{crlf}"
        )
        parts.append(header.encode("utf-8"))
        parts.append(content)
        parts.append(crlf.encode("utf-8"))

    parts.append((f"--{boundary}--{crlf}").encode("utf-8"))
    body = b"".join(parts)
    ctype = f"multipart/form-data; boundary={boundary}"
    return body, ctype


def list_knowledge(base_url: str, api_key: str, kb_id: str) -> List[Dict[str, Any]]:
    # 这里使用 page_size 大一点，简化实现
    params = "?page_size=1000&page=1"
    req = urlrequest.Request(
        f"{base_url.rstrip('/')}/api/v1/knowledge-bases/{kb_id}/knowledge{params}",
        headers={"X-API-Key": api_key, "Content-Type": "application/json"},
        method="GET",
    )
    try:
        with urlrequest.urlopen(req, timeout=30) as resp:
            code = resp.getcode()
            data = resp.read().decode("utf-8", errors="replace")
    except urlerror.HTTPError as e:
        code = e.code
        data = e.read().decode("utf-8", errors="replace")
    except Exception as e:
        print(f"[ERR] list_knowledge failed: {e}")
        return []
    try:
        js = json.loads(data)
    except Exception:
        js = {"raw": data}
    if code >= 200 and code < 300 and js.get("success"):
        return js.get("data") or []
    return []


def upload_file(base_url: str, api_key: str, kb_id: str, filepath: Path) -> bool:
    content = filepath.read_bytes()
    fields = {"enable_multimodel": "true"}
    files = [("file", filepath.name, content)]
    body, content_type = _encode_multipart(fields, files)
    code, js = _request_json("POST", base_url, f"/knowledge-bases/{kb_id}/knowledge/file", api_key, body, content_type)
    if code >= 200 and code < 300 and js.get("success"):
        return True
    print(f"[WARN] 上传失败: {filepath.name} code={code} resp={js}")
    return False


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Upload papers/*.txt to WeKnora knowledge base")
    parser.add_argument("--list", action="store_true", help="仅列出知识库中已有条目")
    args = parser.parse_args()

    base = os.environ.get("WEKNORA_BASE_URL", "").strip()
    api_key = os.environ.get("WEKNORA_API_KEY", "").strip()
    kb_id = os.environ.get("WEKNORA_KB_ID", "kb-00000001").strip()

    if not base or not api_key:
        print("[ERR] 缺少 WEKNORA_BASE_URL / WEKNORA_API_KEY 环境变量")
        return 2

    if args.list:
        items = list_knowledge(base, api_key, kb_id)
        print(f"知识库 {kb_id} 中已有 {len(items)} 条目：")
        for it in items:
            name = it.get("title") or it.get("knowledge_title") or it.get("filename") or it.get("id")
            print("-", name)
        return 0

    if not PAPERS_DIR.exists():
        print(f"[ERR] 目录不存在: {PAPERS_DIR}")
        return 2

    existing = list_knowledge(base, api_key, kb_id)
    existing_names = set()
    for it in existing:
        nm = str(it.get("knowledge_title") or it.get("filename") or it.get("title") or "").strip()
        if nm:
            existing_names.add(nm)

    count = 0
    for p in sorted(PAPERS_DIR.glob("*.txt")):
        if p.name in existing_names:
            print(f"[SKIP] 已存在: {p.name}")
            continue
        ok = upload_file(base, api_key, kb_id, p)
        if ok:
            count += 1
            print(f"[OK] 上传成功: {p.name}")

    print(f"完成。新上传: {count} 个")
    return 0


if __name__ == "__main__":
    sys.exit(main())

