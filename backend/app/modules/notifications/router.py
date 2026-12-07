from __future__ import annotations

from fastapi import APIRouter, Depends

from app.db import get_rls_conn
from app.deps import CurrentUser, get_current_user
from app.errors import AppError

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("")
async def list_notifications(user: CurrentUser = Depends(get_current_user)) -> dict:
    async with get_rls_conn(user.id, user.rol) as conn:
        cur = await conn.execute(
            """
            SELECT b.id, b.kullanici_id, b.kart_id, b.tur, b.mesaj, b.okundu_mu, b.olusturma_tarihi,
                   gk.baslik AS kart_baslik, gk.proje_id
            FROM bildirim b
            JOIN gorev_karti gk ON gk.id = b.kart_id
            WHERE b.kullanici_id = %s::uuid
            ORDER BY b.olusturma_tarihi DESC
            LIMIT 100
            """,
            (user.id,),
        )
        rows = await cur.fetchall()
        unread = sum(1 for r in rows if not r["okundu_mu"])

    return {
        "okunmamis_sayisi": unread,
        "items": [
            {
                "id": str(r["id"]),
                "kart_id": str(r["kart_id"]),
                "proje_id": str(r["proje_id"]),
                "kart_baslik": r["kart_baslik"],
                "tur": r["tur"],
                "mesaj": r["mesaj"],
                "okundu_mu": bool(r["okundu_mu"]),
                "olusturma_tarihi": r["olusturma_tarihi"].isoformat(),
            }
            for r in rows
        ],
    }


@router.patch("/{notification_id}/read")
async def mark_notification_read(
    notification_id: str,
    user: CurrentUser = Depends(get_current_user),
) -> dict:
    async with get_rls_conn(user.id, user.rol) as conn:
        cur = await conn.execute(
            """
            UPDATE bildirim
            SET okundu_mu = TRUE
            WHERE id = %s::uuid AND kullanici_id = %s::uuid
            RETURNING id, okundu_mu
            """,
            (notification_id, user.id),
        )
        row = await cur.fetchone()
        if not row:
            raise AppError(
                status_code=404,
                message="Bildirim bulunamadı.",
                reason="Bildirim size ait değil veya sistemde mevcut değil.",
                action="Bildirimler listesini yenileyin.",
                code="NOTIFICATION_NOT_FOUND",
            )
    return {"id": str(row["id"]), "okundu_mu": True}


@router.post("/read-all")
async def mark_all_read(user: CurrentUser = Depends(get_current_user)) -> dict:
    async with get_rls_conn(user.id, user.rol) as conn:
        await conn.execute(
            "UPDATE bildirim SET okundu_mu = TRUE WHERE kullanici_id = %s::uuid AND okundu_mu = FALSE",
            (user.id,),
        )
    return {"message": "Tüm bildirimler okundu olarak işaretlendi."}
