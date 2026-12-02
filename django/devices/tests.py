from io import StringIO
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from .models import Device


class DeviceTests(TestCase):
    def test_seed_and_dashboard(self):
        output = StringIO()
        call_command("seed_devices", stdout=output)
        call_command("seed_devices", stdout=output)
        self.assertIn("Created: 0; existing: 15", output.getvalue())
        self.assertEqual(Device.objects.count(), 15)
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.context["counts"], {"total": 15, "online": 11, "offline": 4, "locations": 5})
        self.assertContains(response, reverse("admin:devices_device_add"))
        self.assertIn(Device, admin.site._registry)

    def test_filters_and_empty(self):
        call_command("seed_devices", stdout=StringIO())
        response = self.client.get(reverse("device_list"), {"search": "Chennai", "status": "online", "device_type": "router"})
        self.assertEqual(len(response.context["devices"]), 1)
        self.assertContains(self.client.get(reverse("device_list"), {"search": "no-such-device"}), "No devices found.")

    def test_defaults_unique_and_preservation(self):
        device = Device.objects.create(device_id="DEMO-01", device_name="Custom", device_type="server", ip_address="10.0.0.1", location="Custom")
        self.assertEqual(device.status, "online")
        self.assertEqual(str(device), "DEMO-01 - Custom")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Device.objects.create(device_id="DEMO-01", device_name="Duplicate", device_type="router", ip_address="10.0.0.2", location="Here")
        call_command("seed_devices", stdout=StringIO())
        device.refresh_from_db()
        self.assertEqual(device.device_name, "Custom")

    def test_admin_add_and_edit(self):
        user = get_user_model().objects.create_superuser(username="local-test", password=None)
        self.client.force_login(user)
        response = self.client.post(reverse("admin:devices_device_add"), {
            "device_id": "ADMIN-1", "device_name": "Admin device", "device_type": "router",
            "ip_address": "10.0.0.1", "status": "online", "location": "Chennai",
        })
        self.assertEqual(response.status_code, 302)
        device = Device.objects.get(device_id="ADMIN-1")
        response = self.client.post(reverse("admin:devices_device_change", args=[device.pk]), {
            "device_id": "ADMIN-1", "device_name": "Updated", "device_type": "router",
            "ip_address": "10.0.0.1", "status": "offline", "location": "Chennai",
        })
        self.assertEqual(response.status_code, 302)
        device.refresh_from_db()
        self.assertEqual((device.device_name, device.status), ("Updated", "offline"))
