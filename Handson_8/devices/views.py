from django.db.models import Count, Q
from django.shortcuts import render
from .models import Device


def dashboard(request):
    counts = Device.objects.aggregate(
        total=Count("id"), online=Count("id", filter=Q(status="online")),
        offline=Count("id", filter=Q(status="offline")),
        locations=Count("location", distinct=True),
    )
    return render(request, "devices/dashboard.html", {"counts": counts})


def device_list(request):
    devices = Device.objects.order_by("device_id")
    search = request.GET.get("search", "").strip()
    status = request.GET.get("status", "")
    device_type = request.GET.get("device_type", "")
    if search:
        devices = devices.filter(Q(device_id__icontains=search) | Q(device_name__icontains=search) |
                                 Q(ip_address__icontains=search) | Q(location__icontains=search))
    if status:
        devices = devices.filter(status=status)
    if device_type:
        devices = devices.filter(device_type=device_type)
    return render(request, "devices/device_list.html", {
        "devices": devices, "search": search, "status": status, "device_type": device_type,
        "statuses": Device.Status.choices, "types": Device.DeviceType.choices,
    })
