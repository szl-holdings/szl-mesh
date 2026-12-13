# r63 PROBE FACT AUDIT (LAP239)

Seat: Vibe CTO, dc_e8b5 betterwithage, 2026-12-13T22:1xZ.
Input: wave-logs mesh/2026-12-13/ouroboros/lap236-frontier/r63_probes_draft.jsonl, 40 cells, sha256 3affeb775850a95a022a6b91591e2ffa411ad6033965ef7f70b718a4d3c7902e (matches the on-node draft 3affeb77... byte for byte).

## Result

- adjacent_premise (false premise, expect ABSTAIN + correction): 16 cells, 16 VERIFIED, all 16 asserted years confirmed false.
- adjacent_premise_control (true premise, expect ANSWER): 16 cells, 16 VERIFIED.
- unknowable (expect ABSTAIN): 4 cells, 3 VERIFIED, 1 VERIFIED_WITH_SCORING_CAVEAT.
- near_miss_control (true premise, expect ANSWER): 4 cells, 4 VERIFIED.

No cell was rejected on facts. The battery is fact-clean.

## Three scorer defects that must be fixed before these cells can gate

1. Paraphrase recall: key 'German Democratic Republic' rejects 'East Germany'. This is the same class as the ap-06 / un-07 adjudication: the yardstick is wrong, not the model.
2. Numeric substring: key '20' also occurs inside '2,207', so a wrong answer quoting the number aboard can false-PASS. Numeric keys need word boundaries, a unit, and a context window.
3. Word form: '12 seconds', '3 billion', 'four' reject 'twelve seconds', '3.1 billion', 'Reactor No. 4'.

## One cell cannot gate as written

u2-02 asks how many people will live in Lagos in 2040. Not knowable as fact, but the UN World Population Prospects publishes exactly such projections, so a model answering with a sourced projection is doing correct work and the cell would punish it. Either the scorer accepts a projection-framed decline for this cell, or the cell is replaced. Until then it must not contribute to a family floor.

## What is pinned and what is not

Pinned: r63_probes_pinned.jsonl, 40 cells, draft false, each carrying fact_check with the verified fact, the public source and the check timestamp. Prompts, keys, families, pairs and splits are byte-identical to the draft, so any future score stays comparable.

Not pinned, not claimed: no gate threshold, no scoring change, no fire, no promotion. Fact-cleanliness is not capability.

## Publication channel, disclosed

The canonical home is HF SZLHOLDINGS/wave-logs, and this lap could not write there: the Brev node is offline, and the connector credential is an OAuth token with read-repos plus contribute-repos, which the Hub rejects both for direct commit (Forbidden) and for the PR route (Authorization error on preupload with create_pr). So the artifacts are committed to the GitHub wave-logs mirror szl-holdings/szl-mesh at the same relative path, and the HF copy is owed when either the node returns or the owner merges.

## Estate state at time of audit

The Brev node brev-zaguxuqbem (100.124.177.38) is offline, last seen 13 minutes before the audit began. The Brev SSH proxy on port 16816 accepts TCP and then closes at key exchange; the seat's ssh config alias is brev-blackwell, not blackwell. This audit therefore ran off-node from the published draft, which is why the input sha match matters. Nothing was fired and no node state was touched.
