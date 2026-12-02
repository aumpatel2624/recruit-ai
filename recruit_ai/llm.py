"""One structured-output request to Claude through the Claude Agent SDK, with a response cache.

Credentials come only from the environment: CLAUDE_CODE_OAUTH_TOKEN (made with
`claude setup-token`) or ANTHROPIC_API_KEY. Nothing here asks anyone to log in,
and no credential is stored or logged. The SDK runs with an empty, temporary
configuration directory, so a login saved on the machine is not used and the
session transcript is deleted afterwards.
"""

import asyncio
import hashlib
import json
import os
import tempfile
import time

CREDENTIAL_ENV = ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY")
SECRET_ENV = (*CREDENTIAL_ENV, "ANTHROPIC_AUTH_TOKEN")
TIMEOUT_SECONDS = 180


class CredentialError(RuntimeError):
    pass


class ModelError(RuntimeError):
    pass


def require_credential(user):
    if not any(os.environ.get(n) for n in CREDENTIAL_ENV):
        raise CredentialError(
            f"{user} needs CLAUDE_CODE_OAUTH_TOKEN (from `claude setup-token`) "
            "or ANTHROPIC_API_KEY in the environment")


def scrub(text):
    """Remove credential values from a message before it is shown or stored."""
    for name in SECRET_ENV:
        value = os.environ.get(name)
        if value:
            text = text.replace(value, "[credential]")
    return text


async def _query(prompt, model, system, schema, effort):
    from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

    with tempfile.TemporaryDirectory(prefix="recruit-ai-claude-") as scratch:
        options = ClaudeAgentOptions(
            model=model, system_prompt=system, tools=[], max_turns=3, permission_mode="dontAsk",
            effort=effort, setting_sources=[], strict_mcp_config=True, cwd=scratch,
            env={"CLAUDE_CONFIG_DIR": scratch, "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"},
            output_format={"type": "json_schema", "schema": schema},
        )
        result = None
        async for message in query(prompt=prompt, options=options):  # read to the end
            if isinstance(message, ResultMessage):
                result = message
    if result is None or result.is_error or not isinstance(result.structured_output, dict):
        reason = "no result" if result is None else (
            f"{result.subtype}, status {result.api_error_status}: {str(result.result)[:200]}")
        raise ModelError(reason)
    return result


def request(prompt, model, system, schema, effort):
    """One request with no tools. Returns (data, usage, cost in USD or None).
    The cost is the SDK's own estimate."""
    result = asyncio.run(asyncio.wait_for(
        _query(prompt, model, system, schema, effort), TIMEOUT_SECONDS))
    return result.structured_output, result.usage or {}, result.total_cost_usd


def tokens(usage):
    """(input tokens including cache writes and reads, output tokens)."""
    used_in = sum(usage.get(k) or 0 for k in (
        "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return used_in, usage.get("output_tokens") or 0


class Cache:
    """Model answers stored under a hash of everything that shapes them."""

    def __init__(self, directory):
        self.directory = directory

    def path(self, *parts):
        key = json.dumps(parts, sort_keys=True)
        return self.directory / f"{hashlib.sha256(key.encode()).hexdigest()}.json"

    def read(self, path):
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    def write(self, path, entry):
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(".tmp")
        partial.write_text(json.dumps(entry), encoding="utf-8")
        os.replace(partial, path)


def timed(call):
    """(result, seconds) of a call."""
    started = time.monotonic()
    result = call()
    return result, time.monotonic() - started
