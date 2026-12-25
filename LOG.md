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
