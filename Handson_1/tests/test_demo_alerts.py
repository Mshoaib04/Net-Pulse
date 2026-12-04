import sys
from datetime import datetime

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import AlertRow, DeviceRow
from scripts import demo_alerts


def test_demo_seed_backup_repeat_and_cleanup_preserves_other_alerts(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    engine = create_engine(f"sqlite:///{tmp_path / 'netpulse.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr(demo_alerts, "SessionLocal", factory)
    with factory.begin() as session:
        for number in range(3):
            session.add(DeviceRow(device_id=str(number), name=str(number), device_type="router", ip_address=f"10.0.0.{number + 1}", status="online"))
        session.add(AlertRow(device_id="0", message="original alert", timestamp=datetime(2026, 1, 1)))
    monkeypatch.setattr(sys, "argv", ["demo_alerts"])
    demo_alerts.main()
    demo_alerts.main()
    with factory() as session:
        assert len(session.scalars(select(AlertRow)).all()) == 5
    assert len(list(tmp_path.glob("netpulse-backup-*.db"))) == 2
    monkeypatch.setattr(sys, "argv", ["demo_alerts", "--cleanup"])
    demo_alerts.main()
    with factory() as session:
        assert [row.message for row in session.scalars(select(AlertRow)).all()] == ["original alert"]
    engine.dispose()
