# szl-mesh

**SZL-MESH node runtime**: convergent CRDT + two-track state + doctrine-pinned DSSE
receipts + doctrine-gated enrollment.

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

This repository carries the mesh run receipts under `wave-logs/`. The published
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
