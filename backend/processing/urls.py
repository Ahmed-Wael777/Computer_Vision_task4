"""processing/urls.py — URL patterns for the processing app."""

from django.urls import path
from . import views

urlpatterns = [
    path("threshold/", views.ThresholdView.as_view(), name="threshold"),
    path("segment/", views.SegmentView.as_view(), name="segment"),
]
