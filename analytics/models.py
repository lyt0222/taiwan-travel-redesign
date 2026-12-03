from django.conf import settings
from django.db import models


class UserEvent(models.Model):
    """Week 10/11：記錄使用者主要操作與頁面前景停留時間（存入 Neon PostgreSQL）"""

    EVENT_CHOICES = [
        ("page_view", "進入頁面"),
        ("page_stay", "頁面前景停留"),
        ("click", "點擊元素"),
        ("search", "送出查詢"),
        ("filter", "篩選條件切換"),
        ("tab_switch", "詳情分頁切換"),
        ("toggle_big_font", "切換大字模式"),
        ("favorite_toggle", "行程收藏操作"),
        ("feedback_like", "回饋：按讚"),
        ("feedback_dislike", "回饋：倒讚"),
        ("feedback_comment", "回饋：送出意見"),
    ]

    session_id = models.CharField("訪客識別碼", max_length=64, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="會員帳號",
    )
    event_type = models.CharField("事件類型", max_length=32, choices=EVENT_CHOICES, db_index=True)
    page_path = models.CharField("頁面路徑", max_length=255, db_index=True)
    page_title = models.CharField("頁面名稱", max_length=120, blank=True)
    target = models.CharField("操作目標／功能名稱", max_length=200, blank=True)
    duration_ms = models.PositiveIntegerField("前景停留時間（毫秒）", default=0)
    metadata = models.JSONField("附加資訊", default=dict, blank=True)
    created_at = models.DateTimeField("紀錄時間", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "使用者行為事件"
        verbose_name_plural = "使用者行為事件"
        ordering = ["-created_at"]

    def __str__(self):
        if self.event_type == "page_stay":
            return f"[{self.page_path}] 停留 {self.duration_ms / 1000:.1f}s"
        return f"[{self.get_event_type_display()}] {self.page_path} - {self.target}"


class UserFeedback(models.Model):
    """Week 10/11：使用者按讚、倒讚與意見表單紀錄（存入 Neon PostgreSQL）"""

    RATING_CHOICES = [
        ("like", "按讚 👍"),
        ("dislike", "倒讚 👎"),
    ]

    session_id = models.CharField("訪客識別碼", max_length=64, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="會員帳號",
    )
    page_path = models.CharField("所在頁面", max_length=255, db_index=True)
    page_title = models.CharField("頁面名稱", max_length=120, blank=True)
    rating = models.CharField("評價", max_length=16, choices=RATING_CHOICES, db_index=True)
    nickname = models.CharField("填寫者（組別／姓名）", max_length=60, blank=True)
    comment = models.TextField("意見與改善建議", blank=True)
    created_at = models.DateTimeField("送出時間", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "使用者回饋"
        verbose_name_plural = "使用者回饋"
        ordering = ["-created_at"]

    def __str__(self):
        who = self.nickname or (self.user.username if self.user else "匿名訪客")
        return f"{self.get_rating_display()} ({who}) - {self.page_path}"
