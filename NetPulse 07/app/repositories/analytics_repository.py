from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import (
    DeviceAlertAnalytics,
    DeviceAnalyticsResponse,
    DeviceTypeAnalytics,
    LatestAlertAnalytics,
)


class AnalyticsRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_device_analytics(self) -> DeviceAnalyticsResponse:
        supported_device = or_(
            DeviceRow.device_type == "router",
            DeviceRow.device_type == "switch",
            DeviceRow.device_type == "server",
        )
        totals = self.session.execute(
            select(
                func.count(DeviceRow.device_id),
                func.sum(case((and_(DeviceRow.status == "online", supported_device), 1), else_=0)),
                func.sum(case((and_(DeviceRow.status == "offline", supported_device), 1), else_=0)),
            )
        ).one()

        grouped_rows = self.session.execute(
            select(DeviceRow.device_type, DeviceRow.status, func.count())
            .where(and_(supported_device, or_(
                DeviceRow.status == "online", DeviceRow.status == "offline"
            )))
            .group_by(DeviceRow.device_type, DeviceRow.status)
        ).all()
        type_counts = {
            device_type: {"online": 0, "offline": 0}
            for device_type in ("router", "switch", "server")
        }
        for device_type, status, count in grouped_rows:
            type_counts[device_type][status] = count

        alert_counts = self.session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                func.count(AlertRow.id).label("alert_count"),
            )
            .outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .order_by(DeviceRow.device_id)
        ).all()
        repeated_alerts = self.session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                func.count(AlertRow.id).label("alert_count"),
            )
            .join(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .having(func.count(AlertRow.id) > 1)
            .order_by(func.count(AlertRow.id).desc(), DeviceRow.device_id)
        ).all()

        ranked_alerts = (
            select(
                AlertRow.id.label("id"),
                AlertRow.device_id.label("device_id"),
                AlertRow.message.label("message"),
                AlertRow.timestamp.label("timestamp"),
                func.row_number().over(
                    partition_by=AlertRow.device_id,
                    order_by=(AlertRow.timestamp.desc(), AlertRow.id.desc()),
                ).label("alert_rank"),
            )
            .subquery()
        )
        latest_alerts = self.session.execute(
            select(
                ranked_alerts.c.id,
                ranked_alerts.c.device_id,
                DeviceRow.name,
                ranked_alerts.c.message,
                ranked_alerts.c.timestamp,
            )
            .join(DeviceRow, DeviceRow.device_id == ranked_alerts.c.device_id)
            .where(ranked_alerts.c.alert_rank == 1)
            .order_by(ranked_alerts.c.timestamp.desc(), ranked_alerts.c.id.desc())
        ).all()

        alert_count_rows = [
            DeviceAlertAnalytics(device_id=device_id, device_name=name, alert_count=count)
            for device_id, name, count in alert_counts
        ]
        return DeviceAnalyticsResponse(
            total_devices=totals[0] or 0,
            online_count=totals[1] or 0,
            offline_count=totals[2] or 0,
            device_type_counts=[
                DeviceTypeAnalytics(
                    device_type=device_type,
                    online_count=type_counts[device_type]["online"],
                    offline_count=type_counts[device_type]["offline"],
                )
                for device_type in ("router", "switch", "server")
            ],
            total_alerts=self.session.scalar(select(func.count(AlertRow.id))) or 0,
            alert_counts_per_device=alert_count_rows,
            repeated_alert_devices=[
                DeviceAlertAnalytics(device_id=device_id, device_name=name, alert_count=count)
                for device_id, name, count in repeated_alerts
            ],
            latest_alerts=[
                LatestAlertAnalytics(
                    id=alert_id,
                    device_id=device_id,
                    device_name=name,
                    message=message,
                    timestamp=timestamp,
                )
                for alert_id, device_id, name, message, timestamp in latest_alerts
            ],
        )