# Provenance and attribution

Copyright (c) 2026 Timothée Roger. The author initiated Python Tutor and chose its instructional goals, assessment rules and release scope. ChatGPT and Codex assisted with design, drafting, implementation, example generation and validation across versions 1.0, 1.1, 1.2.0, 1.2.1 and 1.2.2. Generated suggestions were reviewed and tested as applicable. The public MIT grant covers original contributions to this package to the extent that the rightsholder may license them. It does not relicense external projects or services.

The anonymized benchmark cases describe fictional learners. The small datasets, projects, corrections and program mutations are teaching and testing fixtures. They do not originate from student submissions. The 34 historical prompts and their criteria come from the independent audit conducted for this project. Eight additional scenarios exercise separate requests. The downloadable skill contains no historical private report, local backup, personal conversation or student record.

## Phase 4 development snapshot

This isolated development branch starts at `6e45f450639636e0a2797b5b0393e01e246bc6e4`. Codex assisted with reversible learning preferences, review scheduling, project comparisons, test fixtures and fictional tutoring trials. Neither learner records nor third-party project sources are bundled. The optional [FSRS experiment](evals/personnalisation.md) loads the separately obtained official [fsrs 6.3.4 package](https://pypi.org/project/fsrs/6.3.4/) only for a synthetic comparison. The package and its source code are not redistributed. The tutoring runtime does not import it. No human learning effect was measured.

## Phase 3 development snapshot

The local development branch starts at `44fa9c329252a5dabe96fb448d22bea4467ebc52`. Codex assisted with the instructional rules, deterministic checks, visual examples and fictional dialogue trials. The synthetic reservation modules remain unchanged. The comparison checks their contents before running temporary copies. No transcript, user recording or private project is bundled. The conversation protocol describes how to repeat the checks. No independent human study has been conducted as part of this phase.

## Phase 2 development snapshot

The draft builds on the 1.2.2 release and its subsequent documentation, sponsorship and CI update. Codex assisted with the changes and synthetic fixtures. The historical reader uses the original Python Tutor 1.1.0 file `assets/schemas/suivi.schema.json`, preserved as `assets/schemas/suivi-1.0.0.schema.json` (SHA-256 `2bfbff0af301eee89e6db609ab63a8cb33f911ad4bde83d363f37102de06a79e`). The capacity examples are fictional. The map cites the existing public reservation fixture in `evals/benchmark/projet`. No learner text, source from a private project or personal profile is part of the new examples.

## Projects consulted for comparison

| Project at the revision examined | Notice in the source |
|---|---|
| [Jane Street Socratic Tutor](https://github.com/janestreet/agent_skills/tree/469868f4489cbdbe178c775a0af05bb6bef63689) | MIT |
| [Mainloop Python Tutor](https://github.com/Mainloop-AI/python-tutor-skill/tree/1b699e212510da66a42819f0b91fcd8aeede22d3) | MIT |
| [Study Skill](https://github.com/mordor-forge/study-skill/tree/4a2ae45945a419dc84fbae58d0312962d5896de8) | README states MIT. The reviewed tree lacks a standalone license text. |
| [InferHaven CodeTrain](https://github.com/InferHaven/agent-skills/tree/a484b80717d01cdca063b0750cdf7bc716c0bba3/codetrain) | Apache-2.0 and NOTICE |
| [Think Before Code](https://github.com/Far-200/think-before-code/tree/92318e2094f714d7038910232627cd7e97035fce) | MIT |

These projects provided points of comparison. Their implementations, exercise banks and license files are not bundled. The earlier reference to FSRS concerned the scheduling approach. Python Tutor uses its own interval rules. Exact text comparison is limited evidence about source identity and cannot resolve every possible translation or ownership question. Check new contributions against their source and retain the relevant notices if material from another project is ever incorporated.

For the V1.2.0 provenance review, the available V1.0, V1.1 and V1.2.0 text and code were checked against the source files examined from those five projects and the FSRS reference. The comparison looked for identical files and contiguous sequences of twelve words, excluding license notices and repository metadata. It found no matching sequence or identical file in that corpus. The missing standalone license in the Study Skill snapshot concerns that external project. No part of that snapshot is distributed here.

## Standards and development tools

The package uses the [Agent Skills specification](https://agentskills.io/specification) and [JSON Schema Draft 2020-12](https://json-schema.org/draft/2020-12). The JSON examples and constraints are authored for Python Tutor. The validator imports the installed [jsonschema](https://github.com/python-jsonschema/jsonschema) library and uses [rfc3339-validator](https://github.com/naimetti/rfc3339-validator) for its date-time format. Users obtain these dependencies separately under their own licenses. No dependency or model weights are redistributed. The standard [MIT license text](https://opensource.org/license/mit) is reproduced in LICENSE.

The 1.2.1 and 1.2.2 changes, opening-record examples and synthetic counterexamples were developed for this project. The validator uses Python’s zoneinfo module and the separately installed [tzdata package](https://pypi.org/project/tzdata/) for IANA time-zone data when needed. Its code and data remain under their respective upstream terms.
