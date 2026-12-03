import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="UserEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("session_id", models.CharField(db_index=True, max_length=64, verbose_name="訪客識別碼")),
                (
                    "event_type",
                    models.CharField(
                        choices=[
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
                        ],
                        db_index=True,
                        max_length=32,
                        verbose_name="事件類型",
                    ),
                ),
                ("page_path", models.CharField(db_index=True, max_length=255, verbose_name="頁面路徑")),
                ("page_title", models.CharField(blank=True, max_length=120, verbose_name="頁面名稱")),
                ("target", models.CharField(blank=True, max_length=200, verbose_name="操作目標／功能名稱")),
                ("duration_ms", models.PositiveIntegerField(default=0, verbose_name="前景停留時間（毫秒）")),
                ("metadata", models.JSONField(blank=True, default=dict, verbose_name="附加資訊")),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="紀錄時間")),
                (
                    "user",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="會員帳號",
                    ),
                ),
            ],
            options={
                "verbose_name": "使用者行為事件",
                "verbose_name_plural": "使用者行為事件",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="UserFeedback",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("session_id", models.CharField(db_index=True, max_length=64, verbose_name="訪客識別碼")),
                ("page_path", models.CharField(db_index=True, max_length=255, verbose_name="所在頁面")),
                ("page_title", models.CharField(blank=True, max_length=120, verbose_name="頁面名稱")),
                (
                    "rating",
                    models.CharField(
                        choices=[("like", "按讚 👍"), ("dislike", "倒讚 👎")],
                        db_index=True,
                        max_length=16,
                        verbose_name="評價",
                    ),
                ),
                ("nickname", models.CharField(blank=True, max_length=60, verbose_name="填寫者（組別／姓名）")),
                ("comment", models.TextField(blank=True, verbose_name="意見與改善建議")),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="送出時間")),
                (
                    "user",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="會員帳號",
                    ),
                ),
            ],
            options={
                "verbose_name": "使用者回饋",
                "verbose_name_plural": "使用者回饋",
                "ordering": ["-created_at"],
            },
        ),
    ]
