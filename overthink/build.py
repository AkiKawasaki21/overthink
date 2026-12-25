"""Builds the fast solver (solver/*.cpp) when it is needed, inside this folder.

Every version has a name made from the code, the compiler and its settings. Results files carry
that name, so the proof can tell that one solver made them all and that it was checked.
"""

import hashlib
import os
import subprocess
import tempfile
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "solver"
BUILDS = ROOT / ".cache" / "solver"
COMPILER = "clang++"
FLAGS = (
    "-std=c++20",
    "-O3",
    "-mcpu=native",
    "-ffp-contract=fast",
    "-fPIC",
    "-Wall",
    "-Wextra",
    "-Wpedantic",
    "-Wshadow",
    "-Wconversion",
    "-Wno-sign-conversion",
    "-Werror",
)
NAME_LENGTH = 12
MAX_CORES = 4


class BuildError(RuntimeError):
    """The fast solver does not compile."""


def _run(*command: str) -> str:
    done = subprocess.run(command, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise BuildError(f"{' '.join(command[:2])} failed:\n{done.stderr[-2000:]}")
    return done.stdout


def name_of(files: Sequence[Path], compiler: str) -> str:
    """A short name that changes whenever the code, the compiler or its settings do."""
    digest = hashlib.sha256("\n".join((compiler, *FLAGS)).encode())
    for file in sorted(files):
        digest.update(f"\n{file.name}\n".encode() + file.read_bytes())
    return digest.hexdigest()[:NAME_LENGTH]


@cache
def solver_version() -> str:
    """The name of the solver that this folder's code makes."""
    compiler = _run(COMPILER, "--version").splitlines()[0]
    return name_of([*SOURCES.glob("*.hpp"), *SOURCES.glob("*.cpp")], compiler)


def build() -> Path:
    """The compiled solver, built first if this version does not exist yet."""
    version = solver_version()
    library = BUILDS / f"overthink-{version}.dylib"
    if library.exists():
        return library
    BUILDS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILDS) as folder:

        def compile_one(source: Path) -> str:
            made = Path(folder) / f"{source.stem}.o"
            name = f'-DOVERTHINK_VERSION="{version}"'
            _run(COMPILER, *FLAGS, name, "-c", str(source), "-o", str(made))
            return str(made)

        with ThreadPoolExecutor(MAX_CORES) as pool:
            parts = list(pool.map(compile_one, sorted(SOURCES.glob("*.cpp"))))
        linked = Path(folder) / library.name
        _run(COMPILER, "-shared", *parts, "-o", str(linked))
        os.replace(linked, library)  # all at once, in case two tests build side by side
    return library
