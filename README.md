# Python Tutor

**Official stable release · 1.2.2.** The installation commands below still target the stable release.

**1.3.0-beta.1 is in preparation.** To try its ZIP in a separate project, follow the [beta guide in French](docs/candidate.md). [Changes since 1.2.2](docs/changements.md) · [Optional feedback](docs/retour.md) · [Study protocol](docs/experience.md). Human learning outcomes remain unmeasured.

[![Python tests](https://github.com/Titivalto/python-tutor-skill/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Titivalto/python-tutor-skill/actions/workflows/tests.yml) [![Latest release](https://img.shields.io/github/v/release/Titivalto/python-tutor-skill)](https://github.com/Titivalto/python-tutor-skill/releases/latest) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[Français](README.fr.md) · [Tests and benchmark](docs/testing.md) · [Export contracts](docs/schemas.md)

Python Tutor is an adaptive conversational Python tutoring skill with versioned export contracts. It works from a learner’s prior knowledge, available time and chosen level of assistance. It also supports teachers preparing practice, oral examinations and learner-facing assessments. The teaching materials are in French. The tutor follows the learner’s language.

## Quick install

With Node.js 22.20 or newer and npm, run this in the repository where you want to use Codex. The command installs the tagged release in `.agents/skills/python-tutor`.

```sh
npx skills add Titivalto/python-tutor-skill@v1.2.2 --skill python-tutor -a codex -y
```

For an account-wide installation, append `-g`. If you already have a copy, [back it up before updating](#update-uninstall-or-restore). You can also [install the release ZIP](#install-in-codex).

Open a new Codex conversation and try this exchange.

> **Learner** — `$python-tutor` I have five minutes to understand `range(2, 7, 2)`. Start with a prediction.
>
> **Tutor** — Which numbers do you expect `list(range(2, 7, 2))` to contain?
>
> **Learner** — I think the last number is 7. One hint?
>
> **Tutor** — What does the third argument of `range` tell you about the gap between consecutive numbers?

## Try a session

- “I know variables and have 12 minutes. Teach me the first Python condition and let me try before you give a hint.”
- “I keep missing the final value of a range. Give me a prediction task, then let me decide whether I need a hint.”
- “Run an unassisted oral exam on these two loops, one question at a time. Wait for my final submission.”
- “Using the supplied project copy, help me predict which caller is affected by changing this boundary.”

An exercise may use a small worked example, a prediction, independent practice or a real project excerpt. Release 1.2.2 counts each scored final submission toward the grade. Progression requires the structured learner-facing rule and the issuer’s opening record. A conflicting grading record leaves mastery and dependent work pending. The default mastery rule uses two independent contexts and thresholds announced before the assessment. Revision suggestions use configurable intervals of 3, 7, 15 and 30 days. A copyable checkpoint supports resumption when durable storage is unavailable.

The issuer retains the actual learner packet and its opening register outside the grader’s write access. Supply the register with `--ouvertures` when checking progression. For two scores of 92% and 95% against three required proofs at 94%, the grade is 93.5% and one submission meets the cutoff. [Contracts and full command](docs/schemas.md)

## Install in Codex

1. Unpack the release. Verify that the extracted directory is named `python-tutor` and directly contains `SKILL.md`.
2. For **your user account**, copy that directory to `~/.agents/skills/python-tutor`. For **one project**, use `.agents/skills/python-tutor` directly under the chosen repository. On Windows, `~` denotes your user profile directory. Install one copy in the chosen scope to keep selection unambiguous.
3. Open a new Codex conversation. Enter `$python-tutor` followed by a learning request or ask for Python tutoring in natural language. A straightforward development request can use the normal coding workflow.

The Markdown tutor needs an agent supporting Agent Skills. The optional validator and regression suite use Python 3.11+ and the dependencies in `requirements-dev.txt`. The benchmark additionally needs a signed-in Codex CLI that supports ephemeral app-server threads and dynamic tools. See [Codex skill discovery](https://learn.chatgpt.com/docs/build-skills) and the [Agent Skills specification](https://agentskills.io/specification).

## Update, uninstall or restore

For an update, save the whole previous directory and its checksum **outside all skill discovery directories**. Verify the new release hash supplied with the distribution. Replace the selected directory with the newly extracted one and start a fresh conversation. Keep learner data in its separately authorized location. Contract 2 includes a [manual migration procedure](docs/schemas.md#migrating-a-100-export) for existing exports.

To disable the tutor temporarily, move its directory outside the discovery tree and open a new conversation. Move it back to re-enable it. To uninstall, remove the installed copy after saving any backup you want to keep. To restore an earlier version, check its backup hash and place the original directory back at the same installation path. Keep historical exports with the release that produced them.

## Example learning path

The fictional catalogue starts with values, then offers independent branches for conditions and collections. Each competency has a course, practice and one assessment containing two independent exercises. Once the required skills are established, a guided measurement summary and an autonomous waiting-list project use the skills together. See the [catalogue](assets/templates/catalogue.exemple.json), [sample student exam](assets/templates/examen.exemple.json) and [teacher material](assets/templates/prive.exemple.json). All published solutions are demonstration data. Use new tasks for a real exam.

## What has been measured

[Validation notes](docs/validation.md) distinguish deterministic checks, model behavior and platform coverage. Classroom learning, delayed transfer and long-term retention have not been measured. The assistant can reason about a submission and validate the structure of an export. A trusted examiner still assesses task novelty and actual independence. Student code execution needs an external, authorized sandbox. Access control, durable storage and delivered notifications require a host providing those capabilities.

[MIT license](LICENSE) · [Provenance and attribution](PROVENANCE.md) · [Release notes](CHANGELOG.md)
