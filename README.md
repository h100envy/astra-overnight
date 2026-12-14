<p align="center">
  <img src="assets/banner.svg" width="100%" alt="Astra Overnight — Architect, Implementer, Verifier, Reviewer">
</p>

<p align="center">
  <b>English</b>　/　<a href="README.zh-CN.md">中文</a>　 · 　<a href="https://x.com/h100envy/status/2132153545310736402">Setup article</a>　 · 　<a href="examples/PR_DESCRIPTION.md">Example PR</a>　 · 　<a href="LICENSE">MIT</a>
</p>

**Give Astra one task at night. Review the evidence in the morning.** The workflow breaks a change into small commits on an isolated branch. Each handoff records what changed, which command checked it and what still needs your attention.

[Quickstart](#quickstart) · [Role loop](#the-4-role-loop) · [Cost model](#the-272k-cliff) · [Guardrails](#guardrails) · [FAQ](#faq)

![Architect plans, Implementer edits, Verifier records evidence, Reviewer checks the diff](assets/roles.svg)

## Quickstart

Choose a [feature](tasks/feature-ship.md), [test](tasks/test-hardening.md) or [UI](tasks/ui-polish.md) brief. Edit `TASK.md` with a concrete acceptance check. The included example asks whether the 61st request from one IP returns HTTP 429.

### Work in a repository

Use a coding client with access to your checkout. In a clean checkout with the kit installed, create a worktree and initialize its handoff files once.

```bash
bash scripts/setup-worktree.sh
cd ../astra-run
cp -n templates/*.md .
```

Edit `TASK.md` **inside the new worktree**. Open it in Codex, fill in `GOAL` and `ACCEPTANCE` in the [master prompt](prompts/master-prompt.txt), then start the persistent session there.

### Preview the API request

From the repository root, use Python 3.10+ to inspect the payload and estimate a sample request locally. Both commands work without a key.

```bash
python run_astra.py --dry-run
python scripts/cost_calc.py --input 271000 --output 8000
```

> [!NOTE]
> The [API launcher](run_astra.py) sends `AGENTS.md`, the task text and a clock tool. It has no filesystem or shell connection to your checkout. For local edits and test execution, use the worktree workflow above.

<details>
<summary><strong>Send a paid API request</strong></summary>

Export `OPENAI_API_KEY` in your environment. The launcher polls every 60 seconds and requests cancellation when reported usage exceeds the estimate you set. Charges can exceed that amount before usage arrives.

```bash
pip install -r requirements.txt
python run_astra.py --task TASK.md --max-usd 25
```

</details>

## What you review in the morning

[Task brief](examples/TASK.md) → [Verification log](examples/EVIDENCE.md) → [PR description](examples/PR_DESCRIPTION.md)

The Express rate limiter example shows what a reviewer should be able to check. These are illustrative results.

![Example test log with exit codes for the 61st request and health checks](assets/evidence.svg)

## The 4-role loop

| Role | Decision | Handoff |
|---|---|---|
| **Architect** | What can we verify in 150 changed lines or fewer? | [Plan](templates/PLAN.md) with one acceptance command |
| **Implementer** | Which files does this slice need? | A scoped diff on the work branch |
| **Verifier** | Does the change pass tests, lint and type checks? | [Evidence](templates/EVIDENCE.md) with the command, exit code and last 20 lines |
| **Reviewer** | Do the tests prove the behavior? Is the diff safe and in scope? | Request fixes or approve the commit and update [progress](templates/PROGRESS.md) |

A failed check goes back to the implementer. After **three attempts**, record the blocker in [BLOCKED.md](templates/BLOCKED.md) and move to an independent task. A diff over **600 changed lines** requires human review.

At **hour 18 of 24**, stop starting new work. Use the remaining time to rerun the suite, review the branch and write the [PR description](templates/PR_DESCRIPTION.md).

<details>
<summary><strong>Kit contents</strong></summary>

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

</details>

<details>
<summary><strong>Repository map</strong></summary>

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

</details>

## The 272K cliff

![Calculator example comparing 271K input tokens at $2.168 with 273K at $4.368](assets/cost.svg)

The [calculator](scripts/cost_calc.py) applies the higher rate to the **entire request** above 272,000 input tokens. With uncached input and zero output, moving from 271K to 273K adds **$2.20**. Only $0.016 of that comes from the extra tokens at the original rate.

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

<details>
<summary><strong>Model reference and reported benchmarks</strong></summary>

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

</details>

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

   Treat the list as a policy for the operator. Configure enforcement in your client. The loop's rule is to stop that path, log it in `BLOCKED.md`, and move to the next independent slice.

3. **Spend monitoring.** Set the budget on the API account, and pass a lower ceiling to the harness. `--max-usd` cancels the background response when the estimate from `response.usage` exceeds it. The estimate includes the 272K whole-request rate, cached input, output, and cache writes when usage reports them. Until the response includes `usage`, the estimate is $0 and the cap does not fire. It is an estimate, not the invoice.

4. **Pre-commit gate.** `guardrails/pre-commit` runs `npm run lint`, `npm run typecheck`, and `npm test` when `package.json` exists, and `ruff check .` plus `pytest` when `pyproject.toml` exists. A failure prints `Gate failed: fix before committing.` and exits 1.

5. **Diff-size checkpoint.** `guardrails/diff-cap.sh` sums insertions and deletions from `git diff --shortstat main...HEAD`. Above 600 lines it prints `Diff N lines > 600: human review required` and exits 1. `AGENTS.md` says the same thing: stop and ask a human.

`mcp.json` is the tool list for a local client. Replace both `/path/to/your/repo` paths before you point a client at it. For a UI sweep, `tasks/ui-polish.md` uses the Playwright server in that file and checks 375px, 768px, and 1440px.

Hand-driven Codex session: fill the `GOAL` and `ACCEPTANCE` lines in `prompts/master-prompt.txt`, turn persistent mode on with the ∞ button or `/persistent`, and paste the prompt. Leave reasoning effort unset.

## FAQ

<details>
<summary>Does this run on the Free plan?</summary>

No. The model is in ChatGPT and Codex on paid plans, and on the paid API. It is not on the Free plan.

</details>

<details>
<summary>Why is reasoning effort unset?</summary>

Persistent mode leaves effort unset. The levels that exist elsewhere are `low`, `medium`, `high`, `xhigh`, and `max`. `run_astra.py` does not send an `effort` field. `"24h"` is the only supported deadline.

</details>

<details>
<summary>What happened to Pro mode and Ultrafast?</summary>

They were removed.

</details>

<details>
<summary>How do I stay under 272K?</summary>

Keep `AGENTS.md` byte-identical and first, compact into `PROGRESS.md` around 200K, and read files by path and range. Confirm the price with `scripts/cost_calc.py` before a long run.

</details>

<details>
<summary>What if a command warns or asks for approval?</summary>

Stop that path. Log the signal in `BLOCKED.md`. Continue with the next independent slice. Do not push through it. After three failed verifier tries, that slice is blocked too.

</details>

<details>
<summary>Where does the API key go?</summary>

Export `OPENAI_API_KEY` in the environment. `run_astra.py` never takes a key as an argument and does not read one from a file. `.env` files are gitignored. `AGENTS.md` tells the team not to touch `.env*` or secrets.

</details>

<details>
<summary>Are the benchmark numbers ours?</summary>

No. Terminal-Bench 4.1, the hard open math scores, and KernelGen 1P are vendor-reported, from OpenAI's launch materials dated Dec 11, 2026.

</details>

<details>
<summary>Can I use OpenRouter?</summary>

The id there is `openai/gpt-6.3-astra`. This launcher calls the OpenAI API with model `gpt-6.3-astra`.

</details>

<details>
<summary>What is in `examples/`?</summary>

Example output for adding a rate limiter to a small Express API: a filled `TASK.md`, `EVIDENCE.md`, and `PR_DESCRIPTION.md`. The hashes and exit codes are illustrative. They are not a run from this repository.

</details>

---

## Further reading

[Astra Overnight · Full setup guide](https://x.com/h100envy/status/2132153545310736402) · [@h100envy](https://x.com/h100envy)

[Coding agents](https://aileak.zip/coding) · [MCP servers](https://aileak.zip/mcp) · [Contact & sponsorship](https://t.me/zostaff)
