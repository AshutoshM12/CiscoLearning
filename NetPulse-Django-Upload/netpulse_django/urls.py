from django.contrib import admin
from django.urls import path

from devices import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.dashboard, name="dashboard"),
    path("devices/", views.device_list, name="device_list"),
]
