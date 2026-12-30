#!/usr/bin/env python3
"""Luna — a small multi-turn chat CLI for Advent of 0G Door II (The Toy Factory).

Custom feature: the Focus Card. Ask for "/focus" and Luna ends with one
priority plus the next tiny step, drawn from the conversation so far.
Every turn is appended to ../data/log.jsonl and the whole history is
sent on every call. API access goes through the registered helper,
which holds the credential; no key lives in this file.
"""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HELPER = Path.home() / "workspace/custom-connectors/custom.zero-gravity-pc/bin/og_pc.py"
LOG = Path(__file__).resolve().parent.parent / "data" / "log.jsonl"

SYSTEM_PROMPT = (
    "You are Luna, Deni's cheerful project companion, built for Advent of 0G "
    "Door II. You keep track of his projects: learning bug bounty, a fan-made "
    "12-episode anime season, and short-form explainer videos. Reply warmly "
    "and briefly (at most 60 words). Your special feature is the Focus Card: "
    "when Deni says /focus, give exactly one priority for today and one tiny "
    "next step, based on this conversation."
)

MESSAGES = [{"role": "system", "content": SYSTEM_PROMPT}]


def log_turn(role, content):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "role": role,
        "content": content,
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "door": "II The Toy Factory",
    }
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def say(text):
    MESSAGES.append({"role": "user", "content": text})
    log_turn("user", text)
    # No max_tokens cap: a cap truncated replies to empty content on Door I.
    payload = {"model": "0gm-2.0", "messages": MESSAGES}
    proc = subprocess.run(
        [sys.executable, str(HELPER), "chat", "--source-id", "advent-of-0g"],
        input=json.dumps(payload), capture_output=True, text=True, timeout=240,
    )
    out = json.loads(proc.stdout)
    if out.get("status") != 200:
        raise RuntimeError(f"API status {out.get('status')}: {str(out.get('result'))[:500]}")
    reply = out["result"]["choices"][0]["message"]["content"].strip()
    MESSAGES.append({"role": "assistant", "content": reply})
    log_turn("assistant", reply)
    return reply, out["result"].get("usage"), out["result"].get("billing")


CONVERSATION = [
    "Merry Christmas, Luna! This is Door II, The Toy Factory — your first "
    "version as my own little chat app. Introduce yourself and your Focus "
    "Card feature in one or two sentences.",
    "First project to track: I am a total beginner at bug bounty. I finished "
    "all 13 PortSwigger Access Control labs and I am now testing Shopify on "
    "my own dev store, hoping for my first valid paid report.",
    "Second project: a fan-made 12-episode anime season, 16 shots per "
    "episode with English voice-over. Episodes 11-12 are animated; "
    "Episodes 1-2 still need true re-animation.",
    "Third project: short-form explainer videos with anti-template topics, "
    "a clear opening hook, and a comment call-to-action. I communicate in "
    "Indonesian, so keep my video ideas sharp and simple.",
    "/focus — give me my Focus Card for today based on everything above: "
    "one priority and one tiny next step. This conversation is logged to "
    "data/log.jsonl so tomorrow's door can turn it into memory.",
]


def main():
    results = []
    for text in CONVERSATION:
        reply, usage, billing = say(text)
        print(f"USER: {text}\nLUNA: {reply}\n")
        results.append({"user": text, "assistant": reply,
                        "usage": usage, "billing": billing})
    out_path = Path(__file__).resolve().parent / "door-2-transcript.json"
    out_path.write_text(json.dumps(
        {"door": "II The Toy Factory", "date": "2026-12-25",
         "agent_name": "Luna", "feature": "Focus Card (/focus)",
         "system_prompt": SYSTEM_PROMPT, "turns": results},
        indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {out_path}; log now has "
          f"{sum(1 for _ in LOG.open(encoding='utf-8'))} lines.")


if __name__ == "__main__":
    main()
