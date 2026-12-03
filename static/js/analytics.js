/* Week 10/11：使用者行為追蹤（點擊、查詢、篩選、前景停留時間）與回饋表單 */
(function () {
  "use strict";

  const SESSION_KEY = "tw_travel_session_id";
  function getSessionId() {
    let sid = localStorage.getItem(SESSION_KEY);
    if (!sid) {
      sid = "s_" + Date.now().toString(36) + "_" + Math.random().toString(36).slice(2, 10);
      localStorage.setItem(SESSION_KEY, sid);
    }
    return sid;
  }

  const SESSION_ID = getSessionId();
  const PAGE_PATH = window.location.pathname || "/";
  const PAGE_TITLE = document.title || PAGE_PATH;

  function sendEvent(eventType, target, extraMetadata, durationMs, useBeacon) {
    const payload = JSON.stringify({
      session_id: SESSION_ID,
      event_type: eventType,
      page_path: PAGE_PATH,
      page_title: PAGE_TITLE,
      target: (target || "").slice(0, 200),
      duration_ms: durationMs || 0,
      metadata: extraMetadata || {},
    });

    if (useBeacon && navigator.sendBeacon) {
      try {
        const blob = new Blob([payload], { type: "application/json" });
        if (navigator.sendBeacon("/api/events/", blob)) return;
      } catch (e) {}
    }

    fetch("/api/events/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: payload,
      keepalive: Boolean(useBeacon),
    }).catch(function () {});
  }

  // 1. 進入頁面事件
  sendEvent("page_view", PAGE_TITLE, { query: window.location.search || "" }, 0, false);

  // 2. 頁面前景停留時間（Page Visibility API：只在視窗前景可見時累計）
  let visibleStart = document.visibilityState === "visible" ? Date.now() : null;
  let accumulatedMs = 0;

  function flushDwellTime() {
    if (visibleStart !== null) {
      accumulatedMs += Date.now() - visibleStart;
      visibleStart = null;
    }
    if (accumulatedMs >= 500) {
      const msToSend = accumulatedMs;
      accumulatedMs = 0;
      sendEvent("page_stay", "頁面前景停留", { seconds: +(msToSend / 1000).toFixed(1) }, msToSend, true);
    }
  }

  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "hidden") {
      flushDwellTime();
    } else if (document.visibilityState === "visible") {
      visibleStart = Date.now();
    }
  });
  window.addEventListener("pagehide", flushDwellTime);

  // 3. 自動偵測主要操作（大字模式、篩選、查詢、詳情分頁、收藏、卡片點擊）
  document.addEventListener("click", function (e) {
    const el = e.target.closest("a, button");
    if (!el) return;
    if (el.closest("#fb-widget")) return; // 回饋元件由專屬邏輯記錄

    const text = (el.textContent || "").replace(/\s+/g, " ").trim().slice(0, 60);
    const href = el.getAttribute("href") || "";

    if (el.id === "btn-big-font" || el.hasAttribute("data-big-font") || text.includes("大字模式")) {
      sendEvent("toggle_big_font", text || "切換大字模式", {}, 0, false);
      return;
    }
    if (el.closest(".tabs")) {
      sendEvent("tab_switch", "切換分頁：" + text, { href: href }, 0, true);
      return;
    }
    if (el.closest(".flow-card")) {
      sendEvent("click", "情境入口：" + text, { href: href }, 0, true);
      return;
    }
    if (el.closest(".card")) {
      const cardTitle = el.closest(".card").querySelector("h3");
      const name = cardTitle ? cardTitle.textContent.trim() : text;
      sendEvent("click", "查看景點：" + name, { href: href }, 0, true);
      return;
    }
    if (href.startsWith("http")) {
      sendEvent("click", "外部官方連結：" + text, { href: href }, 0, true);
      return;
    }
    if (el.closest("header, nav")) {
      sendEvent("click", "導覽列：" + text, { href: href }, 0, true);
    }
  });

  document.addEventListener("change", function (e) {
    const el = e.target;
    if (!el || !el.matches("select, input[type='checkbox'], input[type='radio']")) return;
    if (el.closest("#fb-widget")) return;
    const label = el.name || el.id || "篩選欄位";
    const val = el.type === "checkbox" ? String(el.checked) : el.value;
    sendEvent("filter", "切換篩選：" + label, { field: label, value: val }, 0, false);
  });

  document.addEventListener("submit", function (e) {
    const form = e.target;
    if (!form || form.id === "fb-form") return;
    const action = form.getAttribute("action") || "";
    if (action.includes("favorite")) {
      sendEvent("favorite_toggle", "行程收藏／備註更新", { action: action }, 0, true);
    } else if (action.includes("/spots") || form.classList.contains("quick-search")) {
      const fd = new FormData(form);
      const params = {};
      fd.forEach(function (v, k) { if (v) params[k] = v; });
      sendEvent("search", "送出景點查詢", params, 0, true);
    }
  });

  // 4. 使用者回饋懸浮元件邏輯（按讚、倒讚、意見表單）
  document.addEventListener("DOMContentLoaded", function () {
    const fab = document.getElementById("fb-fab");
    const panel = document.getElementById("fb-panel");
    const closeBtn = document.getElementById("fb-close");
    const likeBtn = document.getElementById("fb-btn-like");
    const dislikeBtn = document.getElementById("fb-btn-dislike");
    const likeCountEl = document.getElementById("fb-like-count");
    const dislikeCountEl = document.getElementById("fb-dislike-count");
    const form = document.getElementById("fb-form");
    const statusEl = document.getElementById("fb-status");

    if (!fab || !panel) return;

    let selectedRating = "like";

    function loadCounts() {
      fetch("/api/events/summary/")
        .then(function (r) { return r.json(); })
        .then(function (d) {
          if (d && d.feedback_stats) {
            likeCountEl.textContent = d.feedback_stats.likes;
            dislikeCountEl.textContent = d.feedback_stats.dislikes;
          }
        })
        .catch(function () {});
    }
    loadCounts();

    function setActiveVote(rating) {
      selectedRating = rating;
      likeBtn.classList.toggle("is-active", rating === "like");
      dislikeBtn.classList.toggle("is-active", rating === "dislike");
    }
    setActiveVote("like");

    function showStatus(msg, isError) {
      statusEl.hidden = false;
      statusEl.textContent = msg;
      statusEl.className = "fb-status " + (isError ? "fb-status-err" : "fb-status-ok");
    }

    function postFeedback(rating, nickname, comment, quickVote) {
      fetch("/api/feedback/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          session_id: SESSION_ID,
          page_path: PAGE_PATH,
          page_title: PAGE_TITLE,
          rating: rating,
          nickname: nickname || "",
          comment: comment || "",
        }),
      })
        .then(function (r) { return r.json(); })
        .then(function (res) {
          if (res.ok) {
            likeCountEl.textContent = res.likes;
            dislikeCountEl.textContent = res.dislikes;
            if (quickVote) {
              showStatus("已記錄你的「" + (rating === "like" ? "按讚 👍" : "倒讚 👎") + "」（#" + res.id + "），歡迎下方補充具體建議！", false);
            } else {
              showStatus("感謝回饋！已存入雲端資料庫（紀錄 #" + res.id + "，時間 " + res.created_at + "）。", false);
              document.getElementById("fb-comment").value = "";
            }
          } else {
            showStatus("送出失敗：" + (res.error || "請稍後再試"), true);
          }
        })
        .catch(function () {
          showStatus("網路連線異常，請稍後再試。", true);
        });
    }

    fab.addEventListener("click", function () {
      const opening = panel.hidden;
      panel.hidden = !opening;
      fab.setAttribute("aria-expanded", String(opening));
      if (opening) loadCounts();
    });

    closeBtn.addEventListener("click", function () {
      panel.hidden = true;
      fab.setAttribute("aria-expanded", "false");
    });

    likeBtn.addEventListener("click", function () {
      setActiveVote("like");
      postFeedback("like", document.getElementById("fb-nickname").value.trim(), "", true);
    });

    dislikeBtn.addEventListener("click", function () {
      setActiveVote("dislike");
      postFeedback("dislike", document.getElementById("fb-nickname").value.trim(), "", true);
    });

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      const nickname = document.getElementById("fb-nickname").value.trim();
      const comment = document.getElementById("fb-comment").value.trim();
      if (!comment) {
        showStatus("請輸入具體使用心得或改善建議再送出喔！", true);
        return;
      }
      postFeedback(selectedRating, nickname, comment, false);
    });
  });
})();
