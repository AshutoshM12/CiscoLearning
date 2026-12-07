from django.test import TestCase
from io import StringIO

from django.contrib import admin
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .admin import DeviceAdmin
from .models import Device


class DeviceModelTests(TestCase):
	def test_defaults_and_string_representation(self):
		device = Device.objects.create(
			device_id='RTR-001',
			device_name='Core Router',
			device_type=Device.DeviceType.ROUTER,
			ip_address='192.168.10.1',
			location='Chennai',
		)

		self.assertEqual(device.status, Device.Status.ONLINE)
		self.assertIsNotNone(device.created_at)
		self.assertEqual(str(device), 'RTR-001 - Core Router')

	def test_device_id_is_unique(self):
		Device.objects.create(
			device_id='RTR-001',
			device_name='Core Router',
			device_type=Device.DeviceType.ROUTER,
			ip_address='192.168.10.1',
			location='Chennai',
		)
		with self.assertRaises(IntegrityError), transaction.atomic():
			Device.objects.create(
				device_id='RTR-001',
				device_name='Duplicate Router',
				device_type=Device.DeviceType.ROUTER,
				ip_address='192.168.10.2',
				location='Bengaluru',
			)


class DeviceAdminTests(TestCase):
	def test_device_is_registered_with_expected_admin_controls(self):
		self.assertIn(Device, admin.site._registry)
		device_admin = admin.site._registry[Device]
		self.assertIsInstance(device_admin, DeviceAdmin)
		self.assertEqual(device_admin.list_display, (
			'device_id', 'device_name', 'device_type', 'ip_address', 'status', 'location',
		))
		self.assertEqual(device_admin.search_fields, ('device_id', 'device_name', 'ip_address'))
		self.assertEqual(device_admin.list_filter, ('device_type', 'status'))
		self.assertEqual(device_admin.ordering, ('device_id',))


class DashboardTests(TestCase):
	def setUp(self):
		Device.objects.create(
			device_id='RTR-201',
			device_name='Chennai Core Router',
			device_type=Device.DeviceType.ROUTER,
			ip_address='10.1.0.1',
			status=Device.Status.ONLINE,
			location='Chennai',
		)
		Device.objects.create(
			device_id='SW-202',
			device_name='Bengaluru Floor Switch',
			device_type=Device.DeviceType.SWITCH,
			ip_address='10.2.0.2',
			status=Device.Status.OFFLINE,
			location='Bengaluru',
		)
		Device.objects.create(
			device_id='SRV-203',
			device_name='Chennai App Server',
			device_type=Device.DeviceType.SERVER,
			ip_address='172.20.0.3',
			status=Device.Status.ONLINE,
			location='Chennai',
		)

	def test_dashboard_counts_come_from_database(self):
		response = self.client.get(reverse('dashboard'))

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.context['total_count'], 3)
		self.assertEqual(response.context['online_count'], 2)
		self.assertEqual(response.context['offline_count'], 1)
		self.assertEqual(response.context['location_count'], 2)
		self.assertContains(response, reverse('admin:devices_device_add'))

	def test_inventory_lists_device_fields_and_empty_state(self):
		response = self.client.get(reverse('device_list'))

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'RTR-201')
		self.assertContains(response, '10.1.0.1')
		self.assertContains(response, 'Chennai')
		self.assertContains(response, 'Created')

		Device.objects.all().delete()
		empty_response = self.client.get(reverse('device_list'))
		self.assertContains(empty_response, 'No devices registered')

	def test_search_matches_name_id_ip_and_location(self):
		for term, expected in (
			('Core Router', 'RTR-201'),
			('SW-202', 'SW-202'),
			('172.20.0.3', 'SRV-203'),
			('Bengaluru', 'SW-202'),
		):
			with self.subTest(term=term):
				response = self.client.get(reverse('device_list'), {'q': term})
				self.assertContains(response, expected)
				self.assertEqual(len(response.context['devices']), 1)

	def test_device_type_and_status_filters_combine(self):
		response = self.client.get(reverse('device_list'), {
			'device_type': Device.DeviceType.ROUTER,
			'status': Device.Status.ONLINE,
		})

		self.assertEqual([device.device_id for device in response.context['devices']], ['RTR-201'])
		self.assertContains(response, 'value="Router" selected')
		self.assertContains(response, 'value="Online" selected')

	def test_no_match_has_empty_filter_state(self):
		response = self.client.get(reverse('device_list'), {'q': 'not-a-device'})

		self.assertContains(response, 'No matching devices')
		self.assertContains(response, 'not-a-device')


class SeedDevicesTests(TestCase):
	def test_seed_is_repeatable_and_preserves_existing_records(self):
		existing = Device.objects.create(
			device_id='CUSTOM-900',
			device_name='Learner-owned router',
			device_type=Device.DeviceType.ROUTER,
			ip_address='192.0.2.10',
			status=Device.Status.OFFLINE,
			location='Learner site',
		)
		first_output = StringIO()
		call_command('seed_devices', stdout=first_output)
		second_output = StringIO()
		call_command('seed_devices', stdout=second_output)

		self.assertIn('15 created, 0 already existed, 16 devices total', first_output.getvalue())
		self.assertIn('0 created, 15 already existed, 16 devices total', second_output.getvalue())
		existing.refresh_from_db()
		self.assertEqual(existing.device_name, 'Learner-owned router')
		self.assertEqual(existing.status, Device.Status.OFFLINE)
		self.assertEqual(existing.location, 'Learner site')
		self.assertEqual(Device.objects.count(), 16)
		self.assertEqual(Device.objects.filter(status=Device.Status.ONLINE).count(), 11)
		self.assertEqual(Device.objects.filter(status=Device.Status.OFFLINE).count(), 5)
		self.assertEqual(Device.objects.values('location').distinct().count(), 6)

	def test_fresh_seed_has_expected_sample_distribution(self):
		call_command('seed_devices', stdout=StringIO())

		self.assertEqual(Device.objects.count(), 15)
		self.assertEqual(Device.objects.filter(status=Device.Status.ONLINE).count(), 11)
		self.assertEqual(Device.objects.filter(status=Device.Status.OFFLINE).count(), 4)
		self.assertEqual(Device.objects.values('location').distinct().count(), 5)
		for device_type, _ in Device.DeviceType.choices:
			self.assertEqual(Device.objects.filter(device_type=device_type).count(), 5)
