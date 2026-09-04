# How fuzzing harnesses lie to you

Every failure below is one of mine. Each looked, at the time, like a clean
negative result: a campaign ran, produced numbers, and reported no findings. In
each case the campaign had measured nothing at all.

I am writing them down because this knowledge normally exists only as scar
tissue in individual researchers, and because the checks in this repository are
exactly the residue of these mistakes.

---

## 1. The flag in the wrong position

**24,000 runs, zero output.**

A command-line image converter takes `<file> /convert=<out> /silent`. I wrote
`/silent <file> /convert=<out>`. With the flag first, the program produced no
output at all — not an error, just nothing. Every one of 24,000 mutated inputs
"passed".

**What should have caught it:** checking that the run produced a non-empty
output file. Coverage went from 0% to 43% the moment the argument order was
fixed.

**The tell:** every input gave an identical result.

---

## 2. Everything died at the same gate

**500 mutants, one error message.**

A model-loading API validated input by shelling out to a separate binary. All
500 mutants failed identically, in that validator, before reaching the parser I
was trying to test. The campaign measured the doorman, not the house.

**The tell, again:** every input gave an identical result. This is the single
most reliable warning sign in fuzzing. If the distribution of outcomes has one
bucket, stop and check coverage before recording anything.

---

## 3. Measuring the rejection instead of the value

**190 targeted tests, all void.**

I built mutants by *adding* a key with a new value rather than *replacing* the
existing one. The format rejects duplicate keys, so the file was thrown out
before the value was ever read. Every test measured duplicate-key rejection.

**What should have caught it:** reading the complete error message instead of
the truncated first line. The reason was printed every single time.

---

## 4. A single CPU sample cannot tell a hang from an allocation

A sweep flagged a candidate, sampled CPU once at the midpoint, saw 0.00, and
filed it as *"idle, probably a modal dialog"* — a category I had learned to
discard, because 1,148 earlier "hangs" in another target really were invisible
dialogs.

It was not a dialog. Sampled over time, the process ramped from 500 MB to 11 GB
of resident memory and 85 seconds of CPU, from a **1,760-byte file**. A process
paging in gigabytes shows low instantaneous CPU. One sample cannot distinguish
that from a process doing nothing.

**Fix:** `observar.py` samples a curve. Flat means blocked; ramp means
allocating.

---

## 5. Verifying under the load of the thing you are verifying

The same candidate, re-tested while the fuzzing campaign was still running with
three workers, **completed normally twice in a row**. Under contention the
timeout never triggered. Had I stopped there, I would have closed a real defect
as a false positive.

Separately and earlier: six workers sharing one configuration directory produced
7 crashes in 72 tests, and **none reproduced** when re-run serially. They were
contention, not defects.

**Fix:** verification runs on an idle machine, and controls are **interleaved**
with tests rather than run in a block. Measuring N controls and then N mutants
compares two moments in the machine's life, not two files.

---

## 6. The kill command that silently failed

A census of twenty decoders declared two known-vulnerable ones **sound**.
Baselines read 2,500 MB where a healthy load is 600 MB.

Three processes from the previous campaign were still alive. The measurement
sums the whole process family, so the leftovers inflated both control and test
and the ratio collapsed to 1.0.

The kill command had failed and printed the evidence — `target=3` — in my own
output. I read it and proceeded anyway.

**Fix:** `reposo.py` refuses to measure when the machine is not idle. The
instrument checks; the operator does not have to remember.

---

## 7. Watching a log that had stopped

I monitored a 20-hour campaign by tailing its log. The process had died silently
ten hours earlier. The log's last lines looked entirely normal — a progress
counter, a plausible rate, no error — because they were simply the last lines it
ever wrote.

**Fix:** a heartbeat file touched every N tests. Liveness is a file's
modification time, not the plausibility of its contents.

---

## 8. The debugger's own noise, counted as findings

Adding `sxe ch` (break on invalid handle) to the debugger command list produced
**16 findings out of 16 tests — including the control**.

Invalid-handle exceptions are routine. And because the command list continued to
`q` after breaking, the debugger killed the target before it did any work, so
the same setting also silenced everything real.

**Fix:** an explicit allow-list of exception codes that constitute memory
defects — access violation, stack overflow, heap corruption — rather than a
deny-list of known-benign ones. A deny-list always lets a new code through.

**Related:** the first matching exception code is often not the interesting one.
One toolchain raises a benign `0x20474343` ("GCC ") before the real fault. Taking
the first match and discarding it as benign hid genuine crashes.

---

## 9. Exit codes do not detect crashes

A confirmed crash — reproduced 3 out of 3 under a debugger — returned exit
code 1, identical to a clean run. The program links an unhandled-exception
handler that catches the fault and exits tidily.

**Fix:** the signal is what the debugger observes with `sxe av`, never the exit
status.

---

## 10. Locating a field by a value that appears everywhere

Locating header fields by searching for the seed's real dimensions works well,
and validates itself against known formats. But my seeds were 32 x 32. The value
32 is `0x20`, which occurs incidentally in most headers, and width and height
were indistinguishable from each other.

**Fix:** seeds with distinct, prime dimensions — 37 x 53. Neither appears by
accident, and the two are never confused.

**And even then, verify before mutating.** A guard that reads the field and
requires it to hold the expected value caught a seed that was 16 x 8 rather than
the assumed 32 x 32. Without it, that format would have been mutated at the
wrong offsets and recorded as "correct" without ever being tested.

---

## 11. Reporting unverified candidates as results

A summary function counted unverified candidates as survivors, turning 3,970
contention artefacts into a report of findings.

**Fix:** counts never mix verified with unverified, and any cap on coverage —
top-N, sampling, an early stop — is logged. Silent truncation reads as complete
coverage when it is not.

---

## The pattern

Nine of these eleven share one signature: **the outcome distribution had a
single bucket.** Every input produced the same result, and the sameness looked
like stability rather than blindness.

If a campaign's results are uniform, that is the finding. Check coverage before
recording anything else.

The second recurring theme is that the evidence was usually already on screen.
`target=3`, the full error message, the identical timings across wildly different
workloads. The failure was not detection but attention — which is exactly why
these checks belong in the instrument rather than in the operator's memory.
