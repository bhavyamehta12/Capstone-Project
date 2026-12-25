"""Inventory, custody, history, maintenance and return-request HTTP contracts."""

from fastapi import APIRouter, Depends
from sqlalchemy import select

from app.api.accounts import admin, principal
from app.database import session
from app.database.repositories import page
from app.models import AssetRequest, Custody, Device
from app.services import assets as svc
from app.services.core import write
from app.utils.errors import require

router = APIRouter()


@router.get("/assets")
def inventory(
    q: str = "",
    status: str = "",
    kind: str = "",
    holder_id: int | None = None,
    sort: str = "tag",
    number: int = 1,
    size: int = 25,
    db=Depends(session),
    actor=Depends(principal),
):
    stmt = svc.visible(db, actor)
    if holder_id is not None:
        require(actor.role == "ADMIN" or holder_id == actor.id)
        stmt = stmt.where(
            Device.id.in_(
                select(Custody.asset_id).where(
                    Custody.employee_id == holder_id, Custody.returned_at.is_(None)
                )
            )
        )
    if status:
        stmt = stmt.where(Device.status == status)
    if kind:
        stmt = stmt.where(Device.kind == kind)
    if q:
        stmt = stmt.where(
            (
                Device.tag
                + " "
                + Device.brand
                + " "
                + Device.model
                + " "
                + func_coalesce_serial()
                + " "
                + Device.kind
            ).icontains(q, autoescape=True)
        )
    key = sort.lstrip("-")
    require(
        key in ("tag", "kind", "brand", "model", "status", "serial", "purchased"),
        "Invalid sort",
        422,
    )
    col = getattr(Device, key)
    return page(
        db,
        stmt.order_by(col.desc() if sort.startswith("-") else col, Device.id),
        lambda d: svc.view(db, d, actor=actor),
        number,
        size,
    )


def func_coalesce_serial():
    from sqlalchemy import func

    return func.coalesce(Device.serial, "")


@router.get("/assets/{asset_id}")
def detail(asset_id: int, db=Depends(session), actor=Depends(principal)):
    item = db.scalar(svc.visible(db, actor).where(Device.id == asset_id))
    require(item, "Asset not found", 404)
    return svc.view(db, item, True, actor=actor)


@router.post("/assets", status_code=201)
def create(body: svc.Create, db=Depends(session), actor=Depends(admin)):
    return write(db, actor, svc.create_asset, body)


def asset_admin(asset_id: int, actor=Depends(principal), db=Depends(session)):
    if actor.role != "ADMIN":
        require(db.scalar(svc.visible(db, actor).where(Device.id == asset_id)), "Asset not found", 404)
        require(False, "Only administrators can change equipment", 403)
    return actor


@router.put("/assets/{asset_id}")
def edit_put(asset_id: int, body: svc.Update, db=Depends(session), actor=Depends(asset_admin)):
    return write(db, actor, svc.edit_asset, asset_id, body)


@router.patch("/assets/{asset_id}")
def edit_patch(asset_id: int, body: svc.Update, db=Depends(session), actor=Depends(asset_admin)):
    return write(db, actor, svc.edit_asset, asset_id, body)


@router.delete("/assets/{asset_id}", status_code=204)
def retire_delete(asset_id: int, version: int, db=Depends(session), actor=Depends(asset_admin)):
    write(db, actor, svc.retire_asset, asset_id, version)


@router.post("/assets/{asset_id}/retire")
def retire_post(
    asset_id: int, body: svc.Retire, db=Depends(session), actor=Depends(asset_admin)
):
    return write(db, actor, svc.retire_asset, asset_id, body.version, body.reason)


@router.post("/assets/{asset_id}/archive")
def archive(asset_id: int, body: svc.Archive, db=Depends(session), actor=Depends(asset_admin)):
    return write(db, actor, svc.archive_asset, asset_id, body)


@router.post("/assets/{asset_id}/assign")
def assign(asset_id: int, body: svc.Assign, db=Depends(session), actor=Depends(asset_admin)):
    return write(db, actor, svc.assign_asset, asset_id, body)


@router.post("/assets/{asset_id}/transfer")
def transfer(asset_id: int, body: svc.Transfer, db=Depends(session), actor=Depends(asset_admin)):
    return write(db, actor, svc.transfer_asset, asset_id, body)


@router.post("/assets/{asset_id}/return")
def take_back(asset_id: int, body: svc.Return, db=Depends(session), actor=Depends(asset_admin)):
    return write(db, actor, svc.return_asset, asset_id, body)


@router.get("/assets/{asset_id}/history")
def history(asset_id: int, db=Depends(session), actor=Depends(principal)):
    return {"items": svc.asset_history(db, actor, asset_id)}


@router.get("/assets/{asset_id}/maintenance")
def maintenance_list(asset_id: int, db=Depends(session), actor=Depends(principal)):
    return {"items": svc.list_maintenance(db, actor, asset_id)}


@router.post("/assets/{asset_id}/maintenance", status_code=201)
def maintenance_add(
    asset_id: int,
    body: svc.MaintenanceCreate,
    db=Depends(session),
    actor=Depends(principal),
):
    return write(db, actor, svc.add_maintenance, asset_id, body)


@router.post("/assets/{asset_id}/return-request", status_code=201)
def submit_return_request(
    asset_id: int,
    body: svc.ReturnRequestCreate,
    db=Depends(session),
    actor=Depends(principal),
):
    return write(db, actor, svc.create_asset_request, asset_id, body)


@router.get("/requestable-assets")
def catalog(db=Depends(session), actor=Depends(principal)):
    require(actor.role in ("EMPLOYEE", "IT_SUPPORT"))
    pending = select(AssetRequest.asset_id).where(AssetRequest.status == "PENDING")
    rows = db.scalars(select(Device).where(Device.status == "AVAILABLE", Device.archived_at.is_(None),
        Device.id.not_in(pending)).order_by(Device.tag))
    return [dict(id=d.id, label=f"{d.brand} {d.model} | {d.kind} | {d.tag} | Serial: {d.serial or 'Not recorded'}") for d in rows]


@router.post("/asset-requests", status_code=201)
def new_request(body: svc.NewRequest, db=Depends(session), actor=Depends(principal)):
    return write(db, actor, svc.create_asset_request, body.asset_id, body)


@router.get("/asset-requests")
def list_requests(
    status: str = "",
    number: int = 1,
    size: int = 25,
    db=Depends(session),
    actor=Depends(principal),
):
    require(actor.role in ("ADMIN", "EMPLOYEE","IT_SUPPORT"))
    stmt = select(AssetRequest).order_by(AssetRequest.id.desc())
    if actor.role != "ADMIN":
        stmt = stmt.where(AssetRequest.employee_id == actor.id)
    if status:
        stmt = stmt.where(AssetRequest.status == status)
    return page(db, stmt, lambda r: svc._serialize_request(db, r), number, size)  # pylint: disable=protected-access


@router.post("/asset-requests/{request_id}/decision")
def decide_request(
    request_id: int,
    body: svc.ReturnRequestDecision,
    db=Depends(session),
    actor=Depends(principal),
):
    if actor.role != "ADMIN":
        own_request = select(AssetRequest.id).where(
            AssetRequest.id == request_id, AssetRequest.employee_id == actor.id
        )
        require(db.scalar(own_request), "Record not found", 404)
        require(False, "Only administrators can decide requests", 403)
    return write(db, actor, svc.decide_asset_request, request_id, body)
