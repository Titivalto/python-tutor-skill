# Changelog

## 1.3.0-beta.1 (unreleased)

- Keep 1.2.2 as the official stable release. Try this beta in a separate, disposable project. See the [installation guide](docs/candidate.md) and [comparison with 1.2.2](docs/changements.md).
- Clarify which instruction changes state and which skips the rest of a loop iteration. Keep practice, hints and delayed exercises distinct from evidence of independent work.
- Carry the source of each claim across interruptions, including what the learner reported, what the tutor demonstrated and which submission terms still apply.
- Check incomplete assessment records against the independent register. Reconcile pauses in imported profiles with the actual submission time and keep report edits separate from the source records.
- Load specialized guidance on demand. Add an [optional feedback form](docs/retour.md) and a [protocol for testing human learning](docs/experience.md). There are no human outcome data.

## 1.3.0-rc.7 (local candidate, phase 5)

### Local qualification revision R3

- Check reserved tests, reference solutions and alternatives as complete Python statements, including a single statement inside longer starter code. Report exposure without echoing the private text. Keep the public prefix of a longer private test usable.
- On interruption, recheck exercise-specific prerequisites. Resume the explicitly recorded exercise without charging for an earlier corrected one. Ask for clarification if an unresolved submission conflicts with that exercise.
- Preserve the original submission rules in short handoffs. Distinguish the proof requirement from an unknown learner balance. Clarify the role of calendar days in confidence calibration.

### Local qualification revision R2

- Keep reported outside assistance separate from the tutor's own actions. Record it as unknown without an explicit statement. Preserve the wording of submission deadlines and distinguish them from time limits. Add a seventh handoff check. The runtime and scoring rules are identical to R1.

### Local qualification revision R1

- Separate an immediate method reminder before work from help during the task in the handoff template, including unknowns. Keep a paused assessment protected.
- Preserve the recorded reminder flag in a resumable practice attempt. Missing information stays unknown. Scoring, evidence requirements and the primary guide are unchanged. Include a separate help indicator covering support recorded only in the review. Six additional checks cover this revision. The original conversation study concerns the preceding RC7 commit.

### Initial RC7

- Distinguish a learner's personal tally from a formal assessment. Apply the requested local rule without inventing a submission step. Preserve any open exam and the independent evidence requirements.
- Restrict optional setup questions to the start of a learning session. Keep worked examples separate from requested predictions and hints.

- Keep an explicit final submission or withdrawal when stopping. Defer feedback after a stop. Report ambiguous sessions when their time windows overlap.
- Require explicit progress on the new notation and block its dependants in both planning entry points.
- Exclude repeated or disputed work from delayed retention gains. Preserve the 2.x digest for previous contracts.
- Treat indirect calls with possible shared arguments conservatively during migration. Keep historical work for review.

## 1.3.0-rc.6 (local candidate, phase 5)

- Offer missing motivation and energy ratings once per learning session. Keep them optional and start without waiting. Preserve short answers, explicit refusals and requests to stop.
- Separate a prerequisite check from the next exercise. Close a planned time slot at feedback when the remaining budget covers only the summary. Recommend review of a fragile skill without locking a new prerequisite.
- Distinguish the scope of independent assessments before opening them. Correct an inaccurate observation as well as downstream decisions. Check the assumptions behind teaching examples and performance claims.
- Add boundary cases for pace, budget, interruption and evidence. No change to the Python implementation, schema, runtime dependencies or published version.

## 1.3.0-rc.5 (local candidate, phase 5)

- Distinguish an unanswered practice prompt from an assessment actually in progress. Correct another submitted exercise without imposing a closing ritual on free practice. Preserve the protection of a real assessment, even across a pause or a switch to an equivalent task.
- Keep local reporting scales separate from independent evidence. Lead with the requested answer, respect output-only requests and state which part of the learner's attempt succeeded. Preserve the learner's choice of test data when finding a counterexample is the task.
- Added regression scenarios for both routes. This is a local candidate for supervised evaluation. No stable release or human learning claim.

## 1.3.0-rc.4 (local candidate, phase 5)

- Narrow a conservative migration decision reported in the independent closing review. An earlier, unambiguous local calculation over literal arguments need not suspend unrelated evidence. The function containing the call still needs review. Shared arguments, global reads and calls with unknown effects retain their safeguards.
- Added two regression tests covering independent functions and shared state. This candidate has no human efficacy claim.

## 1.3.0-rc.3 (local candidate, phase 5)

- Compare incomplete Python exercises by normalized tokens, retaining strings and unparsed tails. Use the same identity across project withdrawals and assessment attempts.
- Propagate uncertainty when a module can write to a caller's argument or run code at function definition. Preserve unrelated imports without argument transfer.
- Check private test extensions and complete Python statements split between public fields. Keep independently matching public labels valid. Distribution still requires human review.
- Added 15 focused regressions from the closing audit. No changes to the earlier 462 tests. This is a local candidate for supervised evaluation.

## 1.3.0-rc.2 (local candidate, phase 5)

- Replayed the archived teacher panel. Retain a public test label when the corresponding private test extends exactly the same public assertions. Keep hidden answers, further cases and hints protected.
- A deferred activity now carries neither an immediate revision nor an estimated charge. Clarified the distinction between an individual score and a series of independent proofs, and the priority of the whole assessment.
- Added regressions for the historical collection exercise and for postponement. The same 462 earlier tests are preserved.

## 1.3.0-rc.1 (local candidate, phase 5)

- Protect assessments from issue through explicit submission. Reconcile receipts, repeated content, hints, review assistance and the strictest applicable evidence requirements. Added optional comparison with an independently retained dossier digest.
- Reconcile overlapping active and elapsed time with exact arithmetic, reserve debrief time on resume and handle conflicts between changed goals, reviews, assessment protection and user preferences.
- Check privacy before diagnostics, restrict incomplete assessment exports and verify new profile files before publication under an exclusive local name. Retain historical review mentions without importing mastery.
- Treat uncertain dependencies, shared state and missing rectifications conservatively. Separate direct anchors from dependencies for confirmed removals. Keep cross-project advice non-validating.
- Add adversarial regressions and schedule-aware comparison utilities. See the [candidate guide](docs/candidate.md) and [test instructions](docs/testing.md). Independent simulation evidence is distributed separately. Human validation remains outstanding.

## 1.3.0-phase.4 (local development snapshot)

- Added review scheduling with explicit help levels, session resumption, optional confidence calibration and revisable teaching preferences. See [settings and calculations](docs/personnalisation.md).
- Added a static project comparison and cross-project guidance with no automatic destination validation. Check changed prerequisites first and respect voluntary deferrals when resuming.
- Added optional profile 1.1.0 fields and [synthetic experiments](evals/personnalisation.md). The 303 phase 3 tests are unchanged. FSRS is only an optional evaluation input.

## 1.3.0-phase.3 (local development snapshot)

- Adapted teaching, visual explanations, practice, time planning and assessments to observed needs. The main guide loads references selectively.
- Added a per-criterion difficulty history and issuer-controlled corrections to the optional 3.0.0 development contracts. Replayed decisions retain the original independent evidence requirements.
- Added static call tracing, a verified synthetic comparison and targeted regression tests. See [the operating notes](docs/moteur.md) and [the conversation protocol](evals/dialogues_moteur.md).
- Preserved the 235 phase 2 regression tests. Simulated conversations do not establish learning effectiveness for people.

## 1.3.0-phase.2 (unreleased)

- Corrected elapsed time lower bounds for incomplete attempt records and exact arithmetic for integral JSON decimals.
- Added an optional target per capability in assessment contract 3.0.0. Original 2.x records retain their meanings.
- Added goal selection, placement choices, dependency mapping, auditable weighted progress and per-operation capability checks.
- Added opt-in local profiles and non-authoritative historical imports. See [the formulas and examples](docs/fondations.md).
- Added regression tests and synthetic integration scenarios. This development snapshot remains subject to review.

## 1.2.2

- Bound the public assessment rule, ordered subject and pseudonymous sitting to a separately retained opening record in export contract 2.2.0. Conflicting or missing evidence holds progression while preserving grades.
- Accepted mixed synthesis assessments, enforced the order of learner tasks and reduced false positives on generic mode labels in private marking criteria.
- Added equal-input and ordering cases for three example programs. Reconciled active reminders, linked working time and final submission with session status.

## 1.2.1

- Applied individual sitting and competency thresholds, minimum counts and prerequisite timing to each mastery decision. Weighted grades, supported objectives and earned progression can be checked separately.
- Verified course validation objectives and the availability of a practical path, including conflicting first exposures. Extended checks for private grading criteria in every public assessment.
- Added learner time zones, fresh practice for review credit and measured-duration checks. Export contract 2.1.0 adds the IANA field. The reader also accepts original 2.0.0 envelopes and checks their evidence.
- Strengthened private cases for all nine examples. Clarified signed products, durations above a day and the handling of an invalid station source in training.
- Refined first hints on block syntax and concrete debugging inputs. Added targeted regression and conversation tests, with results and limits in [validation](docs/validation.md).
- Read behavioral JSONL by physical records so a Unicode line separator in a model answer stays inside that answer.

## 1.2.0

- Strengthened four autonomous exercise test sets and added mutation checks, alternative solutions, the collections branch and two testable projects.
- Introduced export contract 2.0.0. Documented grades, declared scores and mastery now have separate representations. Evidence binds assessed objectives to ordered final submissions, content fingerprints, context attestations and earlier prerequisites.
- Added checks for active reminders, concrete retrieval tasks, revision evidence, chronology, student projections and recognizable confidential information.
- Supplying the teacher material checks every autonomous catalogue task for known reserved content, including tasks outside the selected student exam.
- Clarified how to use facts from read tools during an exam. Condensed the tutor entrypoint and its routine decision rules.
- Added portable schema validation, a synthetic case bank, replayable Codex comparison and public installation and provenance documentation.

## 1.1.0

Refined session opening, optional motivation and energy, time budgeting, code-quality feedback and progression after correction. The export examples used schema version 1.0.0.

## 1.0.0

Introduced the conversational tutor, staged assistance, autonomous evaluations, spaced reviews and initial export contracts.
