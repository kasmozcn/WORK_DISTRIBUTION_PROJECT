from __future__ import annotations

from email.message import EmailMessage
import logging

import aiosmtplib

from app.config import settings

logger = logging.getLogger("gorevakis.mailer")


async def send_email(to_email: str, subject: str, body: str) -> bool:
    msg = EmailMessage()
    msg["From"] = settings.smtp_from
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)
    try:
        await aiosmtplib.send(
            msg,
            hostname=settings.smtp_host,
            port=settings.smtp_port,
            timeout=5,
        )
        return True
    except Exception as exc:
        logger.warning("SMTP gönderimi başarısız (%s): %s", to_email, exc)
        return False


async def send_invite_email(to_email: str, raw_token: str, inviter_name: str) -> bool:
    link = f"{settings.app_base_url}/invite?token={raw_token}"
    subject = "GörevAkış — AhsaTech Ekip Daveti"
    body = (
        f"Merhaba,\n\n"
        f"{inviter_name} sizi AhsaTech GörevAkış sistemine davet etti.\n"
        f"7 gün geçerli tek kullanımlık davet bağlantınız:\n{link}\n\n"
        f"Davet Kodu: {raw_token}\n\n"
        f"Bu e-posta kurum içi SMTP üzerinden otomatik gönderilmiştir."
    )
    return await send_email(to_email, subject, body)


async def send_password_reset_email(to_email: str, raw_token: str, user_name: str) -> bool:
    link = f"{settings.app_base_url}/reset-password?token={raw_token}"
    subject = "GörevAkış — Şifre Sıfırlama Bağlantısı"
    body = (
        f"Merhaba {user_name},\n\n"
        f"GörevAkış hesabınız için şifre sıfırlama talebi alındı.\n"
        f"Tek kullanımlık sıfırlama bağlantınız (60 dakika geçerli):\n{link}\n\n"
        f"Sıfırlama Kodu: {raw_token}\n\n"
        f"Bu talebi siz oluşturmadıysanız bu e-postayı dikkate almayınız."
    )
    return await send_email(to_email, subject, body)


async def send_due_reminder_email(to_email: str, user_name: str, card_title: str, due_iso: str) -> bool:
    subject = f"GörevAkış — Teslim Hatırlatması: {card_title}"
    body = (
        f"Merhaba {user_name},\n\n"
        f"Sorumlu olduğunuz '{card_title}' görevinin teslim tarihine 24 saatten az kaldı.\n"
        f"Son Tarih: {due_iso}\n\n"
        f"Lütfen GörevAkış panosundan görevinizi kontrol edin."
    )
    return await send_email(to_email, subject, body)
