"""szl-mesh island exchange over S3-compatible storage (Cloudflare R2).

Asynchronous, receipt-passing mesh (SALAD_MESH_DESIGN.md section 3): islands never
talk to each other; they publish content-addressed artifacts plus a manifest to a
private bucket and pull each other's manifests from it.

Layout inside the bucket:
    blobs/sha256/<hex>                         file bytes, content-addressed
    islands/<island>/<round>/manifest.json     manifest (write-once)

Manifest fields: files {relpath: sha256}, prev_manifest_sha256, island, round,
verifier_sha256, pool_sha256, image_digest, salad_machine_id, created_utc.

Properties:
  * Idempotent: a blob is uploaded only if its key is absent; a manifest is
    written once. Re-publishing identical content is a no-op; publishing
    different content to an existing island/round raises ManifestConflict.
  * Verified: pull checks every file's sha256 and the manifest's policy fields
    (pool, verifier, image) before writing anything to disk.
  * No secrets in code: bucket comes from SZL_MESH_BUCKET, endpoint from
    R2_ENDPOINT, credentials from R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY (or the
    standard AWS_* variables) read at runtime. Never put an HF token on a node.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
from pathlib import Path, PurePosixPath
from typing import Dict, List, Optional, Protocol

# PHI-free league pool v1.1 (67,102 rows): szl-mesh-pool-phi-free-v1.1.jsonl
POOL_SHA256_V1_1 = "61367db4fa4977f907494c9b945f5ab44643a706f7d419eaa90dd2dcc3bffa92"
SCHEMA = "szl.mesh.manifest/v1"
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


class ExchangeError(Exception):
    pass


class ManifestConflict(ExchangeError):
    pass


class VerificationError(ExchangeError):
    pass


class Store(Protocol):
    def exists(self, key: str) -> bool:
        raise NotImplementedError
    def put(self, key: str, data: bytes) -> None:
        raise NotImplementedError
    def put_if_absent(self, key: str, data: bytes) -> bool:
        raise NotImplementedError
    def get(self, key: str) -> bytes:
        raise NotImplementedError
    def list(self, prefix: str) -> List[str]:
        raise NotImplementedError


class MemoryStore:
    """In-memory store for tests and dry runs."""

    def __init__(self) -> None:
        self.objects: Dict[str, bytes] = {}
        self.puts = 0

    def exists(self, key: str) -> bool:
        return key in self.objects

    def put(self, key: str, data: bytes) -> None:
        self.puts += 1
        self.objects[key] = bytes(data)

    def put_if_absent(self, key: str, data: bytes) -> bool:
        if key in self.objects:
            return False
        self.put(key, data)
        return True

    def get(self, key: str) -> bytes:
        if key not in self.objects:
            raise KeyError(key)
        return self.objects[key]

    def list(self, prefix: str) -> List[str]:
        return sorted(k for k in self.objects if k.startswith(prefix))


class S3Store:
    """S3-compatible store (R2). Configuration is read from the environment."""

    def __init__(self, bucket: Optional[str] = None, endpoint: Optional[str] = None, client=None) -> None:
        self.bucket = bucket or os.environ.get("SZL_MESH_BUCKET")
        if not self.bucket:
            raise ExchangeError("SZL_MESH_BUCKET is not set")
        if client is None:
            import boto3  # imported lazily so tests and dry runs need no boto3
            endpoint = endpoint or os.environ.get("R2_ENDPOINT")
            kw = {"region_name": "auto"}
            if endpoint:
                kw["endpoint_url"] = endpoint
            ak, sk = os.environ.get("R2_ACCESS_KEY_ID"), os.environ.get("R2_SECRET_ACCESS_KEY")
            if ak and sk:
                kw["aws_access_key_id"], kw["aws_secret_access_key"] = ak, sk
            client = boto3.client("s3", **kw)
        self.c = client

    def exists(self, key: str) -> bool:
        try:
            self.c.head_object(Bucket=self.bucket, Key=key)
            return True
        except Exception as e:  # botocore ClientError 404
            code = str(getattr(e, "response", {}).get("Error", {}).get("Code", ""))
            if code in ("404", "NoSuchKey", "NotFound"):
                return False
            raise

    def put(self, key: str, data: bytes) -> None:
        self.c.put_object(Bucket=self.bucket, Key=key, Body=data)

    def put_if_absent(self, key: str, data: bytes) -> bool:
        """Atomic create-if-absent (If-None-Match: *). False if the key already exists."""
        try:
            self.c.put_object(Bucket=self.bucket, Key=key, Body=data, IfNoneMatch="*")
            return True
        except Exception as e:
            resp = getattr(e, "response", {}) or {}
            code = str(resp.get("Error", {}).get("Code", ""))
            status = resp.get("ResponseMetadata", {}).get("HTTPStatusCode")
            if code in ("PreconditionFailed", "412") or status == 412:
                return False
            raise

    def get(self, key: str) -> bytes:
        return self.c.get_object(Bucket=self.bucket, Key=key)["Body"].read()

    def list(self, prefix: str) -> List[str]:
        keys: List[str] = []
        for page in self.c.get_paginator("list_objects_v2").paginate(Bucket=self.bucket, Prefix=prefix):
            keys.extend(o["Key"] for o in page.get("Contents", []))
        return sorted(keys)


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def blob_key(h: str) -> str:
    return "blobs/sha256/%s" % h


def manifest_key(island: str, rnd: int) -> str:
    return "islands/%s/%06d/manifest.json" % (island, rnd)


def canonical(obj: dict) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def _check_name(island: str) -> None:
    if not _NAME.match(island):
        raise ExchangeError("bad island name %r" % island)


def _safe_rel(p: str) -> str:
    pp = PurePosixPath(p)
    if pp.is_absolute() or ".." in pp.parts or p in ("", "."):
        raise VerificationError("unsafe path in manifest: %r" % p)
    return str(pp)


def build_manifest(src: Path, island: str, rnd: int, *, prev_manifest_sha256: Optional[str],
                   verifier_sha256: str, image_digest: str, pool_sha256: str = POOL_SHA256_V1_1,
                   salad_machine_id: Optional[str] = None, created_utc: Optional[str] = None) -> dict:
    _check_name(island)
    if rnd < 0:
        raise ExchangeError("round must be >= 0")
    for name, v in (("verifier_sha256", verifier_sha256), ("pool_sha256", pool_sha256)):
        if not _HEX64.match(v or ""):
            raise ExchangeError("%s must be 64 lowercase hex" % name)
    if prev_manifest_sha256 is not None and not _HEX64.match(prev_manifest_sha256):
        raise ExchangeError("prev_manifest_sha256 must be 64 lowercase hex or None")
    if not re.match(r"^sha256:[0-9a-f]{64}$", image_digest or ""):
        raise ExchangeError("image_digest must be sha256:<64 hex>")
    files = {}
    for p in sorted(Path(src).rglob("*")):
        if p.is_file():
            files[PurePosixPath(p.relative_to(src)).as_posix()] = sha256_bytes(p.read_bytes())
    if not files:
        raise ExchangeError("nothing to publish in %s" % src)
    return {
        "schema": SCHEMA, "island": island, "round": rnd, "files": files,
        "prev_manifest_sha256": prev_manifest_sha256, "verifier_sha256": verifier_sha256,
        "pool_sha256": pool_sha256, "image_digest": image_digest,
        "salad_machine_id": salad_machine_id or os.environ.get("SALAD_MACHINE_ID", "UNKNOWN"),
        "created_utc": created_utc or _dt.datetime.now(_dt.timezone.utc).isoformat(),
        "signed": False,
    }


def publish(store: Store, src: Path, manifest: dict) -> str:
    """Upload missing blobs, then write the manifest once. Returns the manifest sha256."""
    src = Path(src)
    uploaded = 0
    for rel, h in manifest["files"].items():
        data = (src / _safe_rel(rel)).read_bytes()
        if sha256_bytes(data) != h:
            raise VerificationError("file changed since manifest was built: %s" % rel)
        bk = blob_key(h)
        if store.exists(bk):
            if sha256_bytes(store.get(bk)) != h:
                raise VerificationError("existing blob is corrupt at %s" % bk)
        else:
            store.put(bk, data)
            uploaded += 1
    body = canonical(manifest)
    mk = manifest_key(manifest["island"], manifest["round"])
    def _same(existing: dict) -> bool:
        a = {k: v for k, v in existing.items() if k != "created_utc"}
        b = {k: v for k, v in manifest.items() if k != "created_utc"}
        return a == b

    if store.exists(mk):
        existing = json.loads(store.get(mk))
        if not _same(existing):
            raise ManifestConflict("%s already exists with different content" % mk)
        return sha256_bytes(canonical(existing))
    if store.put_if_absent(mk, body):
        return sha256_bytes(body)
    # Lost a race with a concurrent publisher: accept only an identical manifest.
    existing = json.loads(store.get(mk))
    if not _same(existing):
        raise ManifestConflict("%s was written concurrently with different content" % mk)
    return sha256_bytes(canonical(existing))


def read_manifest(store: Store, island: str, rnd: int) -> dict:
    return json.loads(store.get(manifest_key(island, rnd)))


def check_policy(m: dict, *, expect_pool: str = POOL_SHA256_V1_1, expect_verifier: Optional[str] = None,
                 expect_image: Optional[str] = None) -> List[str]:
    """Coordinator acceptance rules; returns a list of reasons (empty = accept)."""
    why = []
    if m.get("schema") != SCHEMA:
        why.append("schema %r" % m.get("schema"))
    if m.get("pool_sha256") != expect_pool:
        why.append("pool_sha256 mismatch")
    if not expect_verifier:
        why.append("verifier pin required")
    elif m.get("verifier_sha256") != expect_verifier:
        why.append("verifier_sha256 mismatch")
    if not expect_image:
        why.append("image pin required")
    elif m.get("image_digest") != expect_image:
        why.append("image_digest mismatch")
    for rel, h in (m.get("files") or {}).items():
        try:
            _safe_rel(rel)
        except VerificationError as e:
            why.append(str(e))
        if not _HEX64.match(str(h)):
            why.append("bad sha256 for %s" % rel)
    return why


def pull(store: Store, island: str, rnd: int, dest: Path, **policy) -> dict:
    """Fetch and verify an island round into dest. Existing correct files are kept."""
    m = read_manifest(store, island, rnd)
    why = check_policy(m, **policy)
    if why:
        raise VerificationError("; ".join(why))
    staged: Dict[str, bytes] = {}
    dest = Path(dest)
    for rel, h in m["files"].items():
        target = dest / _safe_rel(rel)
        if target.is_file() and sha256_bytes(target.read_bytes()) == h:
            continue
        data = store.get(blob_key(h))
        if sha256_bytes(data) != h:
            raise VerificationError("blob sha256 mismatch for %s" % rel)
        staged[rel] = data
    for rel, data in staged.items():  # write only after every blob verified
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(target.name + ".part")
        tmp.write_bytes(data)
        tmp.replace(target)
    return m


def verify_chain(store: Store, island: str, rnd: int) -> List[int]:
    """Walk prev_manifest_sha256 back to round 0. Returns rounds visited, newest first."""
    seen = []
    cur = rnd
    while True:
        body = store.get(manifest_key(island, cur))
        m = json.loads(body)
        seen.append(cur)
        prev = m.get("prev_manifest_sha256")
        if prev is None:
            if cur != 0:
                raise VerificationError("chain ends at round %d, not 0" % cur)
            return seen
        if cur == 0:
            raise VerificationError("round 0 must not have a predecessor")
        pbody = store.get(manifest_key(island, cur - 1))
        if sha256_bytes(canonical(json.loads(pbody))) != prev:
            raise VerificationError("chain broken between rounds %d and %d" % (cur - 1, cur))
        cur -= 1


def list_rounds(store: Store, island: str) -> List[int]:
    out = []
    for k in store.list("islands/%s/" % island):
        parts = k.split("/")
        if len(parts) == 4 and parts[3] == "manifest.json" and parts[2].isdigit():
            out.append(int(parts[2]))
    return sorted(out)
