from __future__ import annotations

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field

from app.db import get_rls_conn
from app.deps import CurrentUser, check_project_access, get_current_user
from app.errors import AppError

router = APIRouter(prefix="/projects/{project_id}/notes", tags=["notes"])


class NoteCreateRequest(BaseModel):
    anahtar: str = Field(default="")
    bilgi: str = Field(default="")


class NoteUpdateRequest(BaseModel):
    anahtar: str | None = Field(default=None, max_length=150)
    bilgi: str | None = None


@router.get("")
async def list_notes(
    project_id: str,
    user: CurrentUser = Depends(get_current_user),
) -> dict:
    async with get_rls_conn(user.id, user.rol, with_enc_key=True) as conn:
        await check_project_access(conn, project_id, user, require_member=True)
        cur = await conn.execute(
            """
            SELECT id, proje_id, anahtar,
                   fn_proje_notu_coz(bilgi, current_setting('app.enc_key')) AS bilgi,
                   olusturma_tarihi
            FROM proje_notu
            WHERE proje_id = %s::uuid
            ORDER BY olusturma_tarihi ASC
            """,
            (project_id,),
        )
        rows = await cur.fetchall()

    return {
        "items": [
            {
                "id": str(r["id"]),
                "proje_id": str(r["proje_id"]),
                "anahtar": r["anahtar"],
                "bilgi": r["bilgi"],
                "olusturma_tarihi": r["olusturma_tarihi"].isoformat(),
            }
            for r in rows
        ]
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_note(
    project_id: str,
    body: NoteCreateRequest,
    user: CurrentUser = Depends(get_current_user),
) -> dict:
    anahtar = (body.anahtar or "").strip()
    bilgi = (body.bilgi or "").strip()
    if not anahtar or not bilgi:
        raise AppError(
            status_code=400,
            message="Anahtar ve bilgi alanları zorunludur.",
            reason="Boş proje notu kaydedilemez.",
            action="Her iki alanı da doldurup tekrar deneyin.",
            code="NOTE_FIELDS_REQUIRED",
        )
    if len(anahtar) > 150:
        raise AppError(
            status_code=400,
            message="Anahtar alanı en fazla 150 karakter olabilir.",
            reason="Alan uzunluk sınırını aşıyor.",
            action="Daha kısa bir anahtar başlığı girin.",
            code="NOTE_KEY_TOO_LONG",
        )

    async with get_rls_conn(user.id, user.rol, with_enc_key=True) as conn:
        await check_project_access(conn, project_id, user, require_member=True, require_unarchived=True)
        cur = await conn.execute(
            """
            INSERT INTO proje_notu (proje_id, anahtar, bilgi)
            VALUES (%s::uuid, %s, fn_proje_notu_sifrele(%s, current_setting('app.enc_key')))
            RETURNING id, proje_id, anahtar, olusturma_tarihi
            """,
            (project_id, anahtar, bilgi),
        )
        r = await cur.fetchone()

    return {
        "id": str(r["id"]),
        "proje_id": str(r["proje_id"]),
        "anahtar": r["anahtar"],
        "bilgi": bilgi,
        "olusturma_tarihi": r["olusturma_tarihi"].isoformat(),
    }


@router.patch("/{note_id}")
async def update_note(
    project_id: str,
    note_id: str,
    body: NoteUpdateRequest,
    user: CurrentUser = Depends(get_current_user),
) -> dict:
    async with get_rls_conn(user.id, user.rol, with_enc_key=True) as conn:
        await check_project_access(conn, project_id, user, require_member=True, require_unarchived=True)
        cur = await conn.execute(
            """
            SELECT id, anahtar, fn_proje_notu_coz(bilgi, current_setting('app.enc_key')) AS bilgi
            FROM proje_notu
            WHERE id = %s::uuid AND proje_id = %s::uuid
            """,
            (note_id, project_id),
        )
        existing = await cur.fetchone()
        if not existing:
            raise AppError(
                status_code=404,
                message="Proje notu bulunamadı.",
                reason="Düzenlenmek istenen not bu projede mevcut değil.",
                action="Proje notları listesini yenileyin.",
                code="NOTE_NOT_FOUND",
            )

        new_anahtar = body.anahtar.strip() if body.anahtar is not None else existing["anahtar"]
        new_bilgi = body.bilgi.strip() if body.bilgi is not None else existing["bilgi"]
        if not new_anahtar or not new_bilgi:
            raise AppError(
                status_code=400,
                message="Anahtar ve bilgi alanları boş bırakılamaz.",
                reason="Zorunlu alanlar eksik.",
                action="Geçerli değerler girin.",
                code="NOTE_FIELDS_REQUIRED",
            )

        ucur = await conn.execute(
            """
            UPDATE proje_notu
            SET anahtar = %s,
                bilgi = fn_proje_notu_sifrele(%s, current_setting('app.enc_key'))
            WHERE id = %s::uuid AND proje_id = %s::uuid
            RETURNING id, proje_id, anahtar, olusturma_tarihi
            """,
            (new_anahtar, new_bilgi, note_id, project_id),
        )
        r = await ucur.fetchone()

    return {
        "id": str(r["id"]),
        "proje_id": str(r["proje_id"]),
        "anahtar": r["anahtar"],
        "bilgi": new_bilgi,
        "olusturma_tarihi": r["olusturma_tarihi"].isoformat(),
    }


@router.delete("/{note_id}")
async def delete_note(
    project_id: str,
    note_id: str,
    user: CurrentUser = Depends(get_current_user),
) -> dict:
    async with get_rls_conn(user.id, user.rol) as conn:
        await check_project_access(conn, project_id, user, require_member=True, require_unarchived=True)
        cur = await conn.execute(
            "DELETE FROM proje_notu WHERE id = %s::uuid AND proje_id = %s::uuid RETURNING id",
            (note_id, project_id),
        )
        if not await cur.fetchone():
            raise AppError(
                status_code=404,
                message="Proje notu bulunamadı.",
                reason="Silinmek istenen not bu projede mevcut değil.",
                action="Proje notları listesini yenileyin.",
                code="NOTE_NOT_FOUND",
            )
    return {"id": note_id, "message": "Proje notu silindi."}
