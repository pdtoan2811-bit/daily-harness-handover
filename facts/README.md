# facts/ — what the daily scripts may claim

One folder, small files, each with an **As of** date and a **Confidence** line. Scripts and idea briefs read from here; nothing in a script may contradict it.

| File | What it holds | Changes when |
|---|---|---|
| `product.md` (yours; create it) | What your product can do today, in platform-neutral words, split into **Shipped** and **Roadmap** | the product ships or the roadmap moves |
| `claim-rules.md` | The hard rules for wording (what may be said, what needs a source) | a script gets rejected for wording |

Add more files for researched topics (market numbers, benchmarks). Always put a source and an As-of date on every number.

## How to update
1. Edit the one file. Change its **As of** date. Add one line to its changelog.
2. If a fact moved, grep `ideas/backlog.csv` and `projects/*/brief.md` for the old wording.
3. Add a tagged line to `LESSONS.md` (`[both]` / `[daily]`).
Roadmap items stay in the **Roadmap** section of `product.md` and may NOT be spoken in a script until moved to **Shipped**.
