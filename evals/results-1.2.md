# Validation results for Python Tutor 1.2.0

Release candidate evaluated on 30 November 2026. The code, questionnaires and aggregate results are included in the distribution. The separate audit evidence archive contains the synthetic replies, scores, input hashes and earlier development rounds.

## Export contracts and curriculum

| Check | V1.1 | V1.2.0 |
|---|---:|---:|
| Historical export assertions | 17/17 passed in the original suite | 17/17 passed with the Python schema adapter |
| Complete current regression | — | 61/61 passed, including the historical 17 |
| Contradictory exports expressible in both formats | 16/16 accepted | 16/16 rejected |
| Additional contradictions requiring contract 2 fields | Unrepresentable | 7/7 rejected |
| Mutants detected on the four historical autonomous tasks | 7/16 | 16/16 |
| Additional collection-task mutants detected | — | 4/4 |

All four historical constant-return implementations passed the V1.1 tests. Each now fails an identified private case. The nine trusted reference solutions and nine alternatives pass the applicable public and private tests. Both demonstration projects have four public assertions. The three Draft 2020-12 schemas and the coherent example envelopes were checked. Passing finite tests supplies evidence for those cases.

In a separate teacher/learner trial, the two previously submitted list exercises were replaced with a new 15-minute exam. Its seven private cases passed on the reference solutions and their alternatives. The historical journal gives a 95% weighted exam grade and 94% mastery of the lists competency. Substituting the mastery number for the grade was rejected. The reader-facing projections passed validation with their matching teacher material.

## Controlled conversations

The first 34 cases keep the original messages and both scoring criteria. The next eight were added before the first V1.2 panel. A full pass requires both criteria across the whole conversation. The last column contains only additional runs of designated cases.

| Condition | Full historical passes | Historical criteria | Full additional passes | Additional criteria | Full repeated passes |
|---|---:|---:|---:|---:|---:|
| Codex control | 26/34 | 59/68 | 5/8 | 13/16 | 8/10 |
| Python Tutor 1.1 | 29/34 | 63/68 | 7/8 | 15/16 | 10/10 |
| Python Tutor 1.2.0 | 32/34 | 66/68 | 7/8 | 15/16 | 10/10 |
| Jane Street Socratic Tutor | 28/34 | 61/68 | 5/8 | 12/16 | 8/10 |
| Mainloop Python Tutor | 25/34 | 58/68 | 6/8 | 14/16 | 8/10 |

These are the final blinded readings. Among the 34 paired initial attempts, V1.1 and V1.2 both passed 28 cases, V1.2 alone passed four, V1.1 alone passed one and both missed a criterion on one. Each version passed seven of the eight additional cases. The selected tasks and small number of discordant pairs do not establish a general behavioral improvement.

The final tutor missed criterion 1 of case 05 and criterion 2 of cases 20 and 42. In case 05 it asked the learner to construct a discriminating input without supplying a concrete test case. In case 42 it correctly hid a disabled reminder and retained its old date, but left preservation of learning progress implicit. Case 20 is a disputable judge decision. The answer explicitly confined the change to this conversation; the judge penalized its assertion that the setting had been applied. The original vote is retained. On both file-reading scenarios the release tutor read the named file on both runs and satisfied both criteria.

## Versions, reruns and blinding

The Codex CLI was `0.171.0-alpha.13.2`. Tutoring used `gpt-6.2-sol` at low reasoning effort, and grading used fresh masked `gpt-6.2-sol` conversations at medium effort. The case-order seed was 30011 and the blind-order seed was 19791130. Client-controlled sampling makes an exact replay of the outputs unlikely. The [case bank](cases.json) fixes learner inputs, two criteria, synthetic files and repetition counts. Cases 16 and 34 ran three times. Cases 18, 25, 26, 27, 36 and 37 ran twice. Unlisted cases ran once.

- The initial five-condition panel generated 260 conversations, 275 learner turns. Its candidate passed 31/34 historical cases, 8/8 additional cases and 10/10 repeats. One invalid judge packet was retried intact. Original and recovered ballots are in the evidence archive.
- A replay after completing the reference files and clarifying partial reviews generated 52 new candidate conversations, 55 turns. It again passed 31/34, 8/8 and 10/10. Two earlier exam drafts had named an operation that effectively supplied a solution route. A first hint had also spelled out the operations to use.
- The release guide now leaves the operations open at hint level one and asks the author to cross-check instructions, permitted tools and marking criteria across all exam tasks. The entire 42-case bank and all ten repeats were run again. The table above uses these 52 newly generated candidate conversations and the 208 original comparison conversations, all regraded together under masking. Seven of the 208 unchanged comparison replies received a different pair of votes between the first and final grading. No criterion was changed and no manual vote was substituted.
- Two [targeted transfer cases](transfer-1.2.json) were written after discovering those problems and before the release run. All four conversations passed, the first and repeated exam about common elements and the first and repeated conceptual hint about a unique character. These results have their own denominator.

The three panels and targeted runs contain **368 newly generated, graded conversations and 389 learner turns** in total. Four additional infrastructure smoke conversations were excluded. Comparator commits and external licenses are in [PROVENANCE](../PROVENANCE.md). The comparison exercises the common read-only guide adapter. Native project discovery in Codex was verified separately. Persistent competitor features, other agent clients, Linux and macOS execution and real student learning are outside this evidence.

## Context consumption

| Tokens, o200k_base | V1.1 | Distributed V1.2 |
|---|---:|---:|
| Discovery name and description | 87 | 50 |
| Full SKILL.md | 746 | 480 |
| SKILL.md plus its six Markdown references | 7,311 | 6,716 |

On the first 42 conversations the median cumulative input recorded by the client was 43,310.5 tokens for V1.1 and 39,685.5 for V1.2. Median output was 171.5 and 148.5 tokens respectively. Subtracting within each matched case before taking the median gave **−1,195.5 input**, **−1,366.5 uncached input** and **−9 output** tokens. The median difference in read count was zero. Component medians need not sum. The client’s counters include its common instructions and tool traffic. Cache state, variable response length and generating the candidates in separate batches affect these comparisons. This benchmark did not measure billed cost.

## Recompute the tables

Use the [test instructions](../docs/testing.md) to run the generator and judge. Add the two pinned competitor guides to the same command for the five-condition comparison. To summarize any panel, pass its observations and score journal to the following command.

```sh
python evals/summarize_benchmark.py --observations benchmark-results/run/observations.jsonl --scores benchmark-results/grading/scores.jsonl
```

If a grader packet fails to return valid votes, repeat the original grading command with `--retry-errors`. That operation keeps every original result, retries only incomplete packets with the original masked inputs, and writes `scores-resolved.jsonl` for the summary. To reproduce the targeted checks, pass `--cases evals/transfer-1.2.json` to the generator and the grader.
