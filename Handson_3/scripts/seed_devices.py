import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.db.database import Base, SessionLocal, engine
from app.db.models import DeviceRow
from sqlalchemy import or_, select

DATA = [
    ("RTR-101", "Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
    ("RTR-102", "Branch-Router-02", "router", "192.168.60.12", "offline"),
    ("RTR-103", "Office-Router-03", "router", "192.168.60.13", "online"),
    ("RTR-104", "Edge-Router-04", "router", "192.168.60.14", "online"),
    ("RTR-105", "Lab-Router-05", "router", "192.168.60.15", "offline"),
    ("SW-101", "Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
    ("SW-102", "Floor-Switch-02", "switch", "10.20.60.22", "online"),
    ("SW-103", "Branch-Switch-03", "switch", "10.20.60.23", "offline"),
    ("SW-104", "Lab-Switch-04", "switch", "10.20.60.24", "online"),
    ("SW-105", "Access-Switch-05", "switch", "10.20.60.25", "online"),
    ("SRV-101", "App-Server-01", "server", "172.16.60.31", "online"),
    ("SRV-102", "Database-Server-02", "server", "172.16.60.32", "online"),
    ("SRV-103", "Backup-Server-03", "server", "172.16.60.33", "offline"),
    ("SRV-104", "File-Server-04", "server", "172.16.60.34", "online"),
    ("SRV-105", "Monitoring-Server-05", "server", "172.16.60.35", "online"),
]


def main():
    Base.metadata.create_all(bind=engine)
    inserted = skipped = 0
    with SessionLocal.begin() as session:
        for device_id, name, kind, ip, status in DATA:
            existing = session.scalar(select(DeviceRow).where(or_(DeviceRow.device_id == device_id, DeviceRow.name == name, DeviceRow.ip_address == ip)))
            if existing:
                skipped += 1
                continue
            session.add(DeviceRow(device_id=device_id, name=name, device_type=kind, ip_address=ip, status=status))
            inserted += 1
    print(f"Inserted: {inserted}; skipped: {skipped}")


if __name__ == "__main__":
    main()
