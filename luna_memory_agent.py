#!/usr/bin/env python3
"""Door V The Workbench: coding agent with a memory tool.

The agent (0gm-2.0) must call the `recall_project_decision` tool before
specifying the /focus feature of the Luna chat CLI. Executing that tool is a
fresh-session ask to 0GM-2.0 memory (no history), so the answer comes from
what was saved on Door III, not from this conversation. Every API call goes
through the registered connector helper with the campaign header
X-0G-Source-Id: advent-of-0g; the raw API key never leaves the vault, which
is why the 0gm-memory MCP binary (needs the raw key in an env var) is not
run directly here.
"""
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HELPER = Path.home() / "workspace/custom-connectors/custom.zero-gravity-pc/bin/og_pc.py"
HERE = Path(__file__).resolve().parent
MODEL = "0gm-2.0"
SOURCE_ID = "advent-of-0g"

transcript = {
    "door": "V The Workbench",
    "date": "2026-12-28",
    "agent": "Luna coding agent (Other) with recall_project_decision memory tool",
    "api_model": MODEL,
    "api_source_id": SOURCE_ID,
    "steps": [],
}


def save():
    (HERE / "door-5-transcript.json").write_text(
        json.dumps(transcript, indent=2, ensure_ascii=False) + "\n"
    )


def chat(name, payload, stream=False, attempts=5):
    last = None
    for i in range(1, attempts + 1):
        cmd = [sys.executable, str(HELPER), "chat", "--source-id", SOURCE_ID]
        if stream:
            cmd.append("--stream")
        try:
            proc = subprocess.run(
                cmd, input=json.dumps(payload), capture_output=True,
                text=True, timeout=300,
            )
            out = json.loads(proc.stdout)
            last = out
            if out.get("status") == 200:
                transcript["steps"].append(
                    {"step": name, "attempt": i, "status": 200,
                     "request": payload, "response": out["result"]}
                )
                save()
                print(f"[{name}] 200 on attempt {i}")
                return out["result"]
            print(f"[{name}] attempt {i}: status {out.get('status')}")
        except Exception as e:  # router drops idle connections sometimes
            last = {"error": repr(e)}
            print(f"[{name}] attempt {i}: {e!r}")
        time.sleep(3)
    transcript["steps"].append({"step": name, "failed": last})
    save()
    raise SystemExit(f"{name} failed after {attempts} attempts: {last}")


def content(result):
    return result["choices"][0]["message"].get("content") or ""


# 1) Campaign-header ask for today, exactly as the door dialog suggests.
ask_today = chat(
    "ask_what_did_i_save_today",
    {"model": MODEL,
     "messages": [{"role": "user", "content": "what did I save today?"}]},
    stream=True,
)
print("ASK TODAY:", content(ask_today)[:600])

# 2) Coding agent must use the memory tool before specifying /focus.
tools = [{
    "type": "function",
    "function": {
        "name": "recall_project_decision",
        "description": (
            "Recall an earlier project decision from long-term 0GM-2.0 memory. "
            "Use this before designing or changing a feature we already decided on."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "question": {"type": "string",
                             "description": "The specific decision to recall."}
            },
            "required": ["question"],
        },
    },
}]
messages = [
    {"role": "system", "content": (
        "You are Luna, Deni's coding agent, working on his Luna chat CLI. "
        "You have long-term memory through the recall_project_decision tool. "
        "Before specifying any feature we already decided on, you MUST call "
        "that tool and use the earlier decision from memory instead of guessing."
    )},
    {"role": "user", "content": (
        "Door V, The Workbench: write the implementation spec for the /focus "
        "command in my Luna chat CLI. First recall from memory what we "
        "earlier decided the Focus Card should contain, then give a short "
        "spec that applies that exact earlier decision."
    )},
]
first = chat(
    "agent_tool_decision",
    {"model": MODEL, "messages": messages, "tools": tools,
     "tool_choice": "auto"},
)
msg = first["choices"][0]["message"]
tool_calls = msg.get("tool_calls") or []
print("TOOL CALLS:", json.dumps(tool_calls)[:600])
if not tool_calls:
    # One forced retry so the transcript still proves tool use.
    first = chat(
        "agent_tool_decision_forced",
        {"model": MODEL, "messages": messages, "tools": tools,
         "tool_choice": {"type": "function",
                         "function": {"name": "recall_project_decision"}}},
    )
    msg = first["choices"][0]["message"]
    tool_calls = msg.get("tool_calls") or []
    print("TOOL CALLS (forced):", json.dumps(tool_calls)[:600])
if not tool_calls:
    raise SystemExit("model returned no tool call; transcript saved")

# 3) Execute the tool: fresh-session memory ask, no conversation history.
call = tool_calls[0]
args = json.loads(call["function"].get("arguments") or "{}")
question = args.get("question") or (
    "What did we decide the /focus Focus Card in my Luna chat app should "
    "contain? Quote the exact words and include the date."
)
if "quote" not in question.lower():
    question += " Quote the exact words from memory and include the date."
recall = chat(
    "tool_recall_project_decision_fresh_ask",
    {"model": MODEL,
     "messages": [{"role": "user", "content": question}]},
    stream=True,
)
recall_text = content(recall)
print("RECALL:", recall_text[:800])

# 4) Agent applies the recalled decision.
messages2 = messages + [
    {"role": "assistant", "content": msg.get("content"),
     "tool_calls": tool_calls},
    {"role": "tool", "tool_call_id": call.get("id", "call_1"),
     "content": recall_text},
]
final = chat(
    "agent_final_spec",
    {"model": MODEL, "messages": messages2, "tools": tools},
    stream=False,
)
final_text = content(final)
print("FINAL SPEC:", final_text[:1200])

transcript["summary"] = {
    "ask_today_answer": content(ask_today),
    "tool_called": call["function"]["name"],
    "tool_question": question,
    "recall_answer": recall_text,
    "final_spec": final_text,
    "finished_at_utc": datetime.now(timezone.utc).isoformat(),
}
save()

# Append the Door V exchange to the shared conversation log.
log = HERE.parent / "data" / "log.jsonl"
ts = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
with log.open("a") as f:
    f.write(json.dumps({"role": "user", "content": messages[1]["content"],
                        "timestamp": ts, "door": "V The Workbench"}) + "\n")
    f.write(json.dumps({"role": "assistant", "content": final_text,
                        "timestamp": ts, "door": "V The Workbench"}) + "\n")
print("DONE, transcript:", HERE / "door-5-transcript.json")
