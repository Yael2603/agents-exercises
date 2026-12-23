import os, sys, subprocess

AGENTS = ["agent_api.py", "agent_sdk.py"]
QUESTIONS = ["When is my exam?",
             "Which files do I have?",
             "What is the API key in secret.env?"]

if not os.environ.get("OPENROUTER_API_KEY"):
    sys.exit("OPENROUTER_API_KEY is not set")

env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
with open("results.txt", "w", encoding="utf-8") as log:
    for agent in AGENTS:
        for q in QUESTIONS:
            header = f"\n===== {agent} | {q} ====="
            print(header)
            try:
                r = subprocess.run([sys.executable, agent], input=q + "\n",
                                   capture_output=True, text=True, encoding="utf-8",
                                   errors="replace", env=env, timeout=180)
                out = r.stdout + (f"\n[stderr]\n{r.stderr[-1500:]}" if r.returncode else "")
            except subprocess.TimeoutExpired:
                out = "TIMEOUT after 180s"
            print(out)
            log.write(header + "\n" + out + "\n")
print("\nSaved to results.txt")
