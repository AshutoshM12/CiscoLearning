from django.db.models import Q
from django.shortcuts import render

from .models import Device


def _filtered_devices(params):
    devices = Device.objects.all()
    query = params.get("q", "").strip()
    device_type = params.get("device_type", "")
    status = params.get("status", "")

    if query:
        devices = devices.filter(
            Q(device_name__icontains=query)
            | Q(device_id__icontains=query)
            | Q(ip_address__icontains=query)
            | Q(location__icontains=query)
        )
    if device_type in Device.DeviceType.values:
        devices = devices.filter(device_type=device_type)
    if status in Device.Status.values:
        devices = devices.filter(status=status)

    return devices, query, device_type, status


def dashboard(request):
    devices = Device.objects.all()
    context = {
        "total_devices": devices.count(),
        "online_devices": devices.filter(status=Device.Status.ONLINE).count(),
        "offline_devices": devices.filter(status=Device.Status.OFFLINE).count(),
        "location_count": devices.values("location").distinct().count(),
    }
    return render(request, "devices/dashboard.html", context)


def device_list(request):
    devices, query, device_type, status = _filtered_devices(request.GET)
    context = {
        "devices": devices,
        "query": query,
        "selected_type": device_type,
        "selected_status": status,
        "device_types": Device.DeviceType.choices,
        "statuses": Device.Status.choices,
    }
    return render(request, "devices/device_list.html", context)
