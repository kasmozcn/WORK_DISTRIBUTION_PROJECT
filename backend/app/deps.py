from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import Depends, Header

from app.config import settings
from app.db import get_conn
from app.errors import AppError
from app.security import decode_access_token


@dataclass(frozen=True)
class CurrentUser:
    id: str
    ad_soyad: str
    eposta: str
    telefon: str | None
    rol: str
    aktif_mi: bool
    atama_bildirimi_acik: bool
    teslim_bildirimi_acik: bool
    oturum_versiyonu: int


async def authenticate_token(token: str) -> CurrentUser:
    payload = decode_access_token(token)
    user_id = str(payload["sub"])
    token_ver = int(payload.get("ver", -1))

    async with get_conn() as conn:
        cur = await conn.execute(
            "SELECT * FROM fn_auth_get_session_user(%s::uuid)",
            (user_id,),
        )
        row = await cur.fetchone()
        if not row:
            raise AppError(
                status_code=401,
                message="Oturum geçersiz.",
                reason="Kullanıcı kaydı bulunamadı.",
                action="Lütfen tekrar giriş yapın.",
                code="UNAUTHORIZED",
            )
        if not row["aktif_mi"]:
            raise AppError(
                status_code=403,
                message="Hesabınız pasif duruma alınmıştır.",
                reason="Pasif hesaplar sisteme erişemez.",
                action="Hesabınızın yeniden açılması için kurum yöneticisine başvurun.",
                code="ACCOUNT_INACTIVE",
            )
        if int(row["oturum_versiyonu"]) != token_ver:
            raise AppError(
                status_code=401,
                message="Oturumunuz sonlandırılmış.",
                reason="Çıkış yapıldığı veya şifre değiştirildiği için bu oturum artık geçerli değil.",
                action="Lütfen yeniden giriş yapın.",
                code="SESSION_REVOKED",
            )
        last_act: datetime | None = row["son_aktivite_tarihi"]
        if last_act is not None:
            now = datetime.now(timezone.utc)
            if last_act.tzinfo is None:
                last_act = last_act.replace(tzinfo=timezone.utc)
            if now - last_act > timedelta(minutes=settings.session_idle_timeout_minutes):
                raise AppError(
                    status_code=401,
                    message="Oturumunuz hareketsizlik nedeniyle zaman aşımına uğradı.",
                    reason=f"{settings.session_idle_timeout_minutes} dakika boyunca işlem yapılmadı.",
                    action="Devam etmek için tekrar giriş yapın.",
                    code="SESSION_IDLE_TIMEOUT",
                )
        await conn.execute("SELECT fn_auth_touch_activity(%s::uuid)", (user_id,))

    return CurrentUser(
        id=str(row["id"]),
        ad_soyad=row["ad_soyad"],
        eposta=row["eposta"],
        telefon=row["telefon"],
        rol=row["rol"],
        aktif_mi=bool(row["aktif_mi"]),
        atama_bildirimi_acik=bool(row["atama_bildirimi_acik"]),
        teslim_bildirimi_acik=bool(row["teslim_bildirimi_acik"]),
        oturum_versiyonu=int(row["oturum_versiyonu"]),
    )


async def get_current_user(authorization: str | None = Header(default=None)) -> CurrentUser:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AppError(
            status_code=401,
            message="Kimlik doğrulama gerekli.",
            reason="İstekte geçerli oturum belirteci (Bearer token) bulunamadı.",
            action="Lütfen giriş yapıp tekrar deneyin.",
            code="UNAUTHORIZED",
        )
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise AppError(
            status_code=401,
            message="Kimlik doğrulama gerekli.",
            reason="Oturum belirteci boş.",
            action="Lütfen giriş yapıp tekrar deneyin.",
            code="UNAUTHORIZED",
        )
    return await authenticate_token(token)


async def require_admin(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if user.rol != "Yonetici":
        raise AppError(
            status_code=403,
            message="Bu işlem yalnızca Yönetici yetkisiyle yapılabilir.",
            reason="Mevcut hesabınız Standart kullanıcı rolündedir.",
            action="Bu işlem için kurum yöneticisine başvurun.",
            code="ADMIN_REQUIRED",
        )
    return user


async def check_project_access(
    conn: Any,
    project_id: str,
    user: CurrentUser,
    *,
    require_member: bool = False,
    require_unarchived: bool = False,
) -> dict[str, Any]:
    cur = await conn.execute(
        "SELECT id, baslik, amac_konu, sutun_sirasi, olusturma_tarihi, arsivlendi_mi FROM proje WHERE id = %s::uuid",
        (project_id,),
    )
    proje = await cur.fetchone()
    if not proje:
        raise AppError(
            status_code=404,
            message="Proje bulunamadı.",
            reason="İstenen proje kaydı sistemde mevcut değil.",
            action="Projeler listesine dönüp geçerli bir proje seçin.",
            code="PROJECT_NOT_FOUND",
        )

    is_member = user.rol == "Yonetici"
    if not is_member:
        mcur = await conn.execute(
            """
            SELECT 1 FROM proje_uyesi
            WHERE proje_id = %s::uuid
              AND kullanici_id = %s::uuid
              AND ayrilma_tarihi IS NULL
            LIMIT 1
            """,
            (project_id, user.id),
        )
        is_member = (await mcur.fetchone()) is not None

    if require_member and not is_member:
        raise AppError(
            status_code=403,
            message="Bu projede sadece görüntüleme yetkiniz var.",
            reason="Bu projede etkin Proje Üyesi veya Yönetici değilsiniz.",
            action="Değişiklik yapabilmek için yöneticiden projeye üye eklenmesini isteyin.",
            code="VIEWER_FORBIDDEN",
        )

    if require_unarchived and proje["arsivlendi_mi"]:
        raise AppError(
            status_code=409,
            message="Arşivlenmiş projede değişiklik yapılamaz.",
            reason="Proje salt okunur arşive alınmıştır.",
            action="Arşivlenmiş projeler yalnızca görüntülenebilir.",
            code="PROJECT_ARCHIVED",
        )

    return {"proje": proje, "is_member": is_member}
