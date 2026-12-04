from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.db.models import AlertRow, DeviceRow


def device_analytics(session: Session) -> dict:
    grouped = session.execute(
        select(DeviceRow.device_type, DeviceRow.status, func.count())
        .where(and_(or_(DeviceRow.status == "online", DeviceRow.status == "offline")))
        .group_by(DeviceRow.device_type, DeviceRow.status)
        .order_by(DeviceRow.device_type, DeviceRow.status)
    ).all()
    by_type = {kind: {"device_type": kind, "online": 0, "offline": 0}
               for kind in ("router", "switch", "server")}
    for kind, status, count in grouped:
        by_type[kind][status] = count
    per_device = session.execute(
        select(DeviceRow.device_id, DeviceRow.name, func.count(AlertRow.id).label("alert_count"))
        .outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id)
        .group_by(DeviceRow.device_id, DeviceRow.name).order_by(DeviceRow.device_id)
    ).all()
    repeated = session.execute(
        select(DeviceRow.device_id, DeviceRow.name, func.count(AlertRow.id).label("alert_count"))
        .join(AlertRow, AlertRow.device_id == DeviceRow.device_id)
        .group_by(DeviceRow.device_id, DeviceRow.name)
        .having(func.count(AlertRow.id) > 1).order_by(DeviceRow.device_id)
    ).all()
    latest = aliased(AlertRow)
    latest_id = (select(AlertRow.id).where(AlertRow.device_id == DeviceRow.device_id)
                 .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc()).limit(1).correlate(DeviceRow).scalar_subquery())
    latest_rows = session.execute(
        select(DeviceRow.device_id, DeviceRow.name, latest.message, latest.timestamp)
        .join(latest, latest.id == latest_id)
        .order_by(latest.timestamp.desc(), latest.id.desc())
    ).all()
    online = sum(row["online"] for row in by_type.values())
    offline = sum(row["offline"] for row in by_type.values())
    return {
        "total_devices": online + offline, "online_devices": online, "offline_devices": offline,
        "by_type": list(by_type.values()),
        "total_alerts": session.scalar(select(func.count(AlertRow.id))),
        "alerts_per_device": [dict(row._mapping) for row in per_device],
        "repeated_alert_devices": [dict(row._mapping) for row in repeated],
        "latest_alerts": [dict(row._mapping) for row in latest_rows],
    }
