#!/usr/bin/env python3
"""Door VI The Reindeer Stables: function-calling tools that use memory.

Tools given to Luna (0gm-2.0):
1. add_to_gift_list (the starter-kit example tool) -> data/gifts.json
2. fetch_memory_plan (my own tool) -> fresh-session 0GM-2.0 recall of what
   Luna remembers about Deni, saved to data/memory_plans.json

The agent must fetch from memory first, then add a gift based on what it
remembered. Every API call goes through the registered connector helper
with the campaign header X-0G-Source-Id: advent-of-0g; the raw API key
never leaves the vault.
"""
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HELPER = Path.home() / "workspace/custom-connectors/custom.zero-gravity-pc/bin/og_pc.py"
HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
MODEL = "0gm-2.0"
SOURCE_ID = "advent-of-0g"

transcript = {
    "door": "VI The Reindeer Stables",
    "date": "2026-12-29",
    "agent": "Luna with add_to_gift_list + fetch_memory_plan (own tool)",
    "api_model": MODEL,
    "api_source_id": SOURCE_ID,
    "steps": [],
    "tool_executions": [],
}


def save():
    (HERE / "door-6-transcript.json").write_text(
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
                print(f"[{name}] 200 on attempt {i}", flush=True)
                return out["result"]
            print(f"[{name}] attempt {i}: status {out.get('status')}", flush=True)
        except Exception as e:
            last = {"error": repr(e)}
            print(f"[{name}] attempt {i}: {e!r}", flush=True)
        time.sleep(3)
    transcript["steps"].append({"step": name, "failed": last})
    save()
    raise SystemExit(f"{name} failed after {attempts} attempts: {last}")


def content(result):
    return result["choices"][0]["message"].get("content") or ""


def read_json(path):
    return json.loads(path.read_text()) if path.exists() else []


def run_tool(name, raw_args):
    args = json.loads(raw_args or "{}")
    if name == "add_to_gift_list":
        item = args.get("item") or args.get("gift")
        for_whom = args.get("forWhom") or args.get("person") or "Deni"
        if not item:
            return json.dumps({"ok": False, "error": "item is required"})
        gifts = read_json(DATA / "gifts.json")
        gifts.append({"item": item, "forWhom": for_whom,
                      "added": datetime.now(timezone.utc).isoformat()})
        DATA.mkdir(parents=True, exist_ok=True)
        (DATA / "gifts.json").write_text(json.dumps(gifts, indent=2) + "\n")
        result = {"ok": True, "count": len(gifts),
                  "list": [f"{g['forWhom']}: {g['item']}" for g in gifts]}
    elif name == "fetch_memory_plan":
        topic = args.get("topic") or "my Christmas wish"
        question = (
            f"What do you remember about {topic}? Quote the exact words "
            "from memory and include the date. Keep it brief."
        )
        recall = chat(
            "tool_fetch_memory_plan_fresh_ask",
            {"model": MODEL,
             "messages": [{"role": "user", "content": question}]},
            stream=True,
        )
        recall_text = content(recall)
        plans = read_json(DATA / "memory_plans.json")
        plans.append({"topic": topic, "question": question,
                      "recalled": recall_text,
                      "fetched": datetime.now(timezone.utc).isoformat()})
        DATA.mkdir(parents=True, exist_ok=True)
        (DATA / "memory_plans.json").write_text(
            json.dumps(plans, indent=2, ensure_ascii=False) + "\n")
        result = {"ok": True, "topic": topic, "recalled_from_memory": recall_text}
    else:
        result = {"ok": False, "error": f"unknown tool {name}"}
    transcript["tool_executions"].append(
        {"tool": name, "arguments": args, "result": result})
    save()
    print(f"  [tool] {name}({raw_args}) -> {json.dumps(result)[:400]}", flush=True)
    return json.dumps(result, ensure_ascii=False)


tools = [
    {"type": "function", "function": {
        "name": "add_to_gift_list",
        "description": "Add a gift idea for a person to the user's gift list.",
        "parameters": {"type": "object", "properties": {
            "item": {"type": "string", "description": "The gift idea"},
            "forWhom": {"type": "string", "description": "Who the gift is for"},
        }, "required": ["item"]},
    }},
    {"type": "function", "function": {
        "name": "fetch_memory_plan",
        "description": (
            "Fetch what Luna remembers about a topic from long-term 0GM-2.0 "
            "memory and save it as a plan note. Use this before choosing a "
            "gift or next step, so the choice is based on memory, not a guess."
        ),
        "parameters": {"type": "object", "properties": {
            "topic": {"type": "string",
                      "description": "What to recall, e.g. my Christmas wish"},
        }, "required": ["topic"]},
    }},
]

messages = [
    {"role": "system", "content": (
        "You are Luna, Deni's personal agent. You have two tools: "
        "fetch_memory_plan (your long-term memory) and add_to_gift_list. "
        "When asked to pick a gift based on memory, FIRST call "
        "fetch_memory_plan alone and wait for its result; only then call "
        "add_to_gift_list with a gift that fits what you remembered. "
        "Do not call both tools in the same turn."
    )},
    {"role": "user", "content": (
        "Door VI, The Reindeer Stables: I want a New Year gift idea that "
        "fits me. First fetch from your memory what my Christmas wish was, "
        "then add one fitting gift for me to the gift list with "
        "add_to_gift_list, and finally tell me briefly what you remembered "
        "and what gift you added."
    )},
]

called = []
final_text = ""
for step in range(1, 7):
    result = chat(f"agent_turn_{step}",
                  {"model": MODEL, "messages": messages, "tools": tools,
                   "tool_choice": "auto"})
    msg = result["choices"][0]["message"]
    tool_calls = msg.get("tool_calls") or []
    messages.append({"role": "assistant", "content": msg.get("content"),
                     **({"tool_calls": tool_calls} if tool_calls else {})})
    if not tool_calls:
        final_text = msg.get("content") or ""
        if "fetch_memory_plan" in called and "add_to_gift_list" in called:
            break
        # Nudge once for whichever tool is still missing.
        missing = [t for t in ("fetch_memory_plan", "add_to_gift_list")
                   if t not in called]
        print(f"final without {missing}; nudging", flush=True)
        messages.append({"role": "user", "content": (
            f"You still have not called {' and '.join(missing)}. "
            "Call it now before finishing.")})
        continue
    for call in tool_calls:
        fname = call["function"]["name"]
        called.append(fname)
        tool_result = run_tool(fname, call["function"].get("arguments"))
        messages.append({"role": "tool",
                         "tool_call_id": call.get("id", "call_1"),
                         "content": tool_result})

print("TOOLS CALLED:", called)
print("FINAL:", final_text[:1200])
if "fetch_memory_plan" not in called or "add_to_gift_list" not in called:
    raise SystemExit(f"missing tool call; called={called}, transcript saved")

transcript["summary"] = {
    "tools_called_in_order": called,
    "gifts": read_json(DATA / "gifts.json"),
    "memory_plans": read_json(DATA / "memory_plans.json"),
    "final_answer": final_text,
    "finished_at_utc": datetime.now(timezone.utc).isoformat(),
}
save()

log = DATA / "log.jsonl"
ts = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
with log.open("a") as f:
    f.write(json.dumps({"role": "user", "content": messages[1]["content"],
                        "timestamp": ts, "door": "VI The Reindeer Stables"}) + "\n")
    f.write(json.dumps({"role": "assistant", "content": final_text,
                        "timestamp": ts, "door": "VI The Reindeer Stables"}) + "\n")
print("DONE, transcript:", HERE / "door-6-transcript.json")
