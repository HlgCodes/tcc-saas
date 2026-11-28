"""Envio de emails transaccionales (SMTP opcional).

Si SMTP_HOST/SMTP_USER/SMTP_PASS no estan configurados, solo registra el intento
(fail-open) para que el flujo principal nunca falle por email.
"""
import os
import smtplib
from email.message import EmailMessage

from dotenv import load_dotenv

load_dotenv()

SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
MAIL_FROM = os.getenv("MAIL_FROM", "no-reply@hlgcodes.dev")


def send_email(to: str, subject: str, html: str) -> bool:
    if not (SMTP_HOST and SMTP_USER and SMTP_PASS):
        print(f"[mailer] (SMTP no configurado) a={to} asunto={subject}")
        return False
    try:
        msg = EmailMessage()
        msg["From"] = MAIL_FROM
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(html, subtype="html")
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as s:
            s.starttls()
            s.login(SMTP_USER, SMTP_PASS)
            s.send_message(msg)
        return True
    except Exception as e:  # nunca romper el flujo por un email
        print(f"[mailer] error: {e}")
        return False


def email_bienvenida(to: str, nombre: str) -> bool:
    return send_email(
        to,
        "Bienvenido a TCC SaaS",
        f"<h2>Hola {nombre}</h2><p>Tu cuenta fue creada. Completa tu suscripcion para activar tu servicio.</p>",
    )


def email_pago_aprobado(to: str, plan: str, monto: float, factura_id: int | None) -> bool:
    return send_email(
        to,
        "Pago aprobado",
        f"<h2>Pago aprobado</h2><p>Plan: {plan}<br/>Monto: ${monto:,.0f}<br/>Factura: #{factura_id or '-'}</p>",
    )


def email_pago_fallido(to: str, plan: str) -> bool:
    return send_email(
        to,
        "Pago rechazado",
        f"<h2>Pago rechazado</h2><p>Plan: {plan}. Intenta de nuevo o usa otro metodo de pago.</p>",
    )


def email_vencimiento(to: str, nombre: str) -> bool:
    return send_email(
        to,
        "Tu suscripcion esta vencida",
        f"<h2>Hola {nombre}</h2><p>Tu suscripcion vencio. Renueva para seguir usando el servicio.</p>",
    )
