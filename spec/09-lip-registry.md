# Spec 09: LIP Connector Registry (Content-Addressed, Immutable)

**Invention:** none · OUROBOROS absorption lap (additive spec)  
**Doctrine:** v11 LOCKED `749/14/163` · Kernel commit `c7c0ba17`  
**Status:** Spec-only · Implementation pending (this PR adds no code module and no protobuf changes)

---

## 1. Motivation and Provenance

The Latent Interconnect Protocol (LIP, "AI Mindmeld") injects independently
trained specialist representations into a frozen host LLM's residual stream
at slot tokens, mediated by version-pinned connector bundles.

Observed source (cited, not affiliated): PolymathicAI/AI-Mindmeld, upstream
commit `9af4696c730a3600ee16181c71089ede8865954b`, paper arXiv 2610.30215.
Upstream keeps a registry of connector bundles; its semantics are NOT
independently reproduced or verified here.

SZL-MESH does not run connectors. What the mesh can govern, honestly, is the
metadata: which connector bundles exist, under which revisions, with which
content digests, enrolled under which doctrine, and whether they are revoked.
This spec defines that registry as a CRDT-replicated, content-addressed,
immutable ledger of connector metadata entries.

**Prohibition (normative):** mesh nodes never execute, load, or evaluate
connector payloads. The registry is metadata-only. No training of any kind
happens on mesh nodes (standing estate doctrine: Salad-only training).

---

## 2. Registry Entry Structure

Each entry is a JSON document replicated as a CRDT value with a DSSE receipt
(Spec 01):

```json
{
  "type": "szl-mesh/lip-registry/entry/v1",
  "connector_id": "<reverse-DNS or slash-path identifier>",
  "revision": "<monotone integer or semver string>",
  "digest": "<sha256 of canonical entry payload bytes>",
  "slot_token": "<host-LLM slot token the connector targets>",
  "specialist": {
    "name": "<specialist model name>",
    "version": "<pinned version>",
    "digest": "<sha256 of specialist weights, if published>"
  },
  "host_model": {
    "name": "<frozen host LLM name>",
    "version": "<pinned version>"
  },
  "provenance": {
    "training_authority": "salad" | "none",
    "evidence": ["<receipt or citation URIs>"]
  },
  "enrolled_at": "<RFC 3339 timestamp>",
  "enrollment_receipt": "<DSSE receipt URI per Spec 01>"
}
```

The `digest` field content-addresses the entry: it is computed over the
canonical (UTF-8, LF, sorted-key) JSON serialization of all fields except
`digest` itself.

---

## 3. Content Addressing and Immutability

1. Entries are **immutable**. There is no update-in-place. A corrected entry
   is a new entry with a new `revision`.
2. The registry key is the pair `(connector_id, revision)`.
3. **Same-key conflicts are Byzantine evidence, never last-write-wins.**
   Two well-formed entries with the same `(connector_id, revision)` but
   different `digest` values are retained side-by-side and escalated per
   Spec 04 (Byzantine corroboration). LWW resolution of a registry conflict
   is prohibited.
4. Identical bytes are idempotent: an entry whose full canonical bytes match
   an existing entry is a no-op re-assertion.

---

## 4. Revocation by Tombstone

Revocation follows Spec 06 (grow-only CRDT revocation set). A tombstone is:

```json
{
  "type": "szl-mesh/lip-registry/tombstone/v1",
  "connector_id": "<identifier>",
  "revision": "<revision being revoked>",
  "reason": "<human-readable reason>",
  "revoked_at": "<RFC 3339 timestamp>",
  "revocation_receipt": "<DSSE receipt URI per Spec 01>"
}
```

Tombstones never delete entry bytes. A revoked entry remains readable for
audit but MUST be reported as revoked by any registry view. Tombstones are
grow-only and monotone; un-revocation is not defined in v1.

---

## 5. Doctrine-Gated Enrollment

Enrollment of a new entry extends Spec 05 (doctrine-gated certificate
enrollment). The enrolling node must present a valid enrollment certificate
whose doctrine version matches the mesh's locked doctrine version.

The enrollment write carries a DSSE receipt (Spec 01) binding the entry bytes
to the enrolling node identity. Entries lacking a verifiable enrollment
receipt are quarantined as unverified, never merged as authoritative.

---

## 6. Honesty Labels

Every human-facing registry view MUST surface, per entry:

| Label | Meaning |
| --- | --- |
| observed | Read directly from cited upstream material |
| derived | Consequence of observed material, not itself observed |
| proposed | SZL design with no upstream counterpart |
| unverified | Claim present in input material, not checked |

This spec's entry schema is **proposed**. The upstream registry's existence
and version-pinning behavior are **observed** (upstream commit `9af4696c`).
Nothing in this spec claims upstream conformance or endorsement.
NOT affiliated with Polymathic AI.

---

## 7. Fixtures

Machine-readable fixtures accompany this spec (data only, no code):

- `tests/fixtures/lip_registry/connector_entry_v1.json` - one well-formed entry
- `tests/fixtures/lip_registry/tombstone_v1.json` - one well-formed tombstone
- `tests/fixtures/lip_registry/byzantine_conflict_v1.json` - same-key
  different-digest pair, labeled as Byzantine evidence, asserting they
  must coexist

Implementation PRs MUST consume these fixtures in tests before any `src/`
registry module lands.

---

*Doctrine v11 LOCKED 749/14/163 · Registry semantics: proposed (no upstream
conformance claimed)*  
*References: [Spec 01 DSSE Receipts](spec/01-dsse-receipts.md) ·
[Spec 04 Byzantine Corroboration](spec/04-byzantine-corroboration.md) ·
[Spec 05 Doctrine-Gated Enrollment](spec/05-doctrine-gated-enrollment.md) ·
[Spec 06 CRDT Revocation](spec/06-crdt-revocation.md) ·
PolymathicAI/AI-Mindmeld commit `9af4696c` · arXiv 2610.30215*
