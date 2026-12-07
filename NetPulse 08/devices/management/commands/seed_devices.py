from django.core.management.base import BaseCommand

from devices.models import Device


SEED_DEVICES = (
    ('RTR-101', 'Chennai Core Router', Device.DeviceType.ROUTER, '10.10.1.1', Device.Status.ONLINE, 'Chennai'),
    ('RTR-102', 'Bengaluru Edge Router', Device.DeviceType.ROUTER, '10.10.2.1', Device.Status.ONLINE, 'Bengaluru'),
    ('RTR-103', 'Hyderabad Branch Router', Device.DeviceType.ROUTER, '10.10.3.1', Device.Status.OFFLINE, 'Hyderabad'),
    ('RTR-104', 'Coimbatore Gateway Router', Device.DeviceType.ROUTER, '10.10.4.1', Device.Status.ONLINE, 'Coimbatore'),
    ('RTR-105', 'Mumbai Backup Router', Device.DeviceType.ROUTER, '10.10.5.1', Device.Status.OFFLINE, 'Mumbai'),
    ('SW-201', 'Chennai Distribution Switch', Device.DeviceType.SWITCH, '10.20.1.2', Device.Status.ONLINE, 'Chennai'),
    ('SW-202', 'Bengaluru Access Switch', Device.DeviceType.SWITCH, '10.20.2.2', Device.Status.ONLINE, 'Bengaluru'),
    ('SW-203', 'Hyderabad Office Switch', Device.DeviceType.SWITCH, '10.20.3.2', Device.Status.ONLINE, 'Hyderabad'),
    ('SW-204', 'Coimbatore Lab Switch', Device.DeviceType.SWITCH, '10.20.4.2', Device.Status.ONLINE, 'Coimbatore'),
    ('SW-205', 'Mumbai Floor Switch', Device.DeviceType.SWITCH, '10.20.5.2', Device.Status.OFFLINE, 'Mumbai'),
    ('SRV-301', 'Chennai Application Server', Device.DeviceType.SERVER, '172.20.1.10', Device.Status.ONLINE, 'Chennai'),
    ('SRV-302', 'Bengaluru Database Server', Device.DeviceType.SERVER, '172.20.2.10', Device.Status.ONLINE, 'Bengaluru'),
    ('SRV-303', 'Hyderabad Archive Server', Device.DeviceType.SERVER, '172.20.3.10', Device.Status.ONLINE, 'Hyderabad'),
    ('SRV-304', 'Coimbatore Monitoring Server', Device.DeviceType.SERVER, '172.20.4.10', Device.Status.ONLINE, 'Coimbatore'),
    ('SRV-305', 'Mumbai Recovery Server', Device.DeviceType.SERVER, '172.20.5.10', Device.Status.OFFLINE, 'Mumbai'),
)


class Command(BaseCommand):
    help = 'Create the Hands-on 8 sample devices without overwriting existing records.'

    def handle(self, *args, **options):
        created_count = 0
        existing_count = 0
        for device_id, name, device_type, ip, status, location in SEED_DEVICES:
            _, created = Device.objects.get_or_create(
                device_id=device_id,
                defaults={
                    'device_name': name,
                    'device_type': device_type,
                    'ip_address': ip,
                    'status': status,
                    'location': location,
                },
            )
            if created:
                created_count += 1
            else:
                existing_count += 1

        self.stdout.write(self.style.SUCCESS(
            f'Seed complete: {created_count} created, {existing_count} already existed, '
            f'{Device.objects.count()} devices total.'
        ))