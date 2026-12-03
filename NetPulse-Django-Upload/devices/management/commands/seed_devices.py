from django.core.management.base import BaseCommand

from devices.models import Device


SEED_DEVICES = (
    ("RTR-CHN-001", "Chennai Core Router", "Router", "10.10.1.1", "Online", "Chennai"),
    ("RTR-BLR-001", "Bengaluru Edge Router", "Router", "10.20.1.1", "Online", "Bengaluru"),
    ("RTR-HYD-001", "Hyderabad Branch Router", "Router", "10.30.1.1", "Online", "Hyderabad"),
    ("RTR-CBE-001", "Coimbatore WAN Router", "Router", "10.40.1.1", "Offline", "Coimbatore"),
    ("RTR-MUM-001", "Mumbai Gateway Router", "Router", "10.50.1.1", "Online", "Mumbai"),
    ("SWT-CHN-001", "Chennai Floor 1 Switch", "Switch", "10.10.2.11", "Online", "Chennai"),
    ("SWT-BLR-001", "Bengaluru Core Switch", "Switch", "10.20.2.11", "Online", "Bengaluru"),
    ("SWT-HYD-001", "Hyderabad Access Switch", "Switch", "10.30.2.11", "Offline", "Hyderabad"),
    ("SWT-CBE-001", "Coimbatore Office Switch", "Switch", "10.40.2.11", "Online", "Coimbatore"),
    ("SWT-MUM-001", "Mumbai Data Floor Switch", "Switch", "10.50.2.11", "Online", "Mumbai"),
    ("SRV-CHN-001", "Chennai Backup Server", "Server", "10.10.3.21", "Offline", "Chennai"),
    ("SRV-BLR-001", "Bengaluru File Server", "Server", "10.20.3.21", "Online", "Bengaluru"),
    ("SRV-HYD-001", "Hyderabad Application Server", "Server", "10.30.3.21", "Online", "Hyderabad"),
    ("SRV-CBE-001", "Coimbatore Database Server", "Server", "10.40.3.21", "Offline", "Coimbatore"),
    ("SRV-MUM-001", "Mumbai Monitoring Server", "Server", "10.50.3.21", "Online", "Mumbai"),
)


class Command(BaseCommand):
    help = "Add the 15 NetPulse demonstration devices without changing existing records."

    def handle(self, *args, **options):
        created_count = 0
        existing_count = 0

        for device_id, name, device_type, ip, status, location in SEED_DEVICES:
            _, created = Device.objects.get_or_create(
                device_id=device_id,
                defaults={
                    "device_name": name,
                    "device_type": device_type,
                    "ip_address": ip,
                    "status": status,
                    "location": location,
                },
            )
            if created:
                created_count += 1
            else:
                existing_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed complete: {created_count} created, {existing_count} already existed, "
                f"{Device.objects.count()} devices total."
            )
        )
