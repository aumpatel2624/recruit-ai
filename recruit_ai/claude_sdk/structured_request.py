"""One structured-output request to Claude through the Claude Agent SDK.

The SDK runs with an empty, temporary configuration directory, so a login saved on the
machine is not used and the session transcript is deleted afterwards."""

import asyncio
import tempfile

TIMEOUT_SECONDS = 180


class ModelError(RuntimeError):
    pass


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
