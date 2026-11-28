import os
import hashlib
import hmac
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


def _env(key: str, default: str = "") -> str:
    return os.getenv(key, default).strip()


def get_config() -> dict | None:
    """Devuelve la config de Wompi o None si falta algo."""
    environment = _env("WOMPI_ENVIRONMENT", "sandbox")
    if environment == "production":
        public_key = _env("WOMPI_PUBLIC_KEY")
        private_key = _env("WOMPI_PRIVATE_KEY")
        integrity_secret = _env("WOMPI_INTEGRITY_SECRET")
        events_secret = _env("WOMPI_EVENTS_SECRET")
    else:
        public_key = _env("WOMPI_SANDBOX_PUBLIC_KEY") or _env("WOMPI_PUBLIC_KEY")
        private_key = _env("WOMPI_SANDBOX_PRIVATE_KEY") or _env("WOMPI_PRIVATE_KEY")
        integrity_secret = _env("WOMPI_SANDBOX_INTEGRITY_SECRET") or _env("WOMPI_INTEGRITY_SECRET")
        events_secret = _env("WOMPI_SANDBOX_EVENTS_SECRET") or _env("WOMPI_EVENTS_SECRET")

    if not public_key or not private_key or not integrity_secret:
        return None
    # Evitar usar llaves placeholder
    if "TU_LLAVE" in public_key or "TU_SECRETO" in integrity_secret:
        return None
    host = "https://api.wompi.co" if environment == "production" else "https://sandbox.wompi.co"
    return {
        "public_key": public_key,
        "private_key": private_key,
        "integrity_secret": integrity_secret,
        "events_secret": events_secret,
        "environment": environment,
        "host": host,
    }


def centavos(cop: float) -> int:
    return int(round(cop * 100))


def firma_integridad(reference: str, amount_in_cents: int, secret: str) -> str:
    raw = f"{reference}{amount_in_cents}COP{secret}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def wompi_url(config: dict, path: str) -> str:
    return f"{config['host']}/v1/{path.lstrip('/')}"


def consultar_transaccion(config: dict, transaction_id: str) -> dict | None:
    """Consulta el estado de una transaccion en Wompi (API publica).

    Usa la llave publica como Bearer. Devuelve el dict de la transaccion o None.
    """
    import urllib.request
    import urllib.error
    import json as _json

    url = wompi_url(config, f"transactions/{transaction_id}")
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {config['public_key']}",
        "Content-Type": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=10) as res:
            body = _json.loads(res.read().decode("utf-8"))
        return body.get("data")
    except urllib.error.HTTPError:
        return None
    except Exception:
        return None


def verificar_checksum_webhook(payload: dict, secret: str) -> bool:
    """Verifica el checksum del webhook de Wompi (formato oficial).

    Wompi envia el checksum en payload.signature.checksum, construido como
    la concatenacion de los valores indicados en payload.signature.properties
    (resueltos sobre payload.data) + timestamp + events_secret, hasheado con SHA-256.
    """
    sig = payload.get("signature") or {}
    checksum = str(sig.get("checksum", ""))
    properties = sig.get("properties") or []
    timestamp = payload.get("timestamp") or payload.get("sent_at") or ""
    if not secret or not checksum:
        return False
    data = payload.get("data") or {}

    def get_nested(obj, path: str):
        cur = obj
        for part in path.split("."):
            if cur is None:
                return None
            cur = cur.get(part) if isinstance(cur, dict) else None
        return cur

    raw = ""
    for prop in properties:
        val = get_nested(data, prop)
        if val is not None:
            raw += str(val)
    raw += str(timestamp) + secret
    expected = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return hmac.compare_digest(expected, checksum)


def verificar_firma_webhook(payload_bytes: bytes, signature: str, secret: str) -> bool:
    """Verifica la firma HMAC del webhook (headers x-wompi-*). Legado."""
    if not secret:
        return False
    expected = hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)