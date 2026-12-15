"""Owner approval verification for the ouroboros GPU fire gate.

Fail-closed. The gate no longer trusts any file an agent can write (such as the
legacy ``owner_armed.marker`` "yes" file). An approval is a JSON record plus an
OpenSSH signature over those exact bytes, verified with ``ssh-keygen -Y verify``
against the public keys committed in ``approval/allowed_signers``. Agents never
hold the private key, so they can write a record but cannot make one verify.

Trust anchor: the allowed_signers file is read from this repository checkout,
never from the state dir or an environment variable. Changing it is a code
change that goes through CODEOWNERS review on a protected branch.

Standard library only; shells out to ``ssh-keygen`` (OpenSSH >= 8.0).
"""

import datetime
import json
import os
import re
import subprocess
import tempfile

APPROVAL_NAME = 'owner_approval.json'
SIGNATURE_NAME = 'owner_approval.json.sig'
SIGNATURE_NAMESPACE = 'szl-gpu-fire@szl-holdings'
SCHEMA = 'szl.gpu-fire-approval.v1'
SCOPE = 'gpu-fire'
MAX_TTL_SECONDS = 24 * 3600
MAX_RECORD_BYTES = 16 * 1024
DEFAULT_ALLOWED_SIGNERS = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), 'approval', 'allowed_signers'
)
_PRINCIPAL_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._@+-]{0,63}$')


def _parse_time(value):
    if not isinstance(value, str) or not value.endswith('Z'):
        raise ValueError('timestamp must be UTC ISO-8601 ending in Z')
    parsed = datetime.datetime.fromisoformat(value[:-1] + '+00:00')
    return parsed.astimezone(datetime.timezone.utc)


def _has_trusted_key(allowed_signers):
    try:
        with open(allowed_signers, 'r', encoding='utf-8') as handle:
            return any(
                line.strip() and not line.lstrip().startswith('#')
                for line in handle
            )
    except OSError:
        return False


def verify_owner_approval(state_dir, allowed_signers=None, now=None):
    """Return (ok, reason). ok is True only for a valid, signed, unexpired record."""
    allowed_signers = allowed_signers or DEFAULT_ALLOWED_SIGNERS
    try:
        if not _has_trusted_key(allowed_signers):
            return False, 'no trusted approver key in allowed_signers'
        record_path = os.path.join(state_dir, APPROVAL_NAME)
        sig_path = os.path.join(state_dir, SIGNATURE_NAME)
        if not (os.path.isfile(record_path) and os.path.isfile(sig_path)):
            return False, 'signed approval record or signature is missing'
        with open(record_path, 'rb') as handle:
            raw = handle.read(MAX_RECORD_BYTES + 1)
        if len(raw) > MAX_RECORD_BYTES:
            return False, 'approval record too large'
        record = json.loads(raw.decode('utf-8'))
        if not isinstance(record, dict):
            return False, 'approval record is not an object'
        if record.get('schema') != SCHEMA or record.get('scope') != SCOPE:
            return False, 'approval record has wrong schema or scope'
        principal = record.get('approver')
        if not isinstance(principal, str) or not _PRINCIPAL_RE.match(principal):
            return False, 'approval record has an invalid approver'
        issued = _parse_time(record.get('issued_at'))
        expires = _parse_time(record.get('expires_at'))
        current = now or datetime.datetime.now(datetime.timezone.utc)
        if expires <= issued or (expires - issued).total_seconds() > MAX_TTL_SECONDS:
            return False, 'approval lifetime is invalid or longer than 24h'
        if current < issued:
            return False, 'approval is not yet valid'
        if current >= expires:
            return False, 'approval has expired'
        with tempfile.NamedTemporaryFile('wb', delete=False) as payload:
            payload.write(raw)
            payload_path = payload.name
        try:
            with open(payload_path, 'rb') as stdin:
                proc = subprocess.run(
                    [
                        'ssh-keygen', '-Y', 'verify',
                        '-f', allowed_signers,
                        '-I', principal,
                        '-n', SIGNATURE_NAMESPACE,
                        '-s', sig_path,
                    ],
                    stdin=stdin,
                    capture_output=True,
                    timeout=10,
                    check=False,
                )
        finally:
            os.unlink(payload_path)
        if proc.returncode != 0:
            return False, 'approval signature did not verify'
        return True, 'signed approval verified for ' + principal
    except Exception as exc:  # fail closed on any error
        return False, 'approval check failed closed: ' + str(exc)[:120]
