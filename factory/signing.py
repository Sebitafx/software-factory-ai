"""Una identidad de firma por aplicación. Solo se ejecuta en el equipo de alta."""

import base64
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

from factory import github as gh
from factory.mobile import secret_name


def identity(app):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "Aula " + app)])
    now = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=365 * 30))
        .sign(key, hashes.SHA256())
    )
    der = serialization.Encoding.DER
    private = key.private_bytes(
        der, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    )
    return base64.b64encode(private) + b"." + base64.b64encode(cert.public_bytes(der))


def protect(data, restore=False):
    # DPAPI de Windows. No se escribe material en claro ni se pasa en argumentos.
    operation = "Unprotect" if restore else "Protect"
    script = (
        "$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.Security; "
        "$data=[Convert]::FromBase64String([Console]::ReadLine()); "
        f"$out=[Security.Cryptography.ProtectedData]::{operation}($data,$null,'CurrentUser'); "
        "[Console]::WriteLine([Convert]::ToBase64String($out))"
    )
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
        input=base64.b64encode(data) + b"\n",
        capture_output=True,
        check=True,
    )
    return base64.b64decode(result.stdout.strip(), validate=True)


def provision(app):
    from factory.projects import lookup

    name = secret_name(app)
    root = gh.REPO + "/actions/secrets/"
    if lookup(root + name) is not None:
        return
    from nacl.public import PublicKey, SealedBox

    remote = gh.api(root + "public-key")
    backup = Path(".local/signing") / (app + ".dpapi")
    backup.parent.mkdir(parents=True, exist_ok=True)
    if not backup.exists():
        with backup.open("xb") as stream:
            stream.write(protect(identity(app)))
    key = PublicKey(base64.b64decode(remote["key"]))
    sealed = SealedBox(key).encrypt(protect(backup.read_bytes(), restore=True))
    gh.api(
        root + name,
        {
            "key_id": remote["key_id"],
            "encrypted_value": base64.b64encode(sealed).decode(),
        },
        "PUT",
    )
