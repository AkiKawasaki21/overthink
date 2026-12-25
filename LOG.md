# Log

Everything tried, including what failed. Newest entries at the bottom.

## 2026-12-25

- Started the project. Folder was empty. Machine: M4 MacBook Air, 16 GB memory.
- Found on this machine: git, gh, uv, Apple clang 21, cmake, ninja, node.
  Not found: Python 3.12, Rust, Typst, Tectonic.
- C++ will need nothing installed. Rust would need a toolchain, so C++ is the
  likely choice for the fast solver.
- Installed Python 3.12.13, numpy 2.5.5, scipy 1.18.1 and open_spiel 2.0.2 with uv.
  Checked `~/.local/bin`, `~/.local/share` and `~/.cache` before and after: nothing
  was written outside this folder. OpenSpiel includes `universal_poker`, a possible
  second check for Leduc with more ranks.
- Read the six papers in the brief, plus eleven more found by searching (see RELATED.md).
- Wrote a small reference solver in Python (`overthink/`), tests first. It matches
  OpenSpiel on 3 ranks: random strategies and CFR+ training agree to nine decimals.
- **Quick test reproduced.** All five loss rows in the brief match to three decimals,
  and the 8.1, 3.7 and 2.0 times-the-training figures match to one decimal. Stopping
  points match too: 24 passes (3 ranks), 96 (5), a tie at 128 then 5% better at 192
  and worse at 256 (8), and 192 (13). Script: `scripts/quick_test.py`.
- Semantic Scholar refused two of three citation lookups (rate limit), so the check of
  who cites the closest papers is partial. arXiv title and abstract searches worked.
- Had an independent reviewer check the solver. It wrote its own scorer that deals real
  cards one by one: same losses to 1e-15 for 2 to 5 ranks. No correctness bug found.
  I added a card-by-card check of my own to the tests.
- The review changed how results are reported:
  - One pass of CFR+ still plays at random, so the brief's 8.1 times figure compares
    thinking with an untrained bot.
  - Picking the best budget in hindsight flatters thinking. With a fixed 1,024 steps,
    thinking stops helping for 8 ranks between 96 and 128 passes, not 128 to 192.
  - A curve can cross more than once, so every crossing is now listed.
- Wrote RELATED.md. Nobody found who maps training against thinking across training
  levels and game sizes, so I did not stop. But three parts of the quick test are already
  published, and 2601.17131 is closer to this project than 2608.30635.
- The drive disconnected once and came back in seconds under a new device name. Nothing
  was lost: repo, environment and tests all checked. Long runs will save each result as
  it finishes and carry on from where they stopped.
