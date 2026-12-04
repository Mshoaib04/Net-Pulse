from django.core.management.base import BaseCommand
from devices.models import Device


class Command(BaseCommand):
    help = "Add 15 demo devices without changing existing records."

    def handle(self, *args, **options):
        locations = ["Chennai", "Bengaluru", "Hyderabad", "Coimbatore", "Mumbai"]
        created_count = 0
        for index in range(15):
            kind = ("router", "switch", "server")[index // 5]
            _, created = Device.objects.get_or_create(
                device_id=f"DEMO-{index + 1:02}",
                defaults={
                    "device_name": f"{locations[index % 5]}-{kind.title()}-{index + 1:02}",
                    "device_type": kind, "ip_address": f"192.168.80.{index + 11}",
                    "status": "offline" if index in (1, 4, 7, 12) else "online",
                    "location": locations[index % 5],
                },
            )
            created_count += int(created)
        self.stdout.write(f"Created: {created_count}; existing: {15 - created_count}; total: {Device.objects.count()}")
