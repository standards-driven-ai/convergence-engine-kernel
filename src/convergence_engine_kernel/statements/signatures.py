"""SSH signatures over a statement's exact bytes, made and checked with `ssh-keygen -Y` (OpenSSH).

Effects: runs ssh-keygen. Signing reads the private key file it is given (or asks the agent or security key that file
names); verifying writes a throwaway allowed-signers file holding only the keys passed in.
"""

import subprocess
import tempfile
from pathlib import Path

from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.statements.model import SIGNATURE_NAMESPACE, SIGNATURE_SUFFIX


def sign_file(path: Path, key_path: Path) -> Path:
    """Sign `path` with the key at `key_path`, writing `{path}.sig`; refused when ssh-keygen fails."""
    signature = path.with_name(path.name + SIGNATURE_SUFFIX)
    signature.unlink(missing_ok=True)
    completed = subprocess.run(
        ["ssh-keygen", "-q", "-Y", "sign", "-f", str(key_path), "-n", SIGNATURE_NAMESPACE, str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0 or not signature.is_file():
        raise InvalidArgument(f"ssh-keygen could not sign {path.name}: {completed.stderr.strip()}")
    return signature


def signature_verifies(data: bytes, signature: bytes, signer_uuid: str, public_keys: tuple[str, ...]) -> bool:
    """Whether `signature` is over exactly `data`, in this namespace, by one of `public_keys`."""
    if not public_keys:
        return False
    with tempfile.TemporaryDirectory() as directory:
        allowed = Path(directory) / "allowed_signers"
        allowed.write_text("".join(f'{signer_uuid} namespaces="{SIGNATURE_NAMESPACE}" {key}\n' for key in public_keys), encoding="utf-8")
        signature_file = Path(directory) / "statement.sig"
        signature_file.write_bytes(signature)
        completed = subprocess.run(
            ["ssh-keygen", "-Y", "verify", "-f", str(allowed), "-I", signer_uuid, "-n", SIGNATURE_NAMESPACE, "-s", str(signature_file)],
            input=data,
            capture_output=True,
            check=False,
        )
    return completed.returncode == 0
