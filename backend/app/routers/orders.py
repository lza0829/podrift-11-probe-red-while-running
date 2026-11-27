from __future__ import annotations
from fastapi import APIRouter
from pydantic import BaseModel
from app.db import db
from app.services import lifecycle
from app.services.common import rows

router = APIRouter(tags=["启停单"])


class OrderIn(BaseModel):
    pod_id: int
    action: str  # 启动 | 停止
    target_image_id: int | None = None


@router.get("/启停单")
def list_orders():
    with db() as conn:
        return rows(conn.execute("SELECT * FROM start_orders ORDER BY id DESC"))


@router.post("/启停单")
def create_order(body: OrderIn):
    action = (body.action or "").strip()
    with db() as conn:
        if action in ("启动", "start", "Start"):
            return lifecycle.start_run(conn, body.pod_id, body.target_image_id)
        if action in ("停止", "stop", "Stop"):
            return lifecycle.stop_run(conn, body.pod_id)
        # 未知动作也留痕、整笔失败
        oid = lifecycle._insert_order(conn, body.pod_id, action, None,
                                      lifecycle.ORDER_FAIL, lifecycle.OUTCOME_FAILED,
                                      f"未知动作:{action}")
        return {"id": oid, "status": lifecycle.ORDER_FAIL,
                "outcome": lifecycle.OUTCOME_FAILED, "note": f"未知动作:{action}", "gaps": []}
