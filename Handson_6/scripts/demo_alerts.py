import argparse
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select
from app.db.database import SessionLocal
from app.db.models import AlertRow, DeviceRow

MARKER = "[NetPulse demo alert]"


def main():
    parser = argparse.ArgumentParser(description="Seed or remove only marked demo alerts.")
    parser.add_argument("--cleanup", action="store_true")
    args = parser.parse_args()
    database = Path("netpulse.db")
    if not database.is_file():
        raise SystemExit("netpulse.db not found. Run seed_devices.py from the project root first.")
    backup = Path(f"netpulse-backup-{datetime.now(timezone.utc):%Y%m%dT%H%M%S%fZ}.db")
    with sqlite3.connect(database) as source, sqlite3.connect(backup) as target:
        source.backup(target)
    print(f"Backup: {backup}")
    with SessionLocal.begin() as session:
        if args.cleanup:
            rows = session.scalars(select(AlertRow).where(AlertRow.message.startswith(MARKER))).all()
            for row in rows:
                session.delete(row)
            print(f"Removed {len(rows)} marked demo alerts.")
            return
        devices = session.scalars(select(DeviceRow).order_by(DeviceRow.device_id).limit(3)).all()
        if len(devices) < 3:
            raise SystemExit("At least three devices are required; no alerts were written.")
        for device, number in ((devices[0], 1), (devices[0], 2), (devices[1], 3), (devices[2], 4)):
            message = f"{MARKER} event {number}"
            existing = session.scalar(select(AlertRow).where(AlertRow.device_id == device.device_id, AlertRow.message == message))
            if not existing:
                session.add(AlertRow(device_id=device.device_id, message=message, timestamp=datetime.now(timezone.utc)))
        session.flush()
        rows = session.scalars(select(AlertRow).where(AlertRow.message.startswith(MARKER)).order_by(AlertRow.id)).all()
        print("Demo alert IDs:", ", ".join(str(row.id) for row in rows))


if __name__ == "__main__":
    main()
