# szl-mesh

**SZL-MESH node runtime**: convergent CRDT + two-track state + doctrine-pinned DSSE
receipts + doctrine-gated enrollment.

## Scope and data boundary

The repository carries receipts emitted by mesh runs under `wave-logs/mesh/`; it is not the package source. No input-data acceptance rules are stated. Non-clinical status, patient-data or PHI acceptance, and synthetic-only operation are UNKNOWN.

## What this is NOT

- This repository is not the package source or the build source for the published PyPI distribution.
- The installable distribution identified by the excerpt is `szl-mesh` `0.1.0`; other versions are not stated.
- Python 3.10 or later is required.
- Clinical-use status and rules for patient data, PHI, or synthetic-only operation are not stated and are UNKNOWN.

```
pip install szl-mesh==0.1.0
```

| | |
|---|---|
| Distribution | [`pypi.org/project/szl-mesh`](https://pypi.org/project/szl-mesh/) `0.1.0` |
| License | Apache-2.0 (declared in distribution metadata; file added here 2026-12-13) |
| Python | 3.10+ |
| What is in this repo | `wave-logs/mesh/` — receipts emitted by mesh runs. **Not** the package source. |

## What this repository is, and is not

This repository carries the mesh run receipts under `wave-logs/`. It is also the
maintained home of the OpenTelemetry observability spine in [`otel-mesh/`](otel-mesh/)
(consolidated 2026-12-16 from the archived `szl-otel-mesh` repository and tested by
the `otel-mesh tests` workflow). The published
distribution on PyPI (`0.1.0`) is what consumers install today; this repository is
not the build source for it. That is stated plainly because the two used to be
confused: a public, installable package whose repository had no README and no
LICENSE file.

## Licence history

The `0.1.0` distribution has always declared `License-Expression: Apache-2.0` in its
metadata. The file `LICENSE` was absent from this repository until 2026-12-13, when
it was added so the repo matches the metadata instead of contradicting it.

## Related surfaces

- Hugging Face: [`huggingface.co/SZLHOLDINGS`](https://huggingface.co/SZLHOLDINGS)
- Estate index and gap register: [`szl-portal`](https://github.com/szl-holdings/szl-portal/blob/main/ESTATE-INDEX.md)
- Product surface: [`a-11-oy.com`](https://a-11-oy.com)

---

*Added 2026-12-13 by the CTO seat. Additive only: no existing file was modified.*
