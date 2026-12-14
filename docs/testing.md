# Tests and reproducible comparisons

**Local candidate 1.3.0-rc.7** · [Usage and evidence boundaries](candidate.md). Compare with the phase 5 audit package. Earlier validation results apply only to their named versions.

For the isolated phase 4 implementation, see [personalisation trials](../evals/personnalisation.md), including the cross-feature design, multi-session replay and optional FSRS comparison.

Run commands from the extracted skill directory. Use Python 3.11 or later. Create an isolated environment with `python -m venv .venv`. On Linux/macOS activate it with `. .venv/bin/activate`. On Windows PowerShell use `.\.venv\Scripts\Activate.ps1` or replace `python` below with `.\.venv\Scripts\python.exe`. If your system exposes Python as `python3`, use that interpreter to create the environment.

```sh
python -m pip install -r requirements-dev.txt
python -B -m unittest discover -s evals -p "test_*.py" -v
python -B evals/replay_audit.py
python -B scripts/verifier_liens.py assets/templates/catalogue.exemple.json --prive assets/templates/prive.exemple.json --examen assets/templates/examen.exemple.json --suivi assets/templates/suivi.exemple.json --ouvertures assets/templates/ouvertures.exemple.json --diffusion
```

The Python validator applies Draft 2020-12 and checks RFC 3339 date/time formats. PowerShell is optional for contract 2. The original V1.1 suite used PowerShell 7.6. Keep that suite and its original fixtures together when reproducing the 17 historical tests. The current regression retains the same 17 test assertions with a cross-platform shape adapter. Use `python -B evals/replay_audit.py --skill path/to/trusted/v1.1/python-tutor` to contrast the same audit situations. A probe that the legacy vocabulary cannot express is labeled `not-representable`.

The fixture tests execute only the trusted examples distributed here. The exercise tests check reference and alternate implementations and run named mutants against private assertions. Passing a finite set of tests is evidence for those inputs. Never point the fixture replay at untrusted code or a student's workspace. The production-facing export checker parses JSON and may inspect Python syntax statically. It never executes the Python strings in an export.

## Phase 5 controls

The discovery command includes the unchanged previous 462 tests. Run only the added regressions with `python -B -m unittest discover -s evals -p "test_p5_*.py" -v`. These include assisted attempts, independent opening records, shared time windows, evidence identity, archives, source transitions and benchmark aggregation. Offline test fixtures do not authorize any access to a learner's account or private conversation.

The separate audit package includes the frozen cases, anonymous ballots, usage counters and offline recomputation script for the three conditions. Its collection script uses a connected model and should only be run with explicit account access. Comparisons in the historical utilities expect a schedule manifest. Do not mix the primary panel with repetitions.

## Phase 2 draft

The discovery command also runs the duration, target, progress and profile tests. Run just the new deterministic tests with `python -B -m unittest discover -s evals -p "test_*_13.py" -v`. The [worked example](fondations.md) uses synthetic data. The [scenario notes](../evals/scenarios_fondations.md) distinguish code checks from conversation exercises. They do not measure outcomes for human learners.

The 2.2.0 command above checks distribution against a complete private fixture. The 3.0.0 example has no private marking pack. It is a technical test of links and progress only. Run `python -B scripts/verifier_liens.py assets/templates/capacites/catalogue.exemple.json --examen assets/templates/capacites/examen.exemple.json --suivi assets/templates/capacites/suivi.exemple.json --ouvertures assets/templates/capacites/ouvertures.exemple.json --empreintes`. The warning about unavailable reserved material is expected. It does not authorize distribution.

## Release 1.2.2 regressions

The full discovery command runs the 122 historical cases and 42 regression tests for the opening register, mixed synthesis, exercise assertions, reminders, sessions and privacy. Historical fixtures establish any deliberately changed rule at opening. The existing assertion expressions and the original exercise checks were preserved. To run only the new cases, use `python -B -m unittest discover -s evals -p "test_stabilisation_122.py" -v`. The reference distribution’s ZIP keeps the original fixtures for comparison. [Regression tests](../evals/test_stabilisation_122.py)

## Behavior benchmark

[The case bank](../evals/cases.json) contains the exact learner messages, expected observations and repetition counts. Cases 01–34 preserve the independent audit corpus. Cases 35–42 were written before version 1.2.0 was evaluated. The eight additional cases are a development evaluation and are now public. Reserve new unpublished tasks for an independent audit.

Use a signed-in Codex CLI and a usage allowance appropriate to the run. These commands start real model conversations. The runner accepts any labeled local Markdown guide, including a public competitor at a recorded commit. Obtain comparison guides separately under their own terms. Paths below are examples. Use a new output directory for every run.

```sh
python evals/run_benchmark.py --model gpt-6.2-sol --effort low --arm temoin=none --arm v11=../baseline/python-tutor/SKILL.md --arm v12=SKILL.md --seed 30011 --workers 2 --out benchmark-results/run
python evals/grade_benchmark.py --observations benchmark-results/run/observations.jsonl --model gpt-6.2-sol --effort medium --seed 19791130 --out benchmark-results/grading
```

Use `--ids 16,19,36` for a smoke run or `--first-only` for one run per condition. Add, for example, `--arm jane=path/to/socratic-tutor/SKILL.md` or `--arm mainloop=path/to/skill/python-tutor.md`. The controlled comparison preloads only the chosen guide and makes its permitted resources available through a read-only tool. The active local tutor is disabled in the experimental process. Every case/repetition starts in a new ephemeral thread, with identical user turns and an empty temporary work directory. The two document scenarios serve actual tool results from in-memory fictional files. This protocol measures conversational decisions with a common adapter. It does not exercise a competitor’s persistent store or native user interface.

The run records a manifest of inputs and hashes, the requested model/settings, reads, final messages, errors and cumulative token counts. Output files contain synthetic observations and may be inspected locally. Keep the grading key away from the judge. The grading script shuffles candidates, supplies only the case, its two criteria, the response and user-fixture reads, and retains the original judge votes. Predetermined machine checks cover strict JSON and required fixture reads. Initial runs supply the primary score. Report repetitions separately and report incomplete cells. Each reply has two binary criteria; a full pass needs both. The judge has access to writing style even with labels removed. Results from a selected corpus, one model family and a model judge cannot establish student retention or transfer.

## Context measurement

Install `tiktoken==0.12.0` and `PyYAML==6.0.3` in the measurement environment for the optional script. The tokenizer may download its public vocabulary on first use.

```sh
python evals/measure_context.py --skill v11=../baseline/python-tutor --skill v12=. --observations benchmark-results/run/observations.jsonl
```

Static counts use `o200k_base`. Runtime totals include common system instructions, repeated turns, tool results and caching. The script reports medians by condition and paired V1.2-minus-V1.1 medians. Treat these as usage counters. For OS and client coverage, consult the [validation notes](validation.md).

## Targeted 1.2.1 regressions

The three historical test modules keep their 61 test methods. One shared synthetic helper now clears copied durations on a separate help event whose time was never measured. The suite also checks the inherited example fixtures, exact grades, evidence and scheduling invariants, the nine exercise contracts and a raw Unicode line separator in behavioral JSONL. The fixture runner executes only trusted programs authored for these tests.

Run the full suite with the discovery command above. To reproduce the original 1.2.1 experiment below, run from a preserved 1.2.1 extraction. Its contract test can use the same 2.0.0 fixtures against the 1.2.0 and 1.2.1 engines. Current mastery checks require issuer records captured at opening. The exercise mutation test always reads the selected release’s own private assertions.

```sh
python -B evals/test_correctifs_121.py --skill ../old/python-tutor --fixtures ../old/python-tutor
python -B evals/test_correctifs_121.py --skill . --fixtures ../old/python-tutor
python -B evals/test_cas_exercices_121.py --skill ../old/python-tutor
python -B evals/test_cas_exercices_121.py --skill .
```

The [targeted behavioral bank](../evals/cibles-1.2.1.json) retains two historical cases and adds four other situations. Each case has two repetitions. The commands below use the same prompts and judging criteria for both arms. Use new output directories.

```sh
python evals/run_benchmark.py --model gpt-6.2-sol --effort low --cases evals/cibles-1.2.1.json --arm v120=../old/python-tutor/SKILL.md --arm v121=SKILL.md --workers 3 --seed 121047 --out benchmark-results/targeted
python evals/grade_benchmark.py --observations benchmark-results/targeted/observations.jsonl --cases evals/cibles-1.2.1.json --model gpt-6.2-sol --effort medium --workers 2 --seed 121048 --out benchmark-results/targeted-grading
```
