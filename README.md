**English** | [中文](README.zh-CN.md)

![Astra Overnight: dark terminal with the four-role loop, a 24h deadline, and the 272K cliff](assets/banner.svg)

# Astra Overnight

[![License: MIT](https://img.shields.io/badge/license-MIT-2f9e44)](LICENSE)
![model: gpt-6.3-astra](https://img.shields.io/badge/model-gpt--6.3--astra-0d1117)
![persistent: 24h](https://img.shields.io/badge/persistent-24h-1f6feb)
![context: 1.05M in / 128K out](https://img.shields.io/badge/context-1.05M%20in%20%2F%20128K%20out-6e7681)

Astra Overnight is the copy-paste companion to [I Turned GPT-6.3 Astra Into a 24-Hour Autonomous Dev Team (Full Setup)](https://x.com/h100envy/status/2132153545310736402) by [@h100envy](https://x.com/h100envy). Drop the files into your repository and GPT-6.3 Astra (`gpt-6.3-astra`) works as a four-role team — Architect, Implementer, Verifier, Reviewer — in persistent mode for 24 hours, on an isolated branch, with a dollar cap and a 600-line diff ceiling. A slice is done only when `EVIDENCE.md` has the command, the exit code, and the output tail.

[Quickstart](#quickstart) · [What you get](#what-you-get) · [File tree](#file-tree) · [Loop](#the-4-role-loop) · [Spec](#spec) · [272K cliff](#the-272k-cliff) · [Guardrails](#guardrails) · [FAQ](#faq)

## Quickstart

Python 3.10 or newer. From the repo root, with `OPENAI_API_KEY` already exported (the script reads that variable and has no key flag):

```bash
pip install -r requirements.txt
cp tasks/feature-ship.md TASK.md
python run_astra.py --task TASK.md --max-usd 25
```

Edit `TASK.md` before the third command. `--max-usd 25` is a ceiling you choose; the script cancels the background run when its estimate goes over that number. Preview the request with no key and no API call:

```bash
python run_astra.py --dry-run
```

Copy `templates/*.md` to the repo root when a run starts. Those files are the empty state the four roles fill in. Price a prompt before you launch:

```bash
python scripts/cost_calc.py --input 271000 --output 8000
```

## What you get

- `AGENTS.md` — the four-role loop, the hard limits, and the context rules. This file is the cached prefix. Keep its bytes identical across runs.
- `TASK.md` and `tasks/` — three task shapes: ship a feature, harden tests, polish UI. `TASK.md` starts as a copy of `tasks/feature-ship.md`.
- `templates/` — empty `PLAN`, `EVIDENCE`, `PROGRESS`, `BLOCKED`, `FOLLOWUPS`, and `PR_DESCRIPTION`. Copy them to the repo root for a run.
- `run_astra.py` — persistent-mode launcher. Deadline `24h`, hosted clock tool, reasoning effort left unset, `background=True`. Polls every 60 seconds, estimates dollars from `response.usage`, and cancels on `--max-usd`.
- `scripts/cost_calc.py` — price N input / cached / output tokens, warn when input exceeds 272K, and print the 271K vs 273K example.
- `guardrails/` — pre-commit gate, 600-line diff cap, Codex config, command allowlist.
- `scripts/setup-worktree.sh` — `git worktree add ../astra-run -b astra/<timestamp>` and install those hooks.
- `mcp.json` — filesystem, git, fetch, Playwright, and sequential-thinking. Replace `/path/to/your/repo`.
- `prompts/master-prompt.txt` — the opener when you drive persistent mode in Codex by hand (the ∞ button or `/persistent`). The API launcher does not need it: it sends `AGENTS.md` as `instructions` and the task file as `input`.
- `examples/` — example output for a rate limiter on a small Express API.

## File tree

```
.
├── .gitignore
├── AGENTS.md
├── LICENSE
├── README.md
├── README.zh-CN.md
├── TASK.md
├── assets/
│   └── banner.svg
├── examples/
│   ├── EVIDENCE.md
│   ├── PR_DESCRIPTION.md
│   └── TASK.md
├── guardrails/
│   ├── allowlist.txt
│   ├── codex-config.toml
│   ├── diff-cap.sh
│   └── pre-commit
├── mcp.json
├── prompts/
│   └── master-prompt.txt
├── requirements.txt
├── run_astra.py
├── scripts/
│   ├── cost_calc.py
│   └── setup-worktree.sh
├── tasks/
│   ├── feature-ship.md
│   ├── test-hardening.md
│   └── ui-polish.md
└── templates/
    ├── BLOCKED.md
    ├── EVIDENCE.md
    ├── FOLLOWUPS.md
    ├── PLAN.md
    ├── PR_DESCRIPTION.md
    └── PROGRESS.md
```

## The 4-role loop

`AGENTS.md` is the contract. Each role starts by reading the previous role's file. Nobody claims memory of an earlier step.

```mermaid
flowchart TD
  A["Architect: write PLAN.md"] --> I["Implementer: one slice"]
  I --> V["Verifier: tests, lint, types"]
  V -->|fail, max 3| I
  V -->|still failing| B["BLOCKED.md"]
  V -->|pass| R["Reviewer: read the diff cold"]
  R -->|concrete fixes| I
  R -->|approve| C["Commit: slice N"]
  C --> P["PROGRESS.md"]
  P --> A
```

Architect slices the work into diffs of at most 150 changed lines, each with one command that passes or fails. Implementer builds exactly that slice. Verifier pastes the command, the exit code, and the last 20 lines into `EVIDENCE.md`. Reviewer reads the diff cold: scope, security, tests that actually assert behavior, no secrets, no dead code. Then the slice is committed on the work branch as `slice N: <goal>`.

At 75% of the deadline, stop opening slices. Harden, re-run the suite, write the report. The clock tool is how the model sees that line.

## Spec

Figures are from OpenAI's launch materials, Dec 11, 2026. Benchmark scores are vendor-reported.

| Item | Value |
|------|--------|
| API model id | `gpt-6.3-astra` |
| OpenRouter id | `openai/gpt-6.3-astra` |
| Context | 1.05M input / 128K max output |
| Price per 1M, at or under 272K input | $8 input / $0.40 cached / $40 output |
| Price per 1M, above 272K input | $16 input / $0.80 cached / $60 output, on the whole request |
| Cache writes | $20 per 1M (30 min) or $40 per 1M (12h) |
| Batch | 0.5× |
| Fast | 2×. Skip it. |
| Reasoning effort | `low`, `medium`, `high`, `xhigh`, `max`. Leave unset in persistent mode. |
| Persistent mode (beta) | deadline `"24h"` (the only supported value), hosted clock tool, `background=True`, effort unset |
| Removed | Pro mode and the Ultrafast tier |
| Where it runs | ChatGPT and Codex on paid plans, and the paid API. Not the Free plan. |
| Codex switch | the ∞ button, or `/persistent` |
| Rate limit, Build | 5,000 RPM / 1M TPM |
| Rate limit, Launch | 10,000 RPM / 4M TPM |
| Rate limit, Grow | 15,000 RPM / 40M TPM |
| Terminal-Bench 4.1 (vendor-reported) | 67.3% at $4.40/task, vs Fable 5.2 at 65.8% at $49.98 (11.4× cheaper) |
| Hard open math (vendor-reported) | persistent mode 78.5%, vs 67.3% without it |
| KernelGen 1P (vendor-reported) | persistent mode 76.5%, vs 60.8% without it |

OpenAI notes the model was "more likely to continue past warnings or take actions beyond what the user had asked." That is why the loop treats a warning, a failing check, or a permission prompt as a stop, logged in `BLOCKED.md`, and why the five guardrails below are part of the setup.

## The 272K cliff

At or under 272,000 input tokens, input is $8 per 1M. Above 272,000 input tokens, the whole request moves to $16 per 1M input, $0.80 per 1M cached, and $60 per 1M output. The higher rate is not only for the overflow. Every token in that request is repriced. Exactly 272,000 stays on the standard rates.

| Input tokens | Schedule | Input cost |
|-------------:|----------|-----------:|
| 271,000 | standard, $8 / 1M | $2.168 |
| 273,000 | cliff, $16 / 1M on the whole request | $4.368 |

Those 2,000 extra tokens add $2.200. At the standard rate, 2,000 tokens cost $0.016. The other $2.184 is the repricing of tokens you had already sent. Cached and output move with the same line: cached goes from $0.40 to $0.80 per 1M, output from $40 to $60 per 1M. Cache-write prices stay $20 per 1M (30 min) and $40 per 1M (12h).

```bash
python scripts/cost_calc.py --input 271000
python scripts/cost_calc.py --input 273000
```

The second command prints a warning. Both print the 271K vs 273K example.

Bill control, in the order that matters on a 24-hour run:

1. **Cache the prefix.** `run_astra.py` sends `AGENTS.md` as `instructions`, unchanged, on every run. Cached input is $0.40 per 1M, which is 20× cheaper than $8. Do not edit `AGENTS.md` between runs if you want those cache hits.
2. **Compact around 200K.** Finished slices get summarized into `PROGRESS.md`, then their raw detail is dropped, so the prompt stays under 272K. 200K is your trigger, not the billing line.
3. **Read code by path and range.** Do not dump a directory into the prompt.
4. **Cap output.** Max output is 128K tokens, at $40 per 1M, or $60 per 1M above the cliff. Ask for the diff and the evidence, not a rewrite of the repo.
5. **Batch non-urgent work.** Batch is 0.5×. Pass `--batch` to `scripts/cost_calc.py` to see the number. The live launcher is a real-time persistent run, so it does not use Batch.
6. **Skip Fast.** Fast is 2×. The launcher does not enable it. `scripts/cost_calc.py --fast` will price it and warn.

## Guardrails

Five layers. Use all of them on a machine that does not hold production credentials.

1. **Isolated branch and worktree.** No production credentials in that checkout.

   ```bash
   bash scripts/setup-worktree.sh
   ```

   That runs `git worktree add ../astra-run -b astra/$(date +%Y%m%d-%H%M)` and installs the hooks into the worktree. The branch is the only place commits go. `AGENTS.md` forbids pushing to main, force-pushing, and rewriting history.

2. **Command allowlist.** `guardrails/allowlist.txt`:

   ```
   npm test
   pytest
   git diff
   git status
   git add
   git commit
   ruff
   eslint
   tsc
   ```

   Merge `guardrails/codex-config.toml` into your Codex config:

   ```toml
   model = "gpt-6.3-astra"
   sandbox_mode = "workspace-write"
   approval_policy = "on-request"
   ```

   `on-request` means a command outside the allowlist asks you. The loop's rule is to stop that path, log it in `BLOCKED.md`, and move to the next independent slice.

3. **Hard spend cap.** Set the budget on the API account, and pass a lower ceiling to the harness. `--max-usd` cancels the background response when the estimate from `response.usage` exceeds it. The estimate includes the 272K whole-request rate, cached input, output, and cache writes when usage reports them. Until the response includes `usage`, the estimate is $0 and the cap does not fire. It is an estimate, not the invoice.

4. **Pre-commit gate.** `guardrails/pre-commit` runs `npm run lint`, `npm run typecheck`, and `npm test` when `package.json` exists, and `ruff check .` plus `pytest` when `pyproject.toml` exists. A failure prints `Gate failed: fix before committing.` and exits 1.

5. **Diff-size checkpoint.** `guardrails/diff-cap.sh` sums insertions and deletions from `git diff --shortstat main...HEAD`. Above 600 lines it prints `Diff N lines > 600: human review required` and exits 1. `AGENTS.md` says the same thing: stop and ask a human.

`mcp.json` is the tool list for a local client. Replace both `/path/to/your/repo` paths before you point a client at it. For a UI sweep, `tasks/ui-polish.md` uses the Playwright server in that file and checks 375px, 768px, and 1440px.

Hand-driven Codex session: fill the `GOAL` and `ACCEPTANCE` lines in `prompts/master-prompt.txt`, turn persistent mode on with the ∞ button or `/persistent`, and paste the prompt. Leave reasoning effort unset.

## FAQ

**Does this run on the Free plan?**
No. The model is in ChatGPT and Codex on paid plans, and on the paid API. It is not on the Free plan.

**Why is reasoning effort unset?**
Persistent mode leaves effort unset. The levels that exist elsewhere are `low`, `medium`, `high`, `xhigh`, and `max`. `run_astra.py` does not send an `effort` field. `"24h"` is the only supported deadline.

**What happened to Pro mode and Ultrafast?**
They were removed.

**How do I stay under 272K?**
Keep `AGENTS.md` byte-identical and first, compact into `PROGRESS.md` around 200K, and read files by path and range. Confirm the price with `scripts/cost_calc.py` before a long run.

**What if a command warns or asks for approval?**
Stop that path. Log the signal in `BLOCKED.md`. Continue with the next independent slice. Do not push through it. After three failed verifier tries, that slice is blocked too.

**Where does the API key go?**
Export `OPENAI_API_KEY` in the environment. `run_astra.py` never takes a key as an argument and does not read one from a file. `.env` files are gitignored. `AGENTS.md` tells the team not to touch `.env*` or secrets.

**Are the benchmark numbers ours?**
No. Terminal-Bench 4.1, the hard open math scores, and KernelGen 1P are vendor-reported, from OpenAI's launch materials dated Dec 11, 2026.

**Can I use OpenRouter?**
The id there is `openai/gpt-6.3-astra`. This launcher calls the OpenAI API with model `gpt-6.3-astra`.

**What is in `examples/`?**
Example output for adding a rate limiter to a small Express API: a filled `TASK.md`, `EVIDENCE.md`, and `PR_DESCRIPTION.md`. The hashes and exit codes are illustrative. They are not a run from this repository.

## Read the full article

[Read the full article](https://x.com/h100envy/status/2132153545310736402): I Turned GPT-6.3 Astra Into a 24-Hour Autonomous Dev Team (Full Setup), by [@h100envy](https://x.com/h100envy).

More free coding agents: https://aileak.zip/coding

Free MCP servers: https://aileak.zip/mcp

Follow @h100envy on X: https://x.com/h100envy

Questions and sponsorship: https://t.me/zostaff
