"""Optional LLM enhancement layer.

Works with any OpenAI-compatible endpoint (DeepSeek / Qwen / OpenAI / ...).
Without an API key everything falls back to the rule engine, so the project
runs fully offline. The LLM only polishes wording; scoring stays explainable.
"""

from __future__ import annotations

import json
import os
import urllib.request


def llm_available() -> bool:
    return bool(os.environ.get("LLM_API_KEY"))


def chat(prompt: str, system: str = "你是一名求职顾问，回答简洁、具体、不编造经历。") -> str | None:
    api_key = os.environ.get("LLM_API_KEY")
    if not api_key:
        return None
    base = os.environ.get("LLM_BASE_URL", "https://api.deepseek.com/v1").rstrip("/")
    model = os.environ.get("LLM_MODEL", "deepseek-chat")
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": prompt}],
        "temperature": 0.4,
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{base}/chat/completions", data=payload,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {api_key}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return None  # never let the optional layer break the core flow


def polish_greeting(greeting: str, job_text: str) -> str:
    polished = chat(
        "把下面这段求职打招呼文案改得更自然、更贴合岗位，保留真实信息，"
        f"不要编造经历，控制在150字内。\n岗位描述：{job_text[:800]}\n原文：{greeting}")
    return polished or greeting
