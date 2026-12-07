from __future__ import annotations

from typing import Any
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
import psycopg


class AppError(Exception):
    def __init__(
        self,
        status_code: int,
        message: str,
        reason: str = "",
        action: str = "",
        code: str = "APP_ERROR",
        extra: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.reason = reason
        self.action = action
        self.code = code
        self.extra = extra or {}

    def to_payload(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "code": self.code,
            "message": self.message,
            "detail": self.message,
            "reason": self.reason or self.message,
            "action": self.action or "Lütfen bilgileri kontrol edip tekrar deneyin.",
        }
        if self.extra:
            payload.update(self.extra)
        return payload


def map_pg_error(exc: psycopg.Error) -> AppError:
    sqlstate = getattr(exc, "sqlstate", None)
    diag = getattr(exc, "diag", None)
    primary = (getattr(diag, "message_primary", None) or "").strip()

    if sqlstate == "42501":
        return AppError(
            status_code=403,
            message="Bu işlem için yetkiniz bulunmuyor.",
            reason="Bu projede yalnızca görüntüleme yetkiniz var veya erişim kısıtlı.",
            action="Değişiklik gerekiyorsa proje yöneticisinden yetki talep edin.",
            code="FORBIDDEN",
        )
    if sqlstate == "P0001":
        safe_msg = primary if primary else "İş kuralı nedeniyle işlem gerçekleştirilemedi."
        return AppError(
            status_code=409,
            message=safe_msg,
            reason="Görev veya proje mevcut durumu bu işleme izin vermiyor.",
            action="Güncel durumu kontrol edip izin verilen adımı uygulayın.",
            code="BUSINESS_RULE_CONFLICT",
        )
    if sqlstate == "22023":
        safe_msg = primary if primary else "Geçersiz alan değeri gönderildi."
        return AppError(
            status_code=400,
            message=safe_msg,
            reason="Gönderilen değer iş kurallarına uymuyor.",
            action="Geçerli bir değer seçerek tekrar deneyin.",
            code="INVALID_PARAMETER",
        )
    if sqlstate == "23505":
        return AppError(
            status_code=409,
            message="Bu kayıt zaten mevcut.",
            reason="Aynı tekil bilgiyle ikinci bir kayıt oluşturulamaz.",
            action="Mevcut kaydı kontrol edip farklı bir değer deneyin.",
            code="UNIQUE_CONFLICT",
        )
    if sqlstate in ("22P02", "23514", "23502", "23503"):
        return AppError(
            status_code=400,
            message="Gönderilen veri geçersiz veya eksik.",
            reason="Alan biçimi veya ilişkili kayıt doğrulaması başarısız oldu.",
            action="Form alanlarını kontrol edip tekrar gönderin.",
            code="VALIDATION_ERROR",
        )

    return AppError(
        status_code=500,
        message="İşlem sırasında beklenmeyen bir sunucu hatası oluştu.",
        reason="Sistem isteği tamamlayamadı.",
        action="Lütfen birkaç saniye sonra tekrar deneyin.",
        code="INTERNAL_ERROR",
    )


async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content=exc.to_payload())


async def validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    first_msg = "Gönderilen bilgiler eksik veya hatalı biçimde."
    if exc.errors():
        loc = ".".join(str(part) for part in exc.errors()[0].get("loc", []) if part != "body")
        if loc:
            first_msg = f"'{loc}' alanı geçersiz veya eksik."
    return JSONResponse(
        status_code=400,
        content={
            "code": "VALIDATION_ERROR",
            "message": first_msg,
            "detail": first_msg,
            "reason": "İstek gövdesi veya parametreleri beklenen kurallara uymuyor.",
            "action": "Lütfen ilgili alanı düzeltip tekrar deneyin.",
        },
    )


async def pg_error_handler(_request: Request, exc: psycopg.Error) -> JSONResponse:
    mapped = map_pg_error(exc)
    return JSONResponse(status_code=mapped.status_code, content=mapped.to_payload())


async def unhandled_error_handler(_request: Request, _exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={
            "code": "INTERNAL_ERROR",
            "message": "İşlem sırasında beklenmeyen bir sunucu hatası oluştu.",
            "detail": "İşlem sırasında beklenmeyen bir sunucu hatası oluştu.",
            "reason": "Sunucu isteği şu anda tamamlayamadı.",
            "action": "Lütfen biraz sonra tekrar deneyin; sorun sürerse yöneticiye bildirin.",
        },
    )
