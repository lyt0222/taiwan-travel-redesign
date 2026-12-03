import csv
import json
from collections import OrderedDict

from django.db.models import Avg, Count
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .models import UserEvent, UserFeedback

VALID_EVENT_TYPES = {choice[0] for choice in UserEvent.EVENT_CHOICES}

PAGE_LABELS = {
    "/": "首頁",
    "/search/": "景點查詢",
    "/spots/": "查詢結果",
    "/my-trip/": "我的行程",
    "/accounts/login/": "會員登入",
    "/accounts/register/": "會員註冊",
    "/analytics/": "行為統計儀表板",
}


def _normalize_page_group(path: str) -> str:
    if not path:
        return "其他頁面"
    if path in PAGE_LABELS:
        return PAGE_LABELS[path]
    if path.startswith("/spots/") and path != "/spots/":
        return "景點詳情頁"
    if path.startswith("/admin/"):
        return "管理後台"
    return path


def _parse_json_body(request):
    try:
        raw = request.body.decode("utf-8") if request.body else "{}"
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {}


@csrf_exempt
@require_POST
def record_event(request):
    """Week 11 API：接收前端操作事件與前景停留時間，存入 Neon PostgreSQL"""
    data = _parse_json_body(request)
    event_type = str(data.get("event_type", "click")).strip()[:32]
    if event_type not in VALID_EVENT_TYPES:
        event_type = "click"

    page_path = str(data.get("page_path", "/")).strip()[:255] or "/"
    page_title = str(data.get("page_title", "")).strip()[:120]
    target = str(data.get("target", "")).strip()[:200]
    session_id = str(data.get("session_id", "anonymous")).strip()[:64] or "anonymous"

    try:
        duration_ms = max(0, min(int(data.get("duration_ms", 0) or 0), 3_600_000))
    except (TypeError, ValueError):
        duration_ms = 0

    metadata = data.get("metadata")
    if not isinstance(metadata, dict):
        metadata = {}

    ev = UserEvent.objects.create(
        session_id=session_id,
        user=request.user if request.user.is_authenticated else None,
        event_type=event_type,
        page_path=page_path,
        page_title=page_title,
        target=target,
        duration_ms=duration_ms,
        metadata=metadata,
    )
    return JsonResponse({"ok": True, "id": ev.pk, "event_type": ev.event_type})


@csrf_exempt
@require_POST
def submit_feedback(request):
    """Week 10/11 API：接收按讚、倒讚與意見表單，存入 Neon 並同步寫入行為事件"""
    data = _parse_json_body(request)
    rating = str(data.get("rating", "")).strip().lower()
    if rating not in ("like", "dislike"):
        return JsonResponse({"ok": False, "error": "rating 必須為 like 或 dislike"}, status=400)

    page_path = str(data.get("page_path", "/")).strip()[:255] or "/"
    page_title = str(data.get("page_title", "")).strip()[:120]
    session_id = str(data.get("session_id", "anonymous")).strip()[:64] or "anonymous"
    nickname = str(data.get("nickname", "")).strip()[:60]
    comment = str(data.get("comment", "")).strip()[:1000]

    fb = UserFeedback.objects.create(
        session_id=session_id,
        user=request.user if request.user.is_authenticated else None,
        page_path=page_path,
        page_title=page_title,
        rating=rating,
        nickname=nickname,
        comment=comment,
    )

    event_type = "feedback_comment" if comment else ("feedback_like" if rating == "like" else "feedback_dislike")
    UserEvent.objects.create(
        session_id=session_id,
        user=request.user if request.user.is_authenticated else None,
        event_type=event_type,
        page_path=page_path,
        page_title=page_title,
        target=f"{'按讚' if rating == 'like' else '倒讚'}" + (f"（附意見：{comment[:30]}）" if comment else ""),
        metadata={"feedback_id": fb.pk, "rating": rating, "nickname": nickname},
    )

    likes = UserFeedback.objects.filter(rating="like").count()
    dislikes = UserFeedback.objects.filter(rating="dislike").count()
    return JsonResponse(
        {
            "ok": True,
            "id": fb.pk,
            "likes": likes,
            "dislikes": dislikes,
            "created_at": timezone.localtime(fb.created_at).strftime("%Y-%m-%d %H:%M:%S"),
        }
    )


def _build_summary_data():
    """彙整作業二規定的四大統計指標（供 JSON API 與視覺化儀表板共用）"""
    total_events = UserEvent.objects.count()
    total_sessions = UserEvent.objects.values("session_id").distinct().count()

    # 1. 各頁面操作次數（排除純 page_stay，保留互動與瀏覽操作）
    page_counts_map = OrderedDict()
    for row in UserEvent.objects.exclude(event_type="page_stay").values("page_path").annotate(cnt=Count("id")):
        grp = _normalize_page_group(row["page_path"])
        page_counts_map[grp] = page_counts_map.get(grp, 0) + row["cnt"]
    page_ops = sorted(
        [{"page": k, "count": v} for k, v in page_counts_map.items()],
        key=lambda x: x["count"],
        reverse=True,
    )

    # 2. 各功能使用次數
    label_map = dict(UserEvent.EVENT_CHOICES)
    feature_usage = [
        {
            "event_type": row["event_type"],
            "label": label_map.get(row["event_type"], row["event_type"]),
            "count": row["cnt"],
        }
        for row in UserEvent.objects.exclude(event_type__in=["page_view", "page_stay"])
        .values("event_type")
        .annotate(cnt=Count("id"))
        .order_by("-cnt")
    ]

    # 3. 各頁面平均前景停留時間（秒）
    stay_sum = {}
    stay_cnt = {}
    for row in UserEvent.objects.filter(event_type="page_stay", duration_ms__gt=0).values("page_path", "duration_ms"):
        grp = _normalize_page_group(row["page_path"])
        stay_sum[grp] = stay_sum.get(grp, 0) + row["duration_ms"]
        stay_cnt[grp] = stay_cnt.get(grp, 0) + 1
    page_dwell = sorted(
        [
            {
                "page": grp,
                "avg_seconds": round((stay_sum[grp] / stay_cnt[grp]) / 1000.0, 1),
                "samples": stay_cnt[grp],
            }
            for grp in stay_sum
        ],
        key=lambda x: x["avg_seconds"],
        reverse=True,
    )

    # 4. 使用者回饋統計
    likes = UserFeedback.objects.filter(rating="like").count()
    dislikes = UserFeedback.objects.filter(rating="dislike").count()
    comments_count = UserFeedback.objects.exclude(comment="").count()
    recent_feedbacks = [
        {
            "id": fb.pk,
            "rating": fb.rating,
            "rating_label": fb.get_rating_display(),
            "nickname": fb.nickname or (fb.user.username if fb.user else "匿名訪客"),
            "page_path": fb.page_path,
            "page_group": _normalize_page_group(fb.page_path),
            "comment": fb.comment,
            "created_at": timezone.localtime(fb.created_at).strftime("%Y-%m-%d %H:%M"),
        }
        for fb in UserFeedback.objects.select_related("user")[:30]
    ]

    recent_events = [
        {
            "id": ev.pk,
            "event_type": ev.get_event_type_display(),
            "page_path": ev.page_path,
            "target": ev.target or "-",
            "duration_sec": round(ev.duration_ms / 1000.0, 1) if ev.duration_ms else 0,
            "created_at": timezone.localtime(ev.created_at).strftime("%Y-%m-%d %H:%M:%S"),
        }
        for ev in UserEvent.objects.all()[:25]
    ]

    return {
        "total_events": total_events,
        "total_sessions": total_sessions,
        "feedback_stats": {
            "likes": likes,
            "dislikes": dislikes,
            "total": likes + dislikes,
            "comments_count": comments_count,
        },
        "page_ops": page_ops,
        "feature_usage": feature_usage,
        "page_dwell": page_dwell,
        "recent_feedbacks": recent_feedbacks,
        "recent_events": recent_events,
    }


@require_GET
def events_summary_api(request):
    """Week 11 驗證 API：從 Neon 讀回即時點擊、停留與回饋統計 JSON"""
    return JsonResponse(_build_summary_data(), json_dumps_params={"ensure_ascii": False})


@require_GET
def dashboard(request):
    """使用者行為統計與視覺化儀表板（直接對齊作業二第 7 頁四大指標）"""
    summary = _build_summary_data()
    return render(
        request,
        "analytics/dashboard.html",
        {
            "summary": summary,
            "summary_json": json.dumps(summary, ensure_ascii=False),
        },
    )


@require_GET
def export_events_csv(request):
    """匯出所有行為事件 CSV（供 Week 13 統計分析與繪圖使用）"""
    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    response["Content-Disposition"] = 'attachment; filename="taiwan_travel_events.csv"'
    writer = csv.writer(response)
    writer.writerow(["ID", "時間", "訪客ID", "會員", "事件類型", "頁面路徑", "頁面分類", "操作目標", "前景停留(秒)"])
    for ev in UserEvent.objects.select_related("user").all():
        writer.writerow([
            ev.pk,
            timezone.localtime(ev.created_at).strftime("%Y-%m-%d %H:%M:%S"),
            ev.session_id,
            ev.user.username if ev.user else "",
            ev.get_event_type_display(),
            ev.page_path,
            _normalize_page_group(ev.page_path),
            ev.target,
            round(ev.duration_ms / 1000.0, 2) if ev.duration_ms else 0,
        ])
    return response


@require_GET
def export_feedback_csv(request):
    """匯出所有使用者回饋 CSV"""
    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    response["Content-Disposition"] = 'attachment; filename="taiwan_travel_feedback.csv"'
    writer = csv.writer(response)
    writer.writerow(["ID", "時間", "填寫者", "所在頁面", "評價", "意見與建議"])
    for fb in UserFeedback.objects.select_related("user").all():
        writer.writerow([
            fb.pk,
            timezone.localtime(fb.created_at).strftime("%Y-%m-%d %H:%M:%S"),
            fb.nickname or (fb.user.username if fb.user else "匿名訪客"),
            fb.page_path,
            fb.get_rating_display(),
            fb.comment,
        ])
    return response
