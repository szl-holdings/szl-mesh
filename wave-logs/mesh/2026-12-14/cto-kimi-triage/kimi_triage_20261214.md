# Kimi triage of the 16 open pull requests in szl-holdings/a11oy

Orchestrated 2026-12-14 by the Vibe CTO seat on the desktop-commander rail (dc_e8b5 / betterwithage).
Worker: `kimi-k3.1-pro:cloud` through the local ollama rail on brev-zaguxuqbem, temperature 0,
strict JSON reply, validated against a fixed taxonomy, one retry per item.
No merge, no push, no spend, no launch. Read-only inputs: public PR titles, authors, head refs, draft flags and body excerpts.

**Provenance.** queue.json sha256 `82d8828a…` (16 records), out.jsonl sha256 `c8b856cd…` (59 rows, 23 valid, 16 unique),
worker script sha256 `dd739410…`, 16 of 16 items produced a schema-valid verdict on the first accepted attempt after
the token budget was raised from 300 to 1200.

| PR | draft | kind | risk | action | verification |
| --- | --- | --- | --- | --- | --- |
| [#4426](https://github.com/szl-holdings/a11oy/pull/4426) | no | ci-fix | high | needs-owner | supported |
| [#4425](https://github.com/szl-holdings/a11oy/pull/4425) | no | ci-fix | low | merge-ready-review | supported |
| [#4423](https://github.com/szl-holdings/a11oy/pull/4423) | no | automation | low | merge-ready-review | supported |
| [#4422](https://github.com/szl-holdings/a11oy/pull/4422) | no | ci-fix | medium | merge-ready-review | supported |
| [#4418](https://github.com/szl-holdings/a11oy/pull/4418) | no | ci-fix | low | needs-owner | **unsupported attribute** ("draft Lane A PR", but the API says not a draft) |
| [#4415](https://github.com/szl-holdings/a11oy/pull/4415) | no | docs | low | merge-ready-review | supported |
| [#4413](https://github.com/szl-holdings/a11oy/pull/4413) | **yes** | ci-fix | high | needs-owner | supported |
| [#4412](https://github.com/szl-holdings/a11oy/pull/4412) | no | feature | medium | blocked | supported ("Stacked follow-up to #4399") |
| [#4410](https://github.com/szl-holdings/a11oy/pull/4410) | no | ci-fix | medium | merge-ready-review | supported |
| [#4403](https://github.com/szl-holdings/a11oy/pull/4403) | no | ci-fix | high | merge-ready-review | supported |
| [#4399](https://github.com/szl-holdings/a11oy/pull/4399) | no | automation | medium | merge-ready-review | supported |
| [#4394](https://github.com/szl-holdings/a11oy/pull/4394) | no | test | low | merge-ready-review | **unsupported specificity** ("seven passing fixtures"; no count in the record) |
| [#4393](https://github.com/szl-holdings/a11oy/pull/4393) | no | feature | low | merge-ready-review | supported |
| [#4385](https://github.com/szl-holdings/a11oy/pull/4385) | no | ci-fix | high | investigate | supported |
| [#4353](https://github.com/szl-holdings/a11oy/pull/4353) | no | feature | high | needs-owner | supported |
| [#4308](https://github.com/szl-holdings/a11oy/pull/4308) | no | feature | high | needs-owner | supported |

## Verdicts, verbatim from the worker

- **#4426** ci-fix / high / needs-owner. Owner review is warranted because this every-PR workflow change controls eligibility for peer-check waits and squash merges, affecting merge authority if wrong.
- **#4425** ci-fix / low / merge-ready-review. Non-draft Lane A CI fix restores attempt-scoped artifact retention after collection failure; impact is confined to CI evidence upload.
- **#4423** automation / low / merge-ready-review. Automated handle-only metadata refresh with digest and focused-test validation; no execution or provider mutation, with human review required.
- **#4422** ci-fix / medium / merge-ready-review. This fixes a red main CI guard by preserving attestation failure reason codes; the fail-closed runtime verification path warrants careful review.
- **#4418** ci-fix / low / needs-owner. This draft Lane A PR adds CI/test guards for heldout evaluation and explicitly does not close #4407, so the owner must finish it before review.
- **#4415** docs / low / merge-ready-review. This non-draft PR documents the runbook for the OPERATOR_REQUIRED execution-attestation gate; no implementation changes are indicated.
- **#4413** ci-fix / high / needs-owner. Draft changes to solo-merge admission affect protected-main merge safety, so the owner must finish and validate the fail-closed CI fix.
- **#4412** feature / medium / blocked. Stacked on #4399, this adds retained-asset hash verification and tests while leaving payloads and commit operations unchanged, so it depends on its base.
- **#4410** ci-fix / medium / merge-ready-review. The non-draft PR fixes a deterministic Sentra publication failure by admitting shipped runtime modules; the contract change warrants review.
- **#4403** ci-fix / high / merge-ready-review. The non-draft PR fixes missing post-merge publishing that leaves the HF release manifest stale and turns a protected-base check red for every PR.
- **#4399** automation / medium / merge-ready-review. Non-draft re-delivery of #4380 on the required solo/ head, merged to current main, fixes a publisher inventory mismatch blocking publication.
- **#4394** test / low / merge-ready-review. Non-draft PR adds seven passing offline fail-closed HTTP fixtures and leaves production collector, release, deployment, and branch-protection code unchanged.
- **#4393** feature / low / merge-ready-review. Non-draft PR fixes missing social-preview metadata tied to a failing source-contract test on main; the stated scope is limited to discovery metadata.
- **#4385** ci-fix / high / investigate. A container COPY change overwrote the native SPA entry point and caused a cited demo-critical test failure, so the fix needs verification.
- **#4353** feature / high / needs-owner. This changes DSSE signature verification and unknown-keyid handling; a faulty fallback could weaken fail-closed rejection, so security-owner review is needed.
- **#4308** feature / high / needs-owner. Propose-only, owner-gated feature changes abstention and safety-refusal routing, requiring owner review because incorrect merging could affect safety behavior.

## What the orchestrator changed about the worker's output

Nothing was rewritten. Two rows carry claims the record does not support and are marked as such rather than silently accepted:

1. **#4418** is called a draft. The API says `draft: false`. The action (`needs-owner`) survives the correction, the stated reason does not.
2. **#4394** is credited with "seven passing" fixtures. The record contains no count.

Everything else was checked against head ref, title shape, draft flag and body text and holds. Structural agreement: 16 of 16. Reason agreement: 14 of 16.

## Boundaries

Public repository metadata only. No credentials in prompts. Cloud model traffic left the node to the provider.
Nothing merged, nothing promoted, `HOLD`, `signature: UNSIGNED`.
