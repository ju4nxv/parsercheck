# parsercheck

A small harness for auditing image and media decoders, built around one idea:
**a fuzzing campaign that finds nothing is indistinguishable from a fuzzing
campaign that measured nothing.**

Most of the time I have spent on this work went not into finding defects, but
into discovering that my own measurements were void. This repository is mostly
the checks that catch that.

## What it does

| module | what it is for |
|---|---|
| `reposo.py` | Refuses to measure when the machine is not idle. Leftover processes from a previous campaign inflate the baseline and make a vulnerable decoder look sound. |
| `clasifica.py` | Classifies a run as crash / hang / **unvalidated allocation**. The third signal is easy to forget and hides a whole defect class. |
| `observar.py` | Samples memory over time. A modal dialog gives a flat line; an allocation driven by declared dimensions gives a ramp. A single sample cannot tell them apart. |
| `campos_wh.py` | Locates header fields **by their known value** rather than by hardcoded offsets, and validates the guess against the real bytes before mutating. |
| `semillas_wh.py` | Generates seeds with distinct prime dimensions (37 x 53), so field location cannot confuse width with height or with incidental values. |
| `iv.py` | A worked example: a harness for a single-process image viewer, with read/write classification. |

## The rule this is built around

Before trusting any result, the harness must be shown to:

1. **detect a known defect** (positive control), and
2. **pass a known-good file** (negative control), and
3. **actually exercise the decoder** — the input must be shown to have been
   processed, not rejected early.

Point 3 is the one people skip, and it is the one that voids campaigns. The
strongest form I have found is checking that the produced output contains data
derived from the crafted input — for example, that the decoded pixels carry the
byte value the crafted stream encodes.

## Why the third signal matters

A decoder that allocates from declared dimensions without checking them against
the actual file is a real and common defect. In one product I measured, a
**256-byte file caused a 7.5 GB allocation**, and four of twenty decoders
audited had the same omission while the other sixteen validated correctly.

That class is invisible to a harness watching only for access violations. It
does not crash — it just allocates, and either succeeds or takes the machine
down with it.

## Requirements

- Windows, with [Debugging Tools for Windows](https://learn.microsoft.com/windows-hardware/drivers/debugger/) (`cdb.exe`)
- Python 3.9+
- Full Page Heap enabled on the target, which requires elevation:
  `gflags.exe /p /enable <target.exe> /full`

**Note on process boundaries.** Full Page Heap applies per executable. If the
software under test runs its decoders as separate child processes, enabling it
on the parent instruments none of the decoding. This single fact explains most
of the difference in yield I have seen between targets.

## Configuration

No absolute paths in the code. Everything comes from the environment:

```
set PARSERCHECK_ROOT=C:\work\parsercheck
set PARSERCHECK_CDB=C:\Program Files (x86)\Windows Kits\10\Debuggers\x64\cdb.exe
set PARSERCHECK_TARGET=C:\path\to\target.exe
python harness\config.py        # prints what it found and what is missing
```

## Read this first

[`docs/METHOD.md`](docs/METHOD.md) documents the ways this kind of tooling fails
silently, with the actual numbers from campaigns of mine that measured nothing.
It is the most useful part of this repository.

## Scope and disclosure

This is defensive tooling for auditing software with permission or under
coordinated disclosure. Proofs of concept for unfixed defects are **not**
published here. Findings go to maintainers first, under embargo, and reach the
public only after a fix or an agreed deadline.

## Licence

MIT. See `LICENSE`.
