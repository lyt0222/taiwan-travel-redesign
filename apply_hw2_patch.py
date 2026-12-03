"""
一鍵套用作業二（Week 10/11）更新腳本
請將本資料夾內的 analytics/、static/、apply_hw2_patch.py 複製到 taiwan-travel-redesign 專案根目錄（與 manage.py 同層），
然後執行：python apply_hw2_patch.py
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent


def patch_settings():
    p = ROOT / "config" / "settings.py"
    if not p.exists():
        print("[略過] 找不到 config/settings.py")
        return
    txt = p.read_text(encoding="utf-8")
    if '"analytics"' in txt or "'analytics'" in txt:
        print("[OK] config/settings.py 已包含 analytics")
        return
    if '"accounts",' in txt:
        txt = txt.replace('"accounts",', '"accounts",\n    "analytics",', 1)
    elif '"spots",' in txt:
        txt = txt.replace('"spots",', '"spots",\n    "analytics",', 1)
    else:
        print("[警告] 請手動在 config/settings.py 的 INSTALLED_APPS 加入 \"analytics\",")
        return
    p.write_text(txt, encoding="utf-8")
    print("[已更新] config/settings.py：已加入 analytics")


def patch_urls():
    p = ROOT / "config" / "urls.py"
    if not p.exists():
        print("[略過] 找不到 config/urls.py")
        return
    txt = p.read_text(encoding="utf-8")
    if 'analytics.urls' in txt:
        print("[OK] config/urls.py 已掛載 analytics.urls")
        return
    target = 'path("", include("spots.urls")),'
    if target in txt:
        txt = txt.replace(target, 'path("", include("analytics.urls")),\n    ' + target, 1)
    else:
        txt = txt.replace("urlpatterns = [", 'urlpatterns = [\n    path("", include("analytics.urls")),', 1)
    p.write_text(txt, encoding="utf-8")
    print("[已更新] config/urls.py：已掛載 analytics.urls")


def patch_base_html():
    p = ROOT / "templates" / "base.html"
    if not p.exists():
        print("[略過] 找不到 templates/base.html")
        return
    txt = p.read_text(encoding="utf-8")
    changed = False

    if "css/analytics.css" not in txt and "</head>" in txt:
        txt = txt.replace("</head>", '  <link rel="stylesheet" href="{% static \'css/analytics.css\' %}">\n</head>', 1)
        changed = True

    if "_feedback_widget.html" not in txt and "</body>" in txt:
        snippet = (
            '  {% include "analytics/_feedback_widget.html" %}\n'
            '  <script src="{% static \'js/analytics.js\' %}" defer></script>\n'
            "</body>"
        )
        txt = txt.replace("</body>", snippet, 1)
        changed = True

    if changed:
        p.write_text(txt, encoding="utf-8")
        print("[已更新] templates/base.html：已載入回饋浮動視窗、行為追蹤 JS 與樣式")
    else:
        print("[OK] templates/base.html 已包含作業二元件")


if __name__ == "__main__":
    if not (ROOT / "manage.py").exists():
        print("請把 apply_hw2_patch.py 放在與 manage.py 同一層目錄再執行！")
        sys.exit(1)
    patch_settings()
    patch_urls()
    patch_base_html()
    print("\n套用完成！接下來請執行：")
    print("  git add .")
    print('  git commit -m "Add Week 10-11 user feedback and behavior analytics"')
    print("  git push")
