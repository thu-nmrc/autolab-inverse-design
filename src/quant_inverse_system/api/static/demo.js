/* AutoLab editorial product showcase (/demo).
 * Hydrates live real-lab benchmark cases from /workspace/cases and links directly into /workspace?case=<id>.
 */
(function () {
  "use strict";

  var state = {
    cases: [],
    activeId: "crossed_barrel",
    sessionsCount: 0,
  };

  function $(id) { return document.getElementById(id); }

  function h(tag, attrs) {
    var el = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      var v = attrs[k];
      if (v === null || v === undefined || v === false) return;
      if (k === "class") el.setAttribute("class", v);
      else if (k === "text") el.textContent = v;
      else if (k.indexOf("on") === 0 && typeof v === "function") el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v === true ? "" : String(v));
    });
    for (var i = 2; i < arguments.length; i++) {
      var kid = arguments[i];
      if (kid === null || kid === undefined || kid === false) continue;
      if (Array.isArray(kid)) {
        kid.forEach(function (sub) {
          if (sub) el.appendChild(typeof sub === "string" ? document.createTextNode(sub) : sub);
        });
      } else {
        el.appendChild(typeof kid === "string" || typeof kid === "number" ? document.createTextNode(String(kid)) : kid);
      }
    }
    return el;
  }

  function fmt(v, d) {
    if (v === null || v === undefined || isNaN(v)) return "—";
    return Number(v).toFixed(d === undefined ? 1 : d);
  }

  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }

  function renderHeroBars() {
    var holder = $("heroCaseBars");
    if (!holder) return;
    holder.textContent = "";
    state.cases.forEach(function (c) {
      var ref = c.benchmark_reference || {};
      var autoPct = (ref.autolab_hit_rate || 0) * 100;
      var randPct = (ref.random_hit_rate || 0) * 100;
      var unitS = c.unit ? " " + c.unit : "";
      var row = h("div", {
        class: "hbar",
        role: "button",
        tabindex: "0",
        onclick: function () {
          state.activeId = c.case_id;
          renderEvidence();
          var target = $("evidence");
          if (target) target.scrollIntoView({ behavior: "smooth" });
        },
        onkeydown: function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); row.click(); } },
      },
        h("div", { class: "hbar-top" },
          h("span", { class: "hbar-name", text: c.short_name }),
          h("span", { class: "hbar-spec", text: fmt(c.target_y, c.y_digits) + " ± " + fmt(c.tolerance, c.y_digits) + unitS })),
        h("div", { class: "hbar-track" },
          h("div", { class: "hbar-auto", style: "width:" + clamp(autoPct, 0, 100) + "%" }),
          h("div", { class: "hbar-rand", style: "left:" + clamp(randPct, 0, 100) + "%", title: "随机盲试 " + fmt(randPct, 1) + "%" })),
        h("div", { class: "hbar-nums" },
          h("strong", { text: "AutoLab " + fmt(autoPct, 1) + "%" }),
          h("span", { text: "随机 " + fmt(randPct, 1) + "% · " + c.pool_size + " 独立实测" })));
      holder.appendChild(row);
    });
  }

  function renderEvidence() {
    var tabs = $("evidenceTabs");
    if (!tabs) return;
    tabs.textContent = "";
    var active = state.cases.filter(function (c) { return c.case_id === state.activeId; })[0] || state.cases[0];
    if (!active) return;
    state.activeId = active.case_id;

    state.cases.forEach(function (c) {
      var ref = c.benchmark_reference || {};
      var autoPct = fmt((ref.autolab_hit_rate || 0) * 100, 1);
      var randPct = fmt((ref.random_hit_rate || 0) * 100, 1);
      tabs.appendChild(h("button", {
        class: "case-tab",
        type: "button",
        role: "tab",
        "aria-selected": String(c.case_id === active.case_id),
        onclick: function () { state.activeId = c.case_id; renderEvidence(); },
      },
        h("div", { class: "case-tab-top" },
          h("span", { class: "case-tab-name", text: c.short_name }),
          h("span", { class: "case-tab-badge", text: c.badge })),
        h("div", { class: "case-tab-sub" },
          c.dimension + " 维 · ",
          h("strong", { text: "AutoLab " + autoPct + "%" }),
          " vs 随机 " + randPct + "%")));
    });

    var u = active.unit ? " " + active.unit : "";
    $("evBadge").textContent = "真实实测 · " + active.badge;
    $("evDomain").textContent = active.domain || "";
    $("evTitle").textContent = active.title || active.task_name;
    $("evTarget").textContent = "目标规格：" + (active.y_label || "y") + " = " + fmt(active.target_y, active.y_digits) + " ± " + fmt(active.tolerance, active.y_digits) + u;
    $("evMeaning").textContent = active.meaning || active.dataset_source;

    var meta = $("evMeta");
    meta.textContent = "";
    meta.appendChild(h("span", { text: active.dimension + " 个可调参数" }));
    meta.appendChild(h("span", { text: active.pool_size + " 组去重独立实测" }));
    meta.appendChild(h("span", { text: "达标稀缺度 " + active.pool_targets_in_tolerance + " / " + active.pool_size + " (" + fmt(active.hit_ratio_pct, 1) + "%)" }));

    $("evRunLink").href = "/workspace?case=" + encodeURIComponent(active.case_id);
    if (active.dataset_url) { $("evDataLink").href = active.dataset_url; $("evDataLink").hidden = false; }
    else $("evDataLink").hidden = true;
    if (active.paper_doi_url) { $("evPaperLink").href = active.paper_doi_url; $("evPaperLink").hidden = false; }
    else $("evPaperLink").hidden = true;

    var ladder = $("evLadder");
    ladder.textContent = "";
    (active.benchmark_ladder || []).forEach(function (row) {
      ladder.appendChild(h("div", { class: "lrow" + (row.highlight ? " hi" : "") },
        h("span", { class: "lrow-lbl", title: row.label, text: row.label }),
        h("div", { class: "lrow-track" },
          h("div", { class: "lrow-fill", style: "width:" + clamp(row.hit_r6 || 0, 0, 100) + "%" })),
        h("span", { class: "lrow-pct", text: fmt(row.hit_r6, 1) + "%" }),
        h("span", { class: "lrow-err", text: "误差 " + fmt(row.med_err, active.y_digits) + u })));
    });
  }

  function wireNavHighlight() {
    var links = Array.prototype.slice.call(document.querySelectorAll(".topnav a"));
    var sections = links.map(function (a) { return document.querySelector(a.getAttribute("href")); }).filter(Boolean);
    if (!sections.length) return;
    function onScroll() {
      var y = window.scrollY + 120;
      var activeId = sections[0].id;
      sections.forEach(function (sec) { if (sec.offsetTop <= y) activeId = sec.id; });
      links.forEach(function (a) { a.classList.toggle("active", a.getAttribute("href") === "#" + activeId); });
    }
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  function init() {
    wireNavHighlight();
    Promise.all([
      fetch("/workspace/cases").then(function (r) { return r.json(); }),
      fetch("/workspace/sessions").then(function (r) { return r.json(); }).catch(function () { return { sessions: [] }; }),
    ]).then(function (res) {
      var casesData = res[0] || {};
      var sessData = res[1] || {};
      state.cases = casesData.cases || [];
      if (casesData.featured_case_id) state.activeId = casesData.featured_case_id;
      var liveSessions = (sessData.sessions || []).filter(function (s) { return !s.archived; }).length;
      var totalPool = state.cases.reduce(function (acc, c) { return acc + (c.pool_size || 0); }, 0);
      $("heroLiveSummary").textContent = state.cases.length + " 个真实案例 · 共 " + totalPool + " 组去重实测 · 本地 " + liveSessions + " 个活跃会话";
      $("finalStats").textContent = state.cases.length + " 个真实数据集（共 " + totalPool + " 组独立实测）已就绪，选定案例即可在浏览器里逐轮回放。";
      renderHeroBars();
      renderEvidence();
    }).catch(function () {
      $("heroLiveSummary").textContent = "本地服务连接中…";
    });
  }

  init();
})();
