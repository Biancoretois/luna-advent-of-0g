# Luna — an agent that remembers (Advent of 0G)

Luna is my personal project companion, built door by door during
Advent of 0G (24–30 Dec 2026) on model `0gm-2.0` from pc.0g.ai.
Every API call carries the campaign header
`X-0G-Source-Id: advent-of-0g`. My API key stays in a secure vault,
so the scripts call the API through a local connector helper instead
of a raw key in an env var; the memory is the same 0GM-2.0 memory
saved on Door III.

## The week

- **Door I The Mailroom** — named the agent Luna; wrote a Christmas
  wish letter plus three things about me, logged to `data/log.jsonl`.
- **Door II The Toy Factory** — `luna_chat.py`: multi-turn chat CLI
  with a custom system prompt and a Focus Card feature (`/focus`
  gives exactly one priority and one tiny next step).
- **Door III The Library** — one multi-turn save call over 65,536
  tokens (the Luna log plus two Dickens Christmas stories) wrote the
  conversation into long-term 0GM-2.0 memory.
- **Door IV The Whispering Gallery** — fresh-session asks with no
  history recalled the Christmas wish, my animated series, and my
  bug bounty start, quoted word for word.
- **Door V The Workbench** — `luna_memory_agent.py`: a coding agent
  with a `recall_project_decision` memory tool; it recalled the
  Door II Focus Card decision before writing the `/focus` spec.
- **Door VI The Reindeer Stables** — `luna_gift_agent.py`: function
  calling with my own `fetch_memory_plan` tool plus
  `add_to_gift_list`; Luna fetched the Christmas wish from memory
  first, then chose a gift based on it.
- **Door VII The Sleigh Launch** — shipped this repo, asked the
  Door IV question one more time, and shared the Memory Card
  (see `MEMORY_CARD.md`).

## Files

- `luna_chat.py` — chat CLI with Focus Card (Door II)
- `luna_memory_agent.py` — coding agent with memory tool (Door V)
- `luna_gift_agent.py` — gift agent with function tools (Door VI)
- `MEMORY_CARD.md` — the Door VII Memory Card

Built by Deni (GitHub @Biancoretois) with Luna, December 2026.
