// SPDX-License-Identifier: GPL-3.0-or-later
/**
 * Rendu DOM, positionnement et interactions des cartes d'alerte CareBreak.
 */
class CareBreakUI {
  constructor(guard) {
    this.guard = guard;
    this.customStackPos = null;
    this.eyesTimerId = null;
  }

  getAlertSvg(type) {
    return typeof window !== "undefined" && window.buildCareBreakSvg
      ? window.buildCareBreakSvg(type)
      : "";
  }

  applyStackPosition(stack) {
    if (!stack || stack.querySelector?.(".gmc-break-fullscreen")) return;
    if (!this.customStackPos) {
      stack.style.top = "68px";
      stack.style.right = "20px";
      stack.style.left = "auto";
      return;
    }
    const maxW = typeof window !== "undefined" ? window.innerWidth : 1280;
    const maxH = typeof window !== "undefined" ? window.innerHeight : 800;
    const maxLeft = Math.max(8, maxW - (stack.offsetWidth || 520) - 8);
    const maxTop = Math.max(8, maxH - (stack.offsetHeight || 160) - 8);
    const clampedX = Math.min(Math.max(8, this.customStackPos.x), maxLeft);
    const clampedY = Math.min(Math.max(8, this.customStackPos.y), maxTop);
    stack.style.left = `${clampedX}px`;
    stack.style.top = `${clampedY}px`;
    stack.style.right = "auto";
  }

  setStackPosition(pos) {
    this.customStackPos = pos && typeof pos.x === "number" ? pos : null;
    if (typeof document !== "undefined") {
      const stack = document.querySelector(".gmc-break-stack");
      if (stack) this.applyStackPosition(stack);
    }
  }
  makeStackDraggable(stack) {
    if (stack.__gmcDragBound || typeof window === "undefined") return;
    stack.__gmcDragBound = true;
    stack.addEventListener("pointerdown", (e) => {
      const blocked = e.button !== 0 || e.target?.closest?.("button");
      if (blocked || stack.querySelector(".gmc-break-fullscreen")) return;
      const rect = stack.getBoundingClientRect();
      const offsetX = e.clientX - rect.left;
      const offsetY = e.clientY - rect.top;
      stack.classList.add("gmc-dragging");
      const onMove = (ev) => {
        this.customStackPos = { x: ev.clientX - offsetX, y: ev.clientY - offsetY };
        this.applyStackPosition(stack);
      };
      const onUp = () => {
        stack.classList.remove("gmc-dragging");
        window.removeEventListener("pointermove", onMove);
        window.removeEventListener("pointerup", onUp);
        if (this.customStackPos && typeof chrome !== "undefined" && chrome.storage?.local) {
          chrome.storage.local.set({ careBreakStackPos: this.customStackPos });
        }
      };
      window.addEventListener("pointermove", onMove);
      window.addEventListener("pointerup", onUp);
    });
  }

  getHostRoot() {
    if (typeof document === "undefined") return null;
    return document.fullscreenElement || document.body || null;
  }

  getContainer() {
    const host = this.getHostRoot();
    if (!host) return null;
    let stack = document.querySelector(".gmc-break-stack");
    if (!stack) {
      stack = document.createElement("div");
      stack.className = "gmc-break-stack";
      stack.setAttribute?.("aria-live", "polite");
      host.appendChild(stack);
    } else if (stack.parentNode !== host) {
      host.appendChild(stack);
    }
    this.makeStackDraggable(stack);
    this.applyStackPosition(stack);
    return stack;
  }
  applyMealBannerGradient(banner, mealType) {
    const p = this.guard.getMealProgress(mealType);
    const h1 = Math.round(28 - p * 20);
    const h2 = Math.round(20 - p * 18);
    const l1 = Math.round(16 + p * 20);
    const l2 = Math.round(30 + p * 20);
    banner.style.background = `linear-gradient(135deg, hsl(${h1}, 85%, ${l1}%), hsl(${h2}, 90%, ${l2}%))`;
    banner.style.backgroundClip = "padding-box";
    banner.style.borderColor = `hsl(${Math.round(34 - p * 24)}, 96%, 62%)`;
  }

  applyNightEscalation(banner, iconEl, msg, resetBtn, count) {
    const p = this.guard.getNightProgress(count);
    const iconSize = Math.round(56 + p * 60);
    banner.classList.add("gmc-break-night");
    banner.style.width = `calc(${Math.round(520 * (1 - p))}px + ${Math.round(p * 100)}vw)`;
    banner.style.maxWidth = "100vw";
    banner.style.minHeight = `${Math.round(p * 100)}vh`;
    banner.style.maxHeight = "100vh";
    banner.style.borderRadius = `${Math.round(16 * (1 - p))}px`;
    iconEl.style.width = `${iconSize}px`;
    iconEl.style.height = `${iconSize}px`;
    msg.style.fontSize = `${Math.round(17 + p * 20)}px`;
    resetBtn.style.fontSize = `${Math.round(15 + p * 6)}px`;
    resetBtn.style.padding = `${Math.round(10 + p * 6)}px ${Math.round(18 + p * 12)}px`;
    if (p >= 1) {
      banner.classList.add("gmc-break-fullscreen");
      banner.setAttribute?.("role", "alertdialog");
      banner.setAttribute?.("aria-modal", "true");
    }
  }

  startEyesCountdown(banner, timerBtn) {
    if (this.eyesTimerId) clearInterval(this.eyesTimerId);
    let remaining = 20;
    const fmt = (sec) => this.guard.t("timerRunning20s", sec, `⏳ Regarde au loin (${sec} s)...`);
    timerBtn.disabled = true;
    timerBtn.textContent = fmt(remaining);
    this.eyesTimerId = setInterval(() => {
      remaining -= 1;
      if (remaining <= 0) {
        clearInterval(this.eyesTimerId);
        this.eyesTimerId = null;
        banner.remove();
        this.guard.onAcknowledge("eyes");
      } else {
        timerBtn.textContent = fmt(remaining);
      }
    }, 1000);
  }
  getAckLabel(type) {
    const g = this.guard;
    const delay = g.formatDuration(type === "night" ? g.getNightRepeatMinutes() : 10);
    const fmt = (k, d, txt) => g.t(k, d, txt + (d ? ` (${d})` : ""));
    const labels = {
      night: fmt("ackNight", delay, "😴 J'y vais"),
      lunch: fmt("ackLunch", null, "🍽️ J'ai mangé"),
      dinner: fmt("ackDinner", null, "🍲 J'ai dîné"),
      winddown: fmt("ackWindDown", null, "🌇 Bonne soirée"),
      drink: fmt("ackDrink", g.formatDuration(g.settings.drinkMinutes), "💧 C'est fait"),
      move: fmt("ackMove", g.formatDuration(g.settings.moveMinutes), "✅ Je me suis levé"),
      posture: fmt("ackPosture", g.formatDuration(g.settings.postureMinutes), "🪑 Posture corrigée"),
      eyes: fmt("ackEyes", g.formatDuration(g.settings.eyesMinutes), "👀 C'est fait")
    };
    return labels[type] || "✅ OK";
  }

  buildBannerBody(alertObj) {
    const bodyRow = document.createElement("div");
    bodyRow.className = "gmc-break-body";
    const iconEl = document.createElement("div");
    iconEl.className = "gmc-break-icon";
    iconEl.setAttribute?.("aria-hidden", "true");
    iconEl.innerHTML = this.getAlertSvg(alertObj.type);
    const msg = document.createElement("div");
    msg.className = "gmc-break-msg";
    msg.textContent = alertObj.message;
    bodyRow.append(iconEl, msg);
    return { bodyRow, iconEl, msg };
  }

  buildBannerActions(alertObj, banner) {
    const actions = document.createElement("div");
    actions.className = "gmc-break-actions";
    if (alertObj.type === "eyes") {
      const timerBtn = document.createElement("button");
      timerBtn.type = "button";
      timerBtn.className = "gmc-break-btn-timer";
      timerBtn.textContent = this.guard.t("timerStart20s", null, "⏱️ Lancer 20 s");
      timerBtn.addEventListener("click", () => this.startEyesCountdown(banner, timerBtn));
      actions.append(timerBtn);
    }
    const resetBtn = document.createElement("button");
    resetBtn.type = "button";
    resetBtn.className = "gmc-break-btn-reset";
    resetBtn.textContent = this.getAckLabel(alertObj.type);
    resetBtn.addEventListener("click", () => {
      if (alertObj.type === "eyes" && this.eyesTimerId) {
        clearInterval(this.eyesTimerId);
        this.eyesTimerId = null;
      }
      banner.remove();
      this.guard.onAcknowledge(alertObj.type);
    });
    actions.append(resetBtn);
    return { actions, resetBtn };
  }

  renderBanner(alertObj) {
    const container = this.getContainer();
    if (!container) return;
    const sel = `.gmc-break-banner[data-gmc-break-type="${alertObj.type}"]`;
    const existing = document.querySelector(sel);
    if (existing) {
      if (alertObj.type === "lunch" || alertObj.type === "dinner") {
        this.applyMealBannerGradient(existing, alertObj.type);
      }
      return;
    }
    const banner = document.createElement("div");
    banner.className = "gmc-break-banner";
    banner.dataset.gmcBreakType = alertObj.type;
    banner.setAttribute?.("role", "status");
    banner.setAttribute?.("aria-live", alertObj.type === "night" ? "assertive" : "polite");
    banner.title = this.guard.t("dragCardTitle", null, "Glisser la carte pour la déplacer");
    const { bodyRow, iconEl, msg } = this.buildBannerBody(alertObj);
    const { actions, resetBtn } = this.buildBannerActions(alertObj, banner);
    if (alertObj.type === "lunch" || alertObj.type === "dinner") {
      this.applyMealBannerGradient(banner, alertObj.type);
    }
    if (alertObj.type === "night") {
      const nextCount = (this.guard.state.nightAlertCount || 0) + 1;
      this.applyNightEscalation(banner, iconEl, msg, resetBtn, nextCount);
      this.guard.onNightShown();
    }
    banner.append(bodyRow, actions);
    container.appendChild(banner);
    this.applyStackPosition(container);
  }

  syncDom() {
    if (typeof document === "undefined" || !document.querySelectorAll) return;
    const alerts = this.guard.getActiveAlerts();
    const activeTypes = new Set(alerts.map((a) => a.type));
    document.querySelectorAll(".gmc-break-banner").forEach((el) => {
      const t = el.dataset?.gmcBreakType;
      if (t && !activeTypes.has(t)) el.remove();
    });
    alerts.forEach((a) => this.renderBanner(a));
  }
}
window.CareBreakUI = CareBreakUI;
