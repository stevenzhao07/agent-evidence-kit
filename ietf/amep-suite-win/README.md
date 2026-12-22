# AMEP conformance suite on a second platform: 930/930 and 11/11, one forward-compatibility finding

For `ossf/ai-ml-security#61`, where a January table of shared test material is being assembled.
This is a reproduction, not an independent implementation: the reference verifier run on its own suite,
on an operating system their CI does not use. It closes the line EVALUATION.md records against my earlier
entry — "A schema check only: no verdicts were re-run."

## What ran

`stafordtituss/amep` @ `main` (`50bc24c`, 2026-12-22T22:20:29+0400), Windows 11 (10.0.22631),
Python 3.13.16.

```
python -I verifier/python/amep_verifier.py
930/930 vectors pass (in memory); 11/11 sequences
```

The run compares `(outcome, invariant)` per vector, not the outcome alone (`amep_verifier.py:4202`), so a
must-reject vector cannot pass for the wrong reason. Run twice: once with a UTF-8 environment
(`PYTHONUTF8=1`), once with both UTF-8 variables removed and `sys.stdout.encoding = gbk` on a Chinese-locale
console. Same result both times — logs in `out/`.

The suite has grown from 496 vectors at `acb2e3f` (my 8 December run) to 930.

## The finding

```
verifier/python/amep_verifier.py:186: DeprecationWarning: datetime.datetime.utcfromtimestamp() is deprecated
and scheduled for removal in a future version.
```

`iso()` at line 186 builds the timestamps in verdicts with `datetime.utcfromtimestamp`. On Python 3.13 it is a
warning; when the call is removed, the verifier raises on the first timestamp it formats, which is inside
`facts`/`basis` rendering rather than in a rule — so it would fail loudly, but it would fail for a reason that
has nothing to do with the packet. The replacement is one line, `datetime.fromtimestamp(ts, timezone.utc)`,
and the rendered string is unchanged (`strftime("%Y-%m-%dT%H:%M:%SZ")` on an aware UTC datetime gives the same
bytes).

Worth saying plainly: this is the only defect found. Everything else in the suite is portable as it stands,
including under a non-UTF-8 console — which is not what I expected when I started, given what the same class of
Windows text-mode assumption did to another project's vectors (`agent-action-capsule#1088`).

## What this does and does not say

- It says: the suite and the reference verifier run unchanged on Windows, and the verdicts agree with the
  committed expectations at every level the suite checks.
- It does not say: an independent implementation agrees. Running the author's verifier on the author's vectors
  measures reproducibility. That distinction is the reason this note is short.
- It does not touch the reference verifiers' agreement with each other; two verifiers by one author are not a
  differential either.

## Limits

One platform, one interpreter version, one commit. No network was used by the suite. The `-I` flag is theirs,
kept as documented, which also means the run does not pick up anything installed locally.
