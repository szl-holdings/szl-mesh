# szl-mesh

**SZL-MESH node runtime**: convergent CRDT + two-track state + doctrine-pinned DSSE
receipts + doctrine-gated enrollment.

## Scope and data boundary

The maintained package source is in `src/szl_mesh/` and `src/sovereign/`.
Historical mesh run receipts remain under `wave-logs/`, and the OpenTelemetry
observability spine remains independently maintained in `otel-mesh/`.
No input-data acceptance rules are stated. Non-clinical status, patient-data or
PHI acceptance, and synthetic-only operation remain UNKNOWN.

## Source ownership and recovery

The [archive portfolio v2 source-authority contract](https://github.com/szl-holdings/.github/blob/d82ce3a70de2f7194b127c761be4a15c0e1da2d5/docs/ARCHIVE_PORTFOLIO_V2.md)
designates this repository as the active DDIL/CRDT coordination source owner.
The receipts-only commit
[`e55be0e`](https://github.com/szl-holdings/szl-mesh/commit/e55be0e190e436e1b955e986a078fc7cafe36b0e)
removed its package source, tests and release workflow on December 12, 2026.

This recovery restores missing source from its exact parent,
[`a15baa39`](https://github.com/szl-holdings/szl-mesh/commit/a15baa39bb4956a79b3fed29c0d5162a9a85af44).
The current license, provenance, contribution and security files, security
workflows, telemetry subtree, and historical receipts are preserved. The earlier
README accurately described the deleted-source state; package source is present
again in this checkout.

## Limitations

Restored source and passing local tests do not establish a new package release,
a deployed mesh node, or runtime enrollment. The published distribution below
remains a separate artifact; its bytes are not asserted to equal this recovered
source revision.

## Installable distribution

The existing installable distribution is `szl-mesh` `0.1.0`. Python 3.10 or
later is required.

```sh
pip install szl-mesh==0.1.0
```

| Item | Location or status |
|---|---|
| Distribution | [PyPI szl-mesh](https://pypi.org/project/szl-mesh/) `0.1.0` |
| Maintained package source | `src/szl_mesh/` and `src/sovereign/` |
| Package tests | `tests/` |
| Historical run receipts | `wave-logs/` |
| OpenTelemetry spine | [`otel-mesh/`](otel-mesh/) |
| License | Apache-2.0 |
| Python | 3.10+ |

## Development and release

```sh
python -m pip install --require-hashes -r requirements-dev.lock.txt
python -m pip install --no-deps -e .
```

The development lock covers Python 3.10 and later, the package, its optional
canonical receipt spine, mesh-command API test dependencies, and the test runner.
Its source is `requirements-dev.in`.
The hello example has its own hash-locked requirements and source `.in` file.
CI installs these locks with hash verification before installing local source.

The restored canonical publisher at `.github/workflows/publish-pypi.yml` builds
and checks distributions on pull requests. Publication remains restricted to a
GitHub Release with a matching version tag and the existing `pypi` environment.
This recovery does not bump the version, create a tag, publish a distribution, or
change environment or tag protection. Release-policy and exact-source checks
must qualify the candidate before release.

## OpenTelemetry ownership

The maintained OpenTelemetry observability spine in [`otel-mesh/`](otel-mesh/)
was consolidated on December 16, 2026 from the archived `szl-otel-mesh`
repository. Its `otel-mesh tests` workflow, ownership, and deployment story
remain independent of package-source recovery.

## License history

The `0.1.0` distribution declared Apache-2.0 in its package metadata. The root
`LICENSE` file was added on December 13, 2026 and is preserved by this recovery.

## Related surfaces

- Hugging Face: [SZLHOLDINGS](https://huggingface.co/SZLHOLDINGS)
- Estate index: [szl-portal](https://github.com/szl-holdings/szl-portal/blob/main/ESTATE-INDEX.md)
- Product: [a-11-oy.com](https://a-11-oy.com)

---

README introduced December 13, 2026; source-recovery scope updated December 28, 2026.
