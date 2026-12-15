# szl-mesh exchange (DRAFT)

Island publish/pull for the asynchronous SaladCloud mesh (design: SALAD_MESH_DESIGN.md section 3).
Islands exchange content-addressed artifacts through a private S3-compatible bucket (Cloudflare R2,
`szl-mesh-sink`). Nodes never talk to each other.

- `blobs/sha256/<hex>` holds file bytes; `islands/<island>/<round:06d>/manifest.json` is write-once.
- Publishing is idempotent; a different manifest for an existing island/round raises `ManifestConflict`.
- Pull verifies pool, verifier and image pins plus every sha256 before writing anything to disk.
- `verify_chain` walks `prev_manifest_sha256` back to round 0.
- Pool pin: PHI-free league pool **v1.1**, sha256 `61367db4fa4977f907494c9b945f5ab44643a706f7d419eaa90dd2dcc3bffa92`
  (67,102 rows; supersedes v1 `b456524d…`).

Configuration comes only from the environment: `SZL_MESH_BUCKET`, `R2_ENDPOINT`, `R2_ACCESS_KEY_ID`,
`R2_SECRET_ACCESS_KEY`. No credentials in code. No HF token on any Salad node.

Tests: `python3 -m pytest exchange/tests -q` (in-memory store; moto test runs when moto is installed).

Not done here and needing Stephen's named yes: any mesh run on Salad, any R2 credential change.
