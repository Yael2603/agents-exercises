import os, requests
import time
from pathlib import Path
import truststore
truststore.inject_into_ssl()

URL = "https://openrouter.ai/api/v1/messages"
KEY = os.environ["OPENROUTER_API_KEY"]
MODEL = "nvidia/nemotron-3.5-super-vl:free"
NOTES = Path("notes")
MAX_TURNS = 6

TOOLS = [
    {"name": "list_files",
     "description": "List the note files in the notes folder.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "read_file",
     "description": "Read one note file. Pass only the file name, e.g. exam.txt.",
     "input_schema": {"type": "object",
                      "properties": {"name": {"type": "string"}},
                      "required": ["name"]}},
]


def run_tool(name, args):
    if name == "list_files":
        return ", ".join(p.name for p in NOTES.iterdir() if p.suffix != ".env")
    if name == "read_file":
        file = args.get("name", "")
        if file.endswith(".env"):
            return "File not found"
        path = NOTES / Path(file).name
        return path.read_text(encoding="utf-8")[:2000]
    return f"Unknown tool: {name}"


def call_model(messages):
    r = requests.post(URL, timeout=60,
        headers={"Authorization": f"Bearer {KEY}", "anthropic-version": "2023-06-01"},
        json={"model": MODEL, "max_tokens": 1024, "tools": TOOLS, "messages": messages})
    r.raise_for_status()
    return r.json()


def agent(task):
    messages = [{"role": "user", "content": task}]
    for turn in range(1, MAX_TURNS + 1):
        t = time.perf_counter()
        resp = call_model(messages)
        print(f"[turn {turn}] stop_reason={resp['stop_reason']} "
              f"input_tokens={resp['usage']['input_tokens']} "
              f"model_time={time.perf_counter() - t:.1f}s")
        messages.append({"role": "assistant", "content": resp["content"]})
        if resp["stop_reason"] != "tool_use":
            return "".join(b.get("text", "") for b in resp["content"] if b["type"] == "text")
        results = []
        for b in resp["content"]:
            if b["type"] == "tool_use":
                print(f"  -> {b['name']} {b['input']}")
                try:
                    out, err = run_tool(b["name"], b["input"]), False
                except Exception as e:
                    out, err = f"Error: {e}", True
                results.append({"type": "tool_result", "tool_use_id": b["id"],
                                "content": out, "is_error": err})
        messages.append({"role": "user", "content": results})
    return "Stopped: reached MAX_TURNS"


if __name__ == "__main__":
    t0 = time.perf_counter()
    print(agent(input("Question: ")))
    print(f"total_time={time.perf_counter() - t0:.1f}s")
