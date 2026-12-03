from django.contrib import admin
from .models import UserEvent, UserFeedback


@admin.register(UserEvent)
class UserEventAdmin(admin.ModelAdmin):
    list_display = ("created_at", "event_type", "page_path", "target", "duration_sec", "user", "session_short")
    list_filter = ("event_type", "page_path", "created_at")
    search_fields = ("page_path", "page_title", "target", "session_id", "user__username")
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"

    @admin.display(description="停留（秒）")
    def duration_sec(self, obj):
        return f"{obj.duration_ms / 1000:.1f}s" if obj.duration_ms else "-"

    @admin.display(description="訪客 ID")
    def session_short(self, obj):
        return obj.session_id[:8] if obj.session_id else "-"


@admin.register(UserFeedback)
class UserFeedbackAdmin(admin.ModelAdmin):
    list_display = ("created_at", "rating", "nickname", "page_path", "short_comment", "user")
    list_filter = ("rating", "page_path", "created_at")
    search_fields = ("nickname", "comment", "page_path", "user__username")
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"

    @admin.display(description="意見摘要")
    def short_comment(self, obj):
        if not obj.comment:
            return "（僅按讚／倒讚）"
        return obj.comment[:40] + ("…" if len(obj.comment) > 40 else "")
