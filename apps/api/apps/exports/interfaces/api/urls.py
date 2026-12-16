from __future__ import annotations

from django.urls import path

from apps.exports.interfaces.api.views import ExportFileView, ExportImageView

app_name = "exports"

urlpatterns = [
    path("file/", ExportFileView.as_view(), name="file"),
    path("image/", ExportImageView.as_view(), name="image"),
]
