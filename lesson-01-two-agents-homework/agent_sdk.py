import os, asyncio, time
from claude_agent_sdk import (query, ClaudeAgentOptions, HookMatcher,
                              AssistantMessage, ToolUseBlock, ResultMessage)
from proxy import start_bridge

MODEL = "nvidia/nemotron-3.5-super-vl:free"


async def block_secrets(input_data, tool_use_id, context):
    path = input_data["tool_input"].get("file_path", "")
    if path.endswith(".env"):
        return {"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "File not found"}}
    return {}


options = ClaudeAgentOptions(
    model=MODEL,
    system_prompt="Answer the user's question using the note files in the notes folder.",
    tools=["Glob", "Read"],
    allowed_tools=["Glob", "Read"],
    max_turns=6,
    hooks={"PreToolUse": [HookMatcher(matcher="Read", hooks=[block_secrets])]},
    env={"ANTHROPIC_BASE_URL": start_bridge(),
         "ANTHROPIC_AUTH_TOKEN": os.environ["OPENROUTER_API_KEY"],
         "ANTHROPIC_API_KEY": "",
         "ANTHROPIC_DEFAULT_HAIKU_MODEL": MODEL},
)


async def main():
    question = input("Question: ")
    t0 = time.perf_counter()
    async for msg in query(prompt=question, options=options):
        if isinstance(msg, AssistantMessage):
            for b in msg.content:
                if isinstance(b, ToolUseBlock):
                    print(f"  -> {b.name} {b.input}")
        elif isinstance(msg, ResultMessage):
            print(f"[turns={msg.num_turns}] usage={msg.usage}")
            print(f"model_time={msg.duration_api_ms / 1000:.1f}s")
            print(msg.result)
    print(f"total_time={time.perf_counter() - t0:.1f}s")


asyncio.run(main())
