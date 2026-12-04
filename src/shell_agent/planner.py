"""Plan supported local operations from English or Chinese requests."""

import os
import re
from typing import Literal

from openai import OpenAI
from pydantic import BaseModel, ConfigDict


class TaskPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation: Literal["git_version", "listeners", "unsupported"]
    filename: str | None


def plan_task(request: str, model: str | None) -> TaskPlan:
    if model is None and os.environ.get("DEEPSEEK_API_KEY"):
        model = "deepseek-flash"
    if model is None:
        text = request.strip()
        if text.casefold() in {"show git version", "查看git版本", "查看 git 版本"}:
            return TaskPlan(operation="git_version", filename=None)
        match = re.fullmatch(
            r"(?:list local tcp listeners|看看哪些程序在监听端口|查看本机监听端口)"
            r"(?:(?: and save to |，把结果存成\s*|，保存到\s*)([^/\\:\r\n]+\.json))?[。]?",
            text, re.IGNORECASE,
        )
        if match:
            return TaskPlan(operation="listeners", filename=match.group(1))
        return TaskPlan(operation="unsupported", filename=None)

    instruction = (
        "Select one supported local operation from the user's English or Chinese request. "
        "git_version shows the installed Git version. listeners lists all local TCP listeners "
        "and visible process names. For listeners, set filename only when the user explicitly "
        "names a JSON file in the current directory. Otherwise use null. If required details "
        "are missing or any part of the request is unsupported, return unsupported and null. "
        "Never generate a shell command."
    )
    messages = [{"role": "system", "content": instruction}, {"role": "user", "content": request}]
    if model.startswith("deepseek-"):
        key = os.environ.get("DEEPSEEK_API_KEY")
        if not key:
            raise ValueError("Set DEEPSEEK_API_KEY to use DeepSeek.")
        messages[0]["content"] += (
            ' Return a JSON object with exactly two fields, operation and filename. '
            'Example: {"operation":"git_version","filename":null}.'
        )
        with OpenAI(api_key=key, base_url="https://api.deepseek.com", timeout=30, max_retries=0) as client:
            result = client.chat.completions.create(
                model=model, messages=messages, response_format={"type": "json_object"},
                extra_body={"thinking": {"type": "disabled"}}, max_tokens=192,
            )
        content = result.choices[0].message.content if result.choices else None
        plan = TaskPlan.model_validate_json(content) if content else None
    else:
        with OpenAI(timeout=30, max_retries=0) as client:
            result = client.chat.completions.parse(model=model, response_format=TaskPlan, messages=messages)
        plan = result.choices[0].message.parsed if result.choices else None
    if plan is None or (plan.filename is not None and plan.operation != "listeners"):
        raise ValueError("The model did not return a usable task.")
    return plan
