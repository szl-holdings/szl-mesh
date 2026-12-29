import json, sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import szl_mesh_exchange as X

V = "c" * 64
IMG = "sha256:" + "d" * 64


def mk(tmp, name, files):
    d = tmp / name
    for rel, data in files.items():
        p = d / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data)
    return d


def man(src, rnd=0, prev=None, **kw):
    return X.build_manifest(src, "L1", rnd, prev_manifest_sha256=prev, verifier_sha256=V,
                            image_digest=IMG, created_utc="2026-12-14T00:00:00Z", **kw)


def test_pool_hash_is_v11():
    assert X.POOL_SHA256_V1_1.startswith("61367db4")


def test_publish_pull_roundtrip(tmp_path):
    s = X.MemoryStore()
    src = mk(tmp_path, "a", {"adapter/w.safetensors": b"w" * 10, "RECEIPT.json": b"{}"})
    h = X.publish(s, src, man(src))
    assert len(h) == 64
    m = X.pull(s, "L1", 0, tmp_path / "out", expect_verifier=V, expect_image=IMG)
    assert (tmp_path / "out/adapter/w.safetensors").read_bytes() == b"w" * 10
    assert m["pool_sha256"] == X.POOL_SHA256_V1_1


def test_idempotent(tmp_path):
    s = X.MemoryStore()
    src = mk(tmp_path, "a", {"x": b"1", "y": b"1"})  # same content: one blob
    m = man(src)
    h1 = X.publish(s, src, m); n = s.puts
    assert n == 2  # one blob + manifest
    m2 = dict(m, created_utc="later")
    assert X.publish(s, src, m2) == h1 and s.puts == n


def test_conflict(tmp_path):
    s = X.MemoryStore()
    X.publish(s, mk(tmp_path, "a", {"x": b"1"}), man(mk(tmp_path, "a", {"x": b"1"})))
    b = mk(tmp_path, "b", {"x": b"2"})
    with pytest.raises(X.ManifestConflict):
        X.publish(s, b, man(b))


def test_tampered_blob_rejected(tmp_path):
    s = X.MemoryStore()
    src = mk(tmp_path, "a", {"x": b"1"})
    m = man(src); X.publish(s, src, m)
    s.objects[X.blob_key(m["files"]["x"])] = b"evil"
    with pytest.raises(X.VerificationError):
        X.pull(s, "L1", 0, tmp_path / "o", expect_verifier=V, expect_image=IMG)
    assert not (tmp_path / "o" / "x").exists()


def test_policy_rejects_wrong_pool_and_traversal(tmp_path):
    s = X.MemoryStore()
    src = mk(tmp_path, "a", {"x": b"1"})
    m = man(src, pool_sha256="e" * 64); X.publish(s, src, m)
    with pytest.raises(X.VerificationError, match="pool"):
        X.pull(s, "L1", 0, tmp_path / "o", expect_verifier=V, expect_image=IMG)
    bad = dict(m, files={"../etc/passwd": "f" * 64}, pool_sha256=X.POOL_SHA256_V1_1)
    assert any("unsafe" in w for w in X.check_policy(bad))


def test_chain(tmp_path):
    s = X.MemoryStore()
    a = mk(tmp_path, "a", {"x": b"1"}); h0 = X.publish(s, a, man(a, 0))
    b = mk(tmp_path, "b", {"x": b"2"}); X.publish(s, b, man(b, 1, prev=h0))
    assert X.verify_chain(s, "L1", 1) == [1, 0]
    assert X.list_rounds(s, "L1") == [0, 1]
    c = mk(tmp_path, "c", {"x": b"3"}); X.publish(s, c, man(c, 2, prev="0" * 64))
    with pytest.raises(X.VerificationError):
        X.verify_chain(s, "L1", 2)


def test_bad_inputs(tmp_path):
    src = mk(tmp_path, "a", {"x": b"1"})
    with pytest.raises(X.ExchangeError):
        X.build_manifest(src, "../L1", 0, prev_manifest_sha256=None, verifier_sha256=V, image_digest=IMG)
    with pytest.raises(X.ExchangeError):
        X.build_manifest(src, "L1", 0, prev_manifest_sha256=None, verifier_sha256=V, image_digest="latest")


def test_s3store_requires_bucket(monkeypatch):
    monkeypatch.delenv("SZL_MESH_BUCKET", raising=False)
    with pytest.raises(X.ExchangeError):
        X.S3Store(client=object())


def test_s3store_with_moto(tmp_path, monkeypatch):
    moto = pytest.importorskip("moto")
    boto3 = pytest.importorskip("boto3")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing"); monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    with moto.mock_aws():
        c = boto3.client("s3", region_name="us-east-1"); c.create_bucket(Bucket="mesh-test")
        s = X.S3Store(bucket="mesh-test", client=c)
        src = mk(tmp_path, "a", {"x": b"1"})
        X.publish(s, src, man(src))
        assert s.exists(X.manifest_key("L1", 0)) and not s.exists("nope")
        X.pull(s, "L1", 0, tmp_path / "o", expect_verifier=V, expect_image=IMG)
        assert (tmp_path / "o/x").read_bytes() == b"1"


def test_pull_requires_verifier_and_image_pins(tmp_path):
    s = X.MemoryStore()
    src = mk(tmp_path, "a", {"x": b"1"})
    X.publish(s, src, man(src))
    with pytest.raises(X.VerificationError, match="pin required"):
        X.pull(s, "L1", 0, tmp_path / "o")
    with pytest.raises(X.VerificationError, match="verifier pin required"):
        X.pull(s, "L1", 0, tmp_path / "o", expect_image=IMG)
    X.pull(s, "L1", 0, tmp_path / "ok", expect_verifier=V, expect_image=IMG)
    assert (tmp_path / "ok" / "x").read_bytes() == b"1"


def test_corrupt_existing_blob_fails_publish(tmp_path):
    s = X.MemoryStore()
    src = mk(tmp_path, "a", {"x": b"1"})
    m = man(src)
    s.objects[X.blob_key(m["files"]["x"])] = b"corrupt"
    with pytest.raises(X.VerificationError, match="corrupt"):
        X.publish(s, src, m)
    assert not s.exists(X.manifest_key("L1", 0))


def test_concurrent_manifest_write_is_write_once(tmp_path):
    s = X.MemoryStore()
    src = mk(tmp_path, "a", {"x": b"1"})
    other = mk(tmp_path, "b", {"x": b"2"})
    m = man(src)
    real = s.put_if_absent

    def racy(key, data):
        # Another worker writes a different manifest between our check and our write.
        s.objects[key] = X.canonical(man(other))
        return real(key, data)

    s.put_if_absent = racy
    with pytest.raises(X.ManifestConflict):
        X.publish(s, src, m)
    assert json.loads(s.get(X.manifest_key("L1", 0)))["files"] == man(other)["files"]
