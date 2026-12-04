from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import DeviceRow


def main():
    with TemporaryDirectory() as directory:
        engine = create_engine(f"sqlite:///{Path(directory) / 'crud.db'}")
        try:
            Base.metadata.create_all(engine)
            with Session(engine) as session:
                row = DeviceRow(device_id="DEMO-1", name="Demo", device_type="router",
                                ip_address="192.168.10.1", status="online")
                session.add(row)
                session.commit()
                print("Create:", row.device_id)
                row = session.scalar(select(DeviceRow).where(DeviceRow.device_id == "DEMO-1"))
                print("Read:", row.device_id, row.status)
                row.status = "offline"
                session.commit()
                print("Update:", row.status)
                session.delete(row)
                session.commit()
                print("Delete:", session.get(DeviceRow, "DEMO-1") is None)
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
