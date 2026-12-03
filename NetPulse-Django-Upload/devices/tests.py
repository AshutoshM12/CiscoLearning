from io import StringIO

from django.contrib import admin
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Device


class DeviceModelAndAdminTests(TestCase):
    def test_device_defaults_string_and_admin_registration(self):
        device = Device.objects.create(
            device_id="TEST-001",
            device_name="Test router",
            device_type=Device.DeviceType.ROUTER,
            ip_address="10.0.0.1",
            location="Chennai",
        )
        self.assertEqual(device.status, Device.Status.ONLINE)
        self.assertEqual(str(device), "TEST-001 - Test router")
        self.assertIn(Device, admin.site._registry)
        device_admin = admin.site._registry[Device]
        self.assertEqual(device_admin.ordering, ("device_id",))
        self.assertEqual(device_admin.list_filter, ("device_type", "status"))

    def test_device_id_must_be_unique(self):
        Device.objects.create(
            device_id="UNIQUE-001",
            device_name="First",
            device_type=Device.DeviceType.ROUTER,
            ip_address="10.0.0.2",
            location="Chennai",
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Device.objects.create(
                    device_id="UNIQUE-001",
                    device_name="Duplicate",
                    device_type=Device.DeviceType.SWITCH,
                    ip_address="10.0.0.3",
                    location="Mumbai",
                )


class DeviceDashboardTests(TestCase):
    def create_device(
        self,
        device_id="TEST-001",
        name="Chennai router",
        device_type=Device.DeviceType.ROUTER,
        ip="10.0.0.1",
        status=Device.Status.ONLINE,
        location="Chennai",
    ):
        return Device.objects.create(
            device_id=device_id,
            device_name=name,
            device_type=device_type,
            ip_address=ip,
            status=status,
            location=location,
        )

    def test_dashboard_counts_are_database_backed(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_devices"], 0)
        self.assertEqual(response.context["online_devices"], 0)
        self.assertEqual(response.context["offline_devices"], 0)
        self.assertEqual(response.context["location_count"], 0)

        self.create_device()
        self.create_device(
            device_id="TEST-002",
            name="Mumbai server",
            device_type=Device.DeviceType.SERVER,
            ip="10.0.0.2",
            status=Device.Status.OFFLINE,
            location="Mumbai",
        )
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.context["total_devices"], 2)
        self.assertEqual(response.context["online_devices"], 1)
        self.assertEqual(response.context["offline_devices"], 1)
        self.assertEqual(response.context["location_count"], 2)
        self.assertContains(response, reverse("admin:devices_device_add"))

    def test_inventory_shows_empty_state_and_device_fields(self):
        url = reverse("device_list")
        response = self.client.get(url)
        self.assertContains(response, "No devices found")

        device = self.create_device()
        response = self.client.get(url)
        self.assertContains(response, device.device_id)
        self.assertContains(response, device.device_name)
        self.assertContains(response, device.ip_address)
        self.assertContains(response, "Chennai")
        self.assertContains(response, reverse("admin:devices_device_add"))

    def test_search_matches_name_id_ip_or_location(self):
        self.create_device()
        self.create_device(
            device_id="BLR-002",
            name="Bengaluru file server",
            device_type=Device.DeviceType.SERVER,
            ip="10.0.0.2",
            location="Bengaluru",
        )
        for term, expected, unexpected in (
            ("Chennai router", "TEST-001", "BLR-002"),
            ("BLR-002", "BLR-002", "TEST-001"),
            ("10.0.0.2", "BLR-002", "TEST-001"),
            ("Bengaluru", "BLR-002", "TEST-001"),
        ):
            with self.subTest(term=term):
                response = self.client.get(reverse("device_list"), {"q": term})
                self.assertContains(response, expected)
                self.assertNotContains(response, unexpected)

    def test_type_status_and_combined_filters(self):
        self.create_device()
        self.create_device(
            device_id="TEST-002",
            name="Offline server",
            device_type=Device.DeviceType.SERVER,
            ip="10.0.0.2",
            status=Device.Status.OFFLINE,
            location="Mumbai",
        )
        url = reverse("device_list")
        self.assertContains(self.client.get(url, {"device_type": "Server"}), "TEST-002")
        response = self.client.get(url, {"status": "Online"})
        self.assertContains(response, "TEST-001")
        self.assertNotContains(response, "TEST-002")
        response = self.client.get(url, {"device_type": "Server", "status": "Online"})
        self.assertNotContains(response, "TEST-002")
        self.assertContains(response, "No devices found")
        response = self.client.get(url, {"device_type": "invalid", "status": "invalid"})
        self.assertEqual(response.context["devices"].count(), 2)


class SeedDevicesCommandTests(TestCase):
    def test_seed_command_is_idempotent_and_reports_counts(self):
        first_output = StringIO()
        call_command("seed_devices", stdout=first_output)
        self.assertIn("15 created, 0 already existed, 15 devices total", first_output.getvalue())
        self.assertEqual(Device.objects.count(), 15)
        self.assertEqual(Device.objects.filter(status=Device.Status.ONLINE).count(), 11)
        self.assertEqual(Device.objects.filter(status=Device.Status.OFFLINE).count(), 4)
        self.assertEqual(Device.objects.values("location").distinct().count(), 5)
        self.assertEqual(Device.objects.filter(device_type=Device.DeviceType.ROUTER).count(), 5)
        self.assertEqual(Device.objects.filter(location="Chennai").count(), 3)
        self.assertTrue(Device.objects.filter(device_name__icontains="backup").exists())

        second_output = StringIO()
        call_command("seed_devices", stdout=second_output)
        self.assertIn("0 created, 15 already existed, 15 devices total", second_output.getvalue())
        self.assertEqual(Device.objects.count(), 15)

    def test_seed_preserves_existing_records(self):
        existing = Device.objects.create(
            device_id="RTR-CHN-001",
            device_name="Learner-edited router",
            device_type=Device.DeviceType.ROUTER,
            ip_address="10.99.0.1",
            status=Device.Status.OFFLINE,
            location="Learner location",
        )
        output = StringIO()
        call_command("seed_devices", stdout=output)
        existing.refresh_from_db()
        self.assertEqual(existing.device_name, "Learner-edited router")
        self.assertEqual(existing.ip_address, "10.99.0.1")
        self.assertEqual(existing.status, Device.Status.OFFLINE)
        self.assertEqual(Device.objects.count(), 15)
        self.assertIn("14 created, 1 already existed, 15 devices total", output.getvalue())
