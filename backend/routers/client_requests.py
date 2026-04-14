from fastapi import APIRouter, HTTPException
from typing import Optional
from database import get_db
from models.client_request import ClientRequestCreate, ClientRequestUpdate

router = APIRouter(prefix="/clients", tags=["고객요청관리"])


@router.get("")
def list_client_requests(status: Optional[str] = None):
    conn = get_db()
    query = "SELECT * FROM client_requests"
    params = []
    if status:
        query += " WHERE status = ?"
        params.append(status)
    query += " ORDER BY created_at DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@router.get("/{request_id}")
def get_client_request(request_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM client_requests WHERE id = ?", (request_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="요청을 찾을 수 없습니다.")
    return dict(row)


@router.post("", status_code=201)
def create_client_request(body: ClientRequestCreate):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO client_requests (client_name, requirements, target_protein, target_fat, target_carbs, target_fiber, target_calories, constraints)
        VALUES (:client_name, :requirements, :target_protein, :target_fat, :target_carbs, :target_fiber, :target_calories, :constraints)
    """, body.model_dump())
    req_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return {"id": req_id, "message": "요청이 등록되었습니다."}


@router.put("/{request_id}")
def update_client_request(request_id: int, body: ClientRequestUpdate):
    conn = get_db()
    update_data = {k: v for k, v in body.model_dump().items() if v is not None}
    if update_data:
        fields = ", ".join(f"{k} = :{k}" for k in update_data)
        update_data["id"] = request_id
        conn.execute(f"UPDATE client_requests SET {fields} WHERE id = :id", update_data)
        conn.commit()
    conn.close()
    return {"message": "업데이트 완료"}


@router.delete("/{request_id}")
def delete_client_request(request_id: int):
    conn = get_db()
    conn.execute("DELETE FROM client_requests WHERE id = ?", (request_id,))
    conn.commit()
    conn.close()
    return {"message": "삭제 완료"}
