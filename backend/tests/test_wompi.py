"""Tests de polling de Wompi (verificacion por ID de transaccion sin webhook)."""
import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_wompi_poll.db")

from fastapi.testclient import TestClient

from app import wompi


def test_firma_integridad_formato():
    """La firma de integridad es sha256(reference + amount_cents + 'COP' + secret)."""
    import hashlib

    ref, cents, secret = "REF-1", 2900000, "s3cret"
    expected = hashlib.sha256(f"{ref}{cents}COP{secret}".encode()).hexdigest()
    assert wompi.firma_integridad(ref, cents, secret) == expected


def test_checksum_webhook_formato_oficial():
    """El checksum del webhook sigue el formato oficial de Wompi."""
    payload = {
        "event": "transaction.updated",
        "data": {"transaction": {"id": "tx-1", "status": "APPROVED", "amount_in_cents": 100}},
        "timestamp": 1700000000,
        "signature": {"checksum": "", "properties": ["transaction.id", "transaction.status"]},
    }
    secret = "events-secret"
    raw = "tx-1" + "APPROVED" + "1700000000" + secret
    import hashlib

    payload["signature"]["checksum"] = hashlib.sha256(raw.encode()).hexdigest()
    assert wompi.verificar_checksum_webhook(payload, secret) is True
    # Secreto distinto -> invalido
    assert wompi.verificar_checksum_webhook(payload, "otro") is False


def test_consultar_transaccion_inexistente():
    """Con llaves placeholder (no configuradas) devuelve None sin explotar."""
    fake = {"public_key": "pub_test_x", "host": "https://sandbox.wompi.co"}
    assert wompi.consultar_transaccion(fake, "tx-inexistente-123") is None


def test_verify_endpoint_sin_config():
    """El endpoint responde 503 si Wompi no esta configurado (o 200 si lo esta)."""
    from fastapi.testclient import TestClient
    from app.main import app

    c = TestClient(app)
    r = c.get("/api/wompi/verify/test-123")
    assert r.status_code in (200, 503)
