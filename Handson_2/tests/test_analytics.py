from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import AlertRow, DeviceRow
from app.repositories.analytics import device_analytics


def test_analytics_empty_and_alert_groups(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        assert device_analytics(session)["total_devices"] == 0
        session.add_all([
            DeviceRow(device_id="a", name="A", device_type="router", ip_address="10.0.0.1", status="online"),
            DeviceRow(device_id="b", name="B", device_type="switch", ip_address="10.0.0.2", status="offline"),
            AlertRow(device_id="a", message="old", timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc)),
            AlertRow(device_id="a", message="new", timestamp=datetime(2026, 2, 1, tzinfo=timezone.utc)),
        ])
        session.flush()
        result = device_analytics(session)
        assert (result["total_devices"], result["online_devices"], result["offline_devices"], result["total_alerts"]) == (2, 1, 1, 2)
        assert result["repeated_alert_devices"][0]["alert_count"] == 2
        assert result["alerts_per_device"][1]["alert_count"] == 0
        assert result["latest_alerts"][0]["message"] == "new"
    engine.dispose()
