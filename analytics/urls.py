from django.urls import path
from . import views

app_name = "analytics"

urlpatterns = [
    path("api/events/", views.record_event, name="record_event"),
    path("api/feedback/", views.submit_feedback, name="submit_feedback"),
    path("api/events/summary/", views.events_summary_api, name="events_summary"),
    path("analytics/", views.dashboard, name="dashboard"),
    path("analytics/export/events.csv", views.export_events_csv, name="export_events_csv"),
    path("analytics/export/feedback.csv", views.export_feedback_csv, name="export_feedback_csv"),
]
