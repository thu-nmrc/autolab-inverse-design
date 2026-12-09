/* AutoLab two-pane workspace (light scientific UI).
 * Left: battery-formulation closed loop (data -> models -> candidates -> simulated backfill), replayable by round.
 * Right: streaming chat with local `agy acp`, auto-attaching the selected round / candidate.
 */
(function () {
  "use strict";

  var STAGES = [
    { id: "data", no: "01", title: "数据输入" },
    { id: "models", no: "02", title: "模型比较" },
    { id: "candidates", no: "03", title: "候选筛选" },
    { id: "backfill", no: "04", title: "实测回填" },
  ];
  var NS = "http://www.w3.org/2000/svg";
  var ROUND_COLORS = ["#64748b", "#2563eb", "#059669", "#7c3aed", "#d97706", "#db2777", "#0891b2", "#4f46e5", "#65a30d"];
  var VAR_META = {
    temperature: { label: "温度", unit: "°C", digits: 1 },
    mix_ratio: { label: "配比", unit: "", digits: 2 },
    curing_time: { label: "固化", unit: "h", digits: 2 },
    Cement: { label: "水泥", unit: " kg/m³", digits: 1 },
    "Blast Furnace Slag": { label: "矿渣", unit: " kg/m³", digits: 1 },
    "Fly Ash": { label: "粉煤灰", unit: " kg/m³", digits: 1 },
    Water: { label: "水", unit: " kg/m³", digits: 1 },
    Superplasticizer: { label: "减水剂", unit: " kg/m³", digits: 1 },
    "Coarse Aggregate": { label: "粗骨料", unit: " kg/m³", digits: 1 },
    "Fine Aggregate": { label: "细骨料", unit: " kg/m³", digits: 1 },
  };
  var ROLE_LABELS = { explore: "探索", exploit: "利用", balanced: "均衡" };

  var state = {
    cases: [],
    sessions: [],
    featuredCaseId: "crossed_barrel",
    activeCaseId: "crossed_barrel",
    taskId: null,
    trace: null,
    round: null,
    stage: "candidates",
    candidateId: null,
    modelName: null,
    showAllModels: false,
    showTraceJson: false,
    draft: null,
    busy: false,
    playing: false,
    playTimer: null,
    notice: null,
    traceInfo: null,
    chat: { id: newChatId(), messages: [], streaming: false, controller: null, context: "", ready: "unknown" },
  };

  /* ------------------------------------------------------------------ utils */
  function newChatId() { return "chat-" + Math.random().toString(36).slice(2, 10); }
  function $(id) { return document.getElementById(id); }
  function h(tag, attrs) {
    var el = document.createElement(tag);
    applyAttrs(el, attrs);
    appendKids(el, Array.prototype.slice.call(arguments, 2));
    return el;
  }
  function s(tag, attrs) {
    var el = document.createElementNS(NS, tag);
    applyAttrs(el, attrs);
    appendKids(el, Array.prototype.slice.call(arguments, 2));
    return el;
  }
  function applyAttrs(el, attrs) {
    Object.keys(attrs || {}).forEach(function (k) {
      var v = attrs[k];
      if (v === null || v === undefined || v === false) return;
      if (k === "class") el.setAttribute("class", v);
      else if (k.indexOf("on") === 0 && typeof v === "function") el.addEventListener(k.slice(2), v);
      else if (k === "text") el.textContent = v;
      else el.setAttribute(k, v === true ? "" : v);
    });
  }
  function appendKids(el, kids) {
    kids.forEach(function (kid) {
      if (kid === null || kid === undefined || kid === false) return;
      if (Array.isArray(kid)) appendKids(el, kid);
      else if (typeof kid === "string" || typeof kid === "number") el.appendChild(document.createTextNode(String(kid)));
      else el.appendChild(kid);
    });
  }
  function fmt(v, d) {
    if (v === null || v === undefined || isNaN(v)) return "—";
    return Number(v).toFixed(d === undefined ? 2 : d);
  }
  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function color(round) { return ROUND_COLORS[round % ROUND_COLORS.length]; }
  function shortId(id) { return id ? id.replace(/^proposal-/, "").slice(0, 8) : "—"; }
  function varInfo(name) {
    var dynamic = state.trace && state.trace.var_meta && state.trace.var_meta[name];
    return dynamic || VAR_META[name] || { label: name, unit: "", digits: 2 };
  }
  function yDigits() { return (state.trace && state.trace.y_digits !== undefined && state.trace.y_digits !== null) ? state.trace.y_digits : 2; }
  function unitText() { return (state.trace && state.trace.unit) ? state.trace.unit : ""; }
  function unitSuffix() { var u = unitText(); return u ? " " + u : ""; }
  function roleLabel(role) { return ROLE_LABELS[role] || role || "—"; }

  /* floating tooltip */
  function showTip(ev, title, lines) {
    var tip = $("chartTip");
    tip.textContent = "";
    tip.appendChild(h("b", { text: title }));
    (lines || []).forEach(function (line) { tip.appendChild(h("div", { class: "tip-sub", text: line })); });
    tip.hidden = false;
    moveTip(ev);
  }
  function moveTip(ev) {
    var tip = $("chartTip");
    if (tip.hidden) return;
    var x = ev.clientX + 14, y = ev.clientY + 14;
    if (x + 240 > window.innerWidth) x = ev.clientX - 230;
    if (y + 110 > window.innerHeight) y = ev.clientY - 90;
    tip.style.left = Math.max(8, x) + "px";
    tip.style.top = Math.max(8, y) + "px";
  }
  function hideTip() { $("chartTip").hidden = true; }
  function tipHandlers(title, lines) {
    return {
      onmouseenter: function (e) { showTip(e, title, lines); },
      onmousemove: moveTip,
      onmouseleave: hideTip,
    };
  }

  function api(path, opts) {
    opts = opts || {};
    var init = { method: opts.method || "GET", headers: {} };
    if (opts.body !== undefined) {
      init.headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(opts.body);
    }
    return fetch(path, init).then(function (res) {
      return res.text().then(function (text) {
        var data = null;
        try { data = text ? JSON.parse(text) : null; } catch (e) { data = null; }
        if (!res.ok) {
          var detail = data && data.detail ? (typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail)) : text;
          throw new Error(detail || ("HTTP " + res.status));
        }
        return data;
      });
    });
  }

  /* ----------------------------------------------------------- derived data */
  function rounds() { return (state.trace && state.trace.rounds) || []; }
  function curRound() { return rounds().filter(function (r) { return r.iteration_index === state.round; })[0] || null; }
  function latestRound() { var r = rounds(); return r.length ? r[r.length - 1] : null; }
  function roundOf(idx) { return rounds().filter(function (r) { return r.iteration_index === idx; })[0] || null; }
  function curCandidate() {
    var r = curRound();
    if (!r) return null;
    return r.candidates.filter(function (c) { return c.proposal_id === state.candidateId; })[0] || null;
  }
  function trainingRows(roundIndex) {
    var rows = [];
    rounds().forEach(function (r) {
      if (r.iteration_index >= roundIndex) return;
      r.candidates.forEach(function (c) { if (c.y_real !== null) rows.push({ round: r.iteration_index, c: c }); });
    });
    return rows;
  }

  /* ---------------------------------------------------------------- loading */
  function setNotice(kind, content) {
    state.notice = content ? { kind: kind, content: content } : null;
    renderNotice();
  }
  function renderNotice() {
    var el = $("notice");
    el.textContent = "";
    if (!state.notice) { el.hidden = true; return; }
    el.hidden = false;
    el.setAttribute("data-kind", state.notice.kind);
    appendKids(el, [state.notice.content]);
  }

  function loadCases() {
    return api("/workspace/cases").then(function (data) {
      state.cases = data.cases || [];
      if (data.featured_case_id) state.featuredCaseId = data.featured_case_id;
      if (!state.activeCaseId) state.activeCaseId = state.featuredCaseId;
      renderCaseSwitcher();
      return state.cases;
    }).catch(function () { return []; });
  }

  function renderCaseSwitcher() {
    var nav = $("caseSwitcher");
    if (!nav) return;
    nav.textContent = "";
    var activeCid = (state.trace && state.trace.case_id) || state.activeCaseId;
    state.cases.forEach(function (c) {
      var pressed = c.case_id === activeCid;
      var autoPct = c.benchmark_reference ? fmt(100 * c.benchmark_reference.autolab_hit_rate, 0) : "—";
      var randPct = c.benchmark_reference ? fmt(100 * c.benchmark_reference.random_hit_rate, 0) : "—";
      nav.appendChild(h("button", {
        class: "case-pill",
        type: "button",
        disabled: state.busy || !c.available,
        "aria-pressed": String(pressed),
        "data-case-id": c.case_id,
        onclick: function () { switchCase(c.case_id); },
      },
        h("div", { class: "case-pill-top" },
          h("span", { class: "case-pill-name", text: c.short_name }),
          h("span", { class: "case-pill-badge", text: c.badge })),
        h("div", { class: "case-pill-meta" },
          c.dimension + "D · " + c.pool_size + "条 · ",
          h("strong", { text: "AutoLab " + autoPct + "%" }),
          " vs 随机 " + randPct + "%")));
    });
  }

  function switchCase(caseId) {
    if (state.busy || !caseId) return;
    stopPlay();
    state.activeCaseId = caseId;
    var existing = state.sessions.filter(function (s) { return !s.archived && s.case_id === caseId; })[0];
    if (existing) {
      if (existing.task_id === state.taskId) return;
      renderCaseSwitcher();
      selectTask(existing.task_id).then(function () { setNotice(null); });
      return;
    }
    createSession(caseId);
  }

  function loadSessions(preferId) {
    return api("/workspace/sessions").then(function (data) {
      state.sessions = data.sessions || [];
      var sel = $("sessionSelect");
      sel.textContent = "";
      state.sessions.forEach(function (item) {
        var prefix = item.archived ? "历史对话" : (item.case_short_name || "实测");
        var suffix = item.task_id.replace(/^(concrete-c50|crossed-barrel|olympus-hplc|p3ht-cnt|battery-ws)-/, "");
        sel.appendChild(h("option", { value: item.task_id, text: prefix + " · " + suffix }));
      });
      var remembered = null;
      try { remembered = localStorage.getItem("autolab.ws.task"); } catch (e) { /* ignore */ }
      var ids = state.sessions.map(function (i) { return i.task_id; });
      var qs = new URLSearchParams(location.search).get("task");
      var realIds = state.sessions.filter(function (item) { return !item.archived; }).map(function (item) { return item.task_id; });
      var explicit = [preferId, qs].filter(function (id) { return ids.indexOf(id) >= 0; })[0];
      var pick = explicit || (realIds.indexOf(remembered) >= 0 ? remembered : realIds[0]) || null;
      if (pick) sel.value = pick;
      return pick;
    });
  }

  function selectTask(taskId, opts) {
    opts = opts || {};
    state.taskId = taskId;
    state.draft = null;
    if (!taskId) {
      $("empty").hidden = false;
      $("workspace").hidden = true;
      return Promise.resolve();
    }
    return refreshTrace().then(function () {
      if (taskId !== state.taskId) return;
      $("sessionSelect").value = taskId;
      var url = new URL(location.href);
      if (url.searchParams.get("task") !== taskId) {
        url.searchParams.set("task", taskId);
        history.replaceState(history.state, "", url);
      }
      try { localStorage.setItem("autolab.ws.task", taskId); } catch (e) { /* ignore */ }
      var last = latestRound();
      state.round = last ? last.iteration_index : null;
      state.stage = opts.stage || (last && last.state === "open" ? "candidates" : "models");
      state.candidateId = null;
      state.modelName = null;
      state.traceInfo = last ? { kind: "round", round: last.iteration_index } : null;
      render();
      updateContextPreview();
      return restoreChatForTask(taskId, opts.chatId);
    });
  }

  function refreshTrace() {
    var taskId = state.taskId;
    return api("/workspace/tasks/" + encodeURIComponent(taskId) + "/trace").then(function (trace) {
      if (taskId === state.taskId) state.trace = trace;
    });
  }

  /* ----------------------------------------------------------------- render */
  function render() {
    hideTip();
    var has = !!state.trace;
    $("empty").hidden = has || !!state.taskId;
    $("workspace").hidden = !has;
    if (has && state.trace.case_id) state.activeCaseId = state.trace.case_id;
    renderCaseSwitcher();
    if (!has) return;
    if (state.round === null && rounds().length) state.round = rounds()[0].iteration_index;
    var brief = state.trace.case_brief || {};
    var badgeText = brief.badge ? " · " + brief.badge : "";
    $("caseKind").textContent = isRealReplay() ? ("真实实测" + badgeText) : "历史会话 · 模拟";
    $("caseKind").className = isRealReplay() ? "real-pill" : "sim-pill";
    $("toggleBaseline").disabled = !isRealReplay();
    var u = unitText();
    $("convTitle").textContent = isRealReplay() ? ("收敛轨迹" + (u ? "（" + u + "）" : "")) : "历史收敛轨迹";
    $("legendObserved").textContent = observedLabel();
    $("randomLegend").hidden = !isRealReplay();
    var tl = $("targetLegend");
    if (tl) {
      tl.textContent = "";
      tl.appendChild(h("i", { class: "lg lg-band" }));
      tl.appendChild(document.createTextNode("目标区"));
    }
    renderCaseBrief();
    renderKpis();
    renderConvergence();
    renderReplay();
    renderStage();
    renderTrace();
    renderQuick();
  }

  function isRealReplay() { return !!(state.trace && state.trace.real_data); }
  function observedLabel() { return isRealReplay() ? "实验室实测" : "模拟实测"; }

  function renderCaseBrief() {
    var el = $("caseBrief"), brief = state.trace.case_brief, bench = state.trace.benchmark_reference || {};
    var ladder = state.trace.benchmark_ladder || [];
    el.textContent = "";
    el.hidden = !brief;
    if (!brief) return;
    var u = unitSuffix();
    var items = [["做什么（目标）", brief.goal + "。" + brief.meaning], ["调什么（旋钮）", brief.constraints],
                 ["怎么试（难度）", brief.input_desc], ["看什么（验证）", brief.output_desc]];

    var ladderEl = null;
    if (ladder.length) {
      ladderEl = h("div", { class: "bench-ladder" },
        h("div", { class: "bench-ladder-head" },
          h("strong", { text: "30 次独立回测：同样只测 32 个样品，谁最容易找准目标" }),
          h("span", { text: "找准成功率 · 中位误差" })),
        h("div", { class: "bench-rows" }, ladder.map(function (row) {
          return h("div", { class: "bench-row" + (row.highlight ? " hi" : "") },
            h("span", { class: "bench-lbl", title: row.label, text: row.label }),
            h("div", { class: "bench-track" },
              h("div", { class: "bench-fill", style: "width:" + clamp(row.hit_r6 || 0, 0, 100) + "%" })),
            h("span", { class: "bench-pct", text: fmt(row.hit_r6, 1) + "%" }),
            h("span", { class: "bench-err", text: "误差 " + fmt(row.med_err, yDigits()) + u }));
        })));
    }

    el.appendChild(h("details", { class: "brief-details", open: true },
      h("summary", {},
        h("div", { class: "brief-head-left" },
          h("h2", { text: brief.title }),
          brief.domain ? h("span", { class: "tag tag-muted", text: brief.domain }) : null),
        h("span", { class: "brief-toggle-hint", text: "AutoLab " + fmt(100 * (bench.autolab_hit_rate || 0), 0) + "% vs 随机 " + fmt(100 * (bench.random_hit_rate || 0), 0) + "% · 展开/收起" })),
      h("div", { class: "brief-body" },
        h("div", { class: "brief-grid" }, items.map(function (item) {
          return h("div", { class: "brief-item" }, h("div", { class: "k", text: item[0] }), h("p", { text: item[1] }));
        })),
        ladderEl,
        h("div", { class: "brief-foot" },
          h("div", { class: "brief-bench" },
            h("span", { text: brief.dataset_name || "" }),
            h("strong", { text: "达标稀缺度 " + brief.pool_targets_in_tolerance + " / " + brief.pool_size + " (" + fmt(brief.hit_ratio_pct, 1) + "%)" })),
          h("div", { class: "brief-links" },
            brief.dataset_url ? h("a", { href: brief.dataset_url, rel: "noopener noreferrer", target: "_blank", text: "开放数据" }) : null,
            brief.paper_doi_url ? h("a", { href: brief.paper_doi_url, rel: "noopener noreferrer", target: "_blank", text: "原始论文" }) : null)))));
  }

  function kpi(label, value, note, tone) {
    return h("div", { class: "kpi", "data-tone": tone || null },
      h("div", { class: "k", text: label }),
      h("div", { class: "v", text: value }),
      h("div", { class: "n", text: note || "" }));
  }

  function renderKpis() {
    var t = state.trace;
    var yd = yDigits();
    var u = unitSuffix();
    var last = latestRound();
    var open = last && last.state === "open" ? last.proposal_count - last.observed_count : 0;
    var done = rounds().reduce(function (n, r) { return n + r.observed_count; }, 0);
    var statusText = t.status === "succeeded" ? "已达标" : open ? "待回填" : t.status === "stopped_budget" ? "预算已满" : "运行中";
    var el = $("kpis");
    el.textContent = "";
    appendKids(el, [
      kpi("目标规格", fmt(t.target_y, yd) + " ± " + fmt(t.tolerance, yd), isRealReplay() ? ((t.y_label || "实测") + (u ? " · " + unitText() : "")) : "历史目标"),
      kpi("目前最接近", fmt(t.best_y, yd) + u, "离目标差 " + fmt(t.best_error, yd) + u, t.status === "succeeded" ? "ok" : null),
      kpi("本轮待测", String(open), last ? "第 " + last.iteration_index + " 轮" : "", open ? "accent" : null),
      kpi("已测样品", String(done), "实测池共 " + t.candidate_pool_size),
      kpi("当前进度", statusText, "R" + (last ? last.iteration_index : 0) + " / " + t.max_iterations, t.status === "succeeded" ? "ok" : null),
    ]);
  }

  /* ---- Chart 1: Convergence trajectory ---- */
  function renderConvergence() {
    var t = state.trace, rs = rounds();
    var yd = yDigits();
    var u = unitSuffix();
    var W = 820, H = 230, ml = 54, mr = 18, mt = 18, mb = 30;
    var span = Math.max(t.tolerance * 2.5, Math.abs(t.target_y) * 0.06, 1);
    var vals = [t.target_y - span, t.target_y + span];
    var yFloor = t.non_negative ? 0 : -Infinity;
    rs.forEach(function (r) {
      r.candidates.forEach(function (c) {
        if (c.y_real !== null) vals.push(c.y_real);
        if (c.predicted_y !== null) {
          vals.push(Math.max(yFloor, c.predicted_y));
          if (c.uncertainty) {
            var cap = Math.min(c.uncertainty, span * 2.5);
            vals.push(c.predicted_y + cap);
            vals.push(Math.max(yFloor, c.predicted_y - cap));
          }
        }
      });
    });
    var baseline = new Map((t.random_baseline || []).map(function (point) { return [point.iteration_index, point]; }));
    var showBaseline = isRealReplay() && $("toggleBaseline").checked;
    if (showBaseline) rs.forEach(function (r) {
      var point = baseline.get(r.iteration_index);
      if (point && r.state === "completed") vals.push(point.best_y);
    });
    var lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals);
    var pad = (hi - lo) * 0.08 + span * 0.1;
    lo = Math.max(yFloor, lo - pad); hi += pad;
    var plotW = W - ml - mr;
    var colW = plotW / Math.max(rs.length, 1);
    function X(col, off) { return ml + colW * col + colW / 2 + (off || 0); }
    function Y(v) { return mt + (H - mt - mb) * (1 - (v - lo) / (hi - lo)); }

    var svg = s("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": "各轮观测值与模型预测" });

    // Horizontal grid & Y ticks
    for (var i = 0; i <= 4; i++) {
      var v = lo + ((hi - lo) * i) / 4;
      svg.appendChild(s("line", { class: "grid", x1: ml, x2: W - mr, y1: Y(v), y2: Y(v) }));
      svg.appendChild(s("text", { x: ml - 8, y: Y(v) + 4, "text-anchor": "end", text: fmt(v, 0) }));
    }
    svg.appendChild(s("line", { class: "axis", x1: ml, x2: W - mr, y1: H - mb, y2: H - mb }));

    // Target corridor + clean pill label
    var bandTop = Y(t.target_y + t.tolerance);
    var bandH = Math.max(Y(t.target_y - t.tolerance) - bandTop, 6);
    svg.appendChild(s("rect", { class: "band", x: ml, width: plotW, y: bandTop, height: bandH, rx: 2 }));
    svg.appendChild(s("line", { class: "target-line", x1: ml, x2: W - mr, y1: Y(t.target_y), y2: Y(t.target_y) }));
    var pillText = "目标 " + fmt(t.target_y, yd) + " ±" + fmt(t.tolerance, yd) + u;
    var pillW = Math.max(96, pillText.length * 6.8 + 14);
    svg.appendChild(s("rect", { class: "target-pill", x: W - mr - pillW, y: Math.max(2, bandTop - 20), width: pillW, height: 17, rx: 8.5 }));
    svg.appendChild(s("text", { class: "target-pill-text", x: W - mr - pillW / 2, y: Math.max(14, bandTop - 8), "text-anchor": "middle", text: pillText }));

    // Round columns & points
    rs.forEach(function (r, col) {
      var isSel = r.iteration_index === state.round;
      var future = r.iteration_index > state.round;
      var colX = ml + colW * col;
      var g = s("g", { class: future ? "future" : "" });
      if (isSel) {
        g.appendChild(s("rect", { class: "col-sel", x: colX + 4, y: mt - 6, width: colW - 8, height: H - mt - mb + 6, rx: 8 }));
        g.appendChild(s("rect", { class: "col-sel-bar", x: colX + 12, y: mt - 6, width: colW - 24, height: 3, rx: 1.5 }));
      }
      g.appendChild(s("rect", { class: "col-hit", x: colX, y: mt - 6, width: colW, height: H - mt - mb + 10, onclick: function () { pickRound(r.iteration_index); } }));
      g.appendChild(s("text", {
        class: "round-label" + (isSel ? " sel" : ""), x: X(col), y: H - 9, "text-anchor": "middle",
        onclick: function () { pickRound(r.iteration_index); },
        text: r.iteration_index === 0 ? "R0 初始" : "R" + r.iteration_index,
      }));

      var n = r.candidates.length;
      var spread = Math.min(26, (colW - 32) / Math.max(n, 1));
      var col_ = color(r.iteration_index);

      r.candidates.forEach(function (c, k) {
        var off = (k - (n - 1) / 2) * spread;
        var sel = c.proposal_id === state.candidateId;
        var hasBoth = c.predicted_y !== null && c.y_real !== null;
        var px = X(col, off - (hasBoth ? 4 : 0));
        var ox = X(col, off + (hasBoth ? 4 : 0));

        if (hasBoth) {
          g.appendChild(s("line", { class: "res-link", stroke: col_, x1: px, x2: ox, y1: Y(c.predicted_y), y2: Y(c.y_real) }));
        }
        if (c.predicted_y !== null) {
          var sg = c.uncertainty || 0;
          var y1 = Y(clamp(c.predicted_y + sg, lo, hi));
          var y2 = Y(clamp(Math.max(yFloor, c.predicted_y - sg), lo, hi));
          g.appendChild(s("line", { class: "whisker", stroke: col_, x1: px, x2: px, y1: y1, y2: y2 }));
          g.appendChild(s("line", { class: "whisker-cap", stroke: col_, x1: px - 3, x2: px + 3, y1: y1, y2: y1 }));
          g.appendChild(s("line", { class: "whisker-cap", stroke: col_, x1: px - 3, x2: px + 3, y1: y2, y2: y2 }));
          var d = sel ? 6.5 : 5;
          var py = Y(c.predicted_y);
          var tipP = tipHandlers("R" + r.iteration_index + " · #" + (c.candidate_index + 1) + " 预测", [
            "预测 " + fmt(c.predicted_y, 2) + " ± " + fmt(c.uncertainty, 2),
            "采集分 " + fmt(c.acquisition_score, 2) + " · 命中 " + fmt((c.target_hit_probability || 0) * 100, 0) + "%",
          ]);
          g.appendChild(s("path", Object.assign({
            class: "pt" + (sel ? " sel" : ""),
            d: "M" + px + " " + (py - d) + " L" + (px + d) + " " + py + " L" + px + " " + (py + d) + " L" + (px - d) + " " + py + " Z",
            fill: "#ffffff", stroke: col_, "stroke-width": 2,
            onclick: function () { pickCandidate(r.iteration_index, c.proposal_id); },
          }, tipP)));
        }
        if (c.y_real !== null) {
          var tipO = tipHandlers("R" + r.iteration_index + " · #" + (c.candidate_index + 1) + " " + observedLabel(), [
            "y = " + fmt(c.y_real, 2) + "（误差 " + fmt(c.error_to_target, 2) + "）",
            c.residual !== null ? "残差 " + (c.residual >= 0 ? "+" : "") + fmt(c.residual, 2) : "初始样本",
          ]);
          g.appendChild(s("circle", Object.assign({
            class: "pt" + (sel ? " sel" : ""), cx: ox, cy: Y(c.y_real), r: sel ? 6.5 : 5.2,
            fill: col_, stroke: "#ffffff", "stroke-width": 1.8,
            onclick: function () { pickCandidate(r.iteration_index, c.proposal_id); },
          }, tipO)));
        }
      });
      svg.appendChild(g);
    });

    // Cumulative best trajectory + direct value callouts
    var bestPts = [];
    rs.forEach(function (r, col) {
      if (r.best_y_after !== null && r.observed_count) bestPts.push({ x: X(col), y: Y(r.best_y_after), val: r.best_y_after, err: r.best_error_after });
    });
    if (bestPts.length > 1) {
      svg.appendChild(s("polyline", { class: "best-line", points: bestPts.map(function (p) { return p.x + "," + p.y; }).join(" ") }));
    }
    bestPts.forEach(function (p) {
      svg.appendChild(s("circle", { cx: p.x, cy: p.y, r: 4, fill: "#059669", stroke: "#ffffff", "stroke-width": 1.8 }));
      svg.appendChild(s("text", { class: "best-val", x: p.x, y: p.y - 9, "text-anchor": "middle", text: fmt(p.val, 1) }));
    });

    if (showBaseline) {
      var points = [];
      rs.forEach(function (r, col) {
        var point = baseline.get(r.iteration_index);
        if (point && r.state === "completed") points.push(X(col) + "," + Y(point.best_y));
      });
      if (points.length > 1) svg.appendChild(s("polyline", { points: points.join(" "), fill: "none", stroke: "#64748b", "stroke-width": 2, "stroke-dasharray": "5 4" }));
    }
    var holder = $("convChart");
    holder.textContent = "";
    holder.appendChild(svg);
  }

  /* ---- Replay bar ---- */
  function renderReplay() {
    var chips = $("roundChips");
    chips.textContent = "";
    rounds().forEach(function (r) {
      var label = r.iteration_index === 0 ? "R0 初始" : "第 " + r.iteration_index + " 轮";
      var st = r.iteration_index === 0 ? "初始样本" : r.state === "open" ? "待执行" : "已回填";
      chips.appendChild(h("button", {
        class: "chip", type: "button", role: "tab",
        "aria-selected": String(r.iteration_index === state.round),
        tabindex: r.iteration_index === state.round ? "0" : "-1",
        "data-state": r.state,
        onclick: function () { pickRound(r.iteration_index); },
        onkeydown: function (e) { tabKeys(e, chips, "chip"); },
      }, label, " ", h("small", { text: st })));
    });

    var tabs = $("stageTabs");
    tabs.textContent = "";
    STAGES.forEach(function (st) {
      tabs.appendChild(h("button", {
        class: "stage-tab", type: "button", role: "tab",
        "aria-selected": String(st.id === state.stage),
        tabindex: st.id === state.stage ? "0" : "-1",
        onclick: function () { state.stage = st.id; render(); },
        onkeydown: function (e) { tabKeys(e, tabs, "stage-tab"); },
      }, h("span", { class: "no", text: st.no }), st.title));
    });

    $("playBtn").textContent = state.playing ? "⏸ 暂停" : "▶ 回放";
    var idx = rounds().map(function (r) { return r.iteration_index; });
    var pos = idx.indexOf(state.round);
    $("prevRound").disabled = pos <= 0;
    $("nextRound").disabled = pos < 0 || pos >= idx.length - 1;
  }

  function tabKeys(e, container, cls) {
    var keys = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 };
    var tabs = Array.prototype.slice.call(container.querySelectorAll("." + cls));
    var i = tabs.indexOf(e.currentTarget);
    var next = null;
    if (keys[e.key]) next = tabs[(i + keys[e.key] + tabs.length) % tabs.length];
    else if (e.key === "Home") next = tabs[0];
    else if (e.key === "End") next = tabs[tabs.length - 1];
    if (next) { e.preventDefault(); next.focus(); next.click(); }
  }

  function pickRound(idx) {
    state.round = idx;
    state.candidateId = null;
    state.modelName = null;
    state.traceInfo = { kind: "round", round: idx };
    render();
    updateContextPreview();
  }
  function pickCandidate(roundIdx, proposalId) {
    state.round = roundIdx;
    state.candidateId = proposalId;
    if (state.stage === "data" || state.stage === "models") state.stage = "candidates";
    var r = roundOf(roundIdx);
    var c = r && r.candidates.filter(function (x) { return x.proposal_id === proposalId; })[0];
    state.traceInfo = { kind: "candidate", round: roundIdx, candidate: c };
    render();
    updateContextPreview();
  }
  function stepRound(delta) {
    var idx = rounds().map(function (r) { return r.iteration_index; });
    var pos = idx.indexOf(state.round) + delta;
    if (pos >= 0 && pos < idx.length) pickRound(idx[pos]);
  }
  function togglePlay() {
    if (state.playing) { stopPlay(); return; }
    var idx = rounds().map(function (r) { return r.iteration_index; });
    if (idx.length < 1) return;
    state.playing = true;
    state.round = idx[0];
    state.stage = STAGES[0].id;
    state.candidateId = null;
    render();
    updateContextPreview();
    state.playTimer = setInterval(function () {
      var si = STAGES.map(function (x) { return x.id; }).indexOf(state.stage);
      var ri = idx.indexOf(state.round);
      var r = roundOf(state.round);
      if (si < STAGES.length - 1) {
        state.stage = STAGES[si + 1].id;
        if (r && r.iteration_index === 0 && (state.stage === "models" || state.stage === "candidates")) state.stage = "backfill";
      } else if (ri < idx.length - 1) {
        state.round = idx[ri + 1];
        state.stage = STAGES[0].id;
        state.candidateId = null;
      } else {
        stopPlay();
        return;
      }
      render();
      updateContextPreview();
    }, 2200);
    renderReplay();
  }
  function stopPlay() {
    state.playing = false;
    if (state.playTimer) clearInterval(state.playTimer);
    state.playTimer = null;
    renderReplay();
  }

  /* ---- Stage Panel Router ---- */
  function renderStage() {
    var panel = $("stagePanel");
    panel.textContent = "";
    var r = curRound();
    if (!r) return;
    var st = STAGES.filter(function (x) { return x.id === state.stage; })[0];
    panel.setAttribute("aria-label", st.title);
    if (state.stage === "data") renderData(panel, r);
    else if (state.stage === "models") renderModels(panel, r);
    else if (state.stage === "candidates") renderCandidates(panel, r);
    else renderBackfill(panel, r);
  }

  function simTag(label) { return h("span", { class: "tag tag-sim", text: label || observedLabel() }); }

  /* ---- Stage 1: Data Input (Parameter Strip Cards + Compact Table) ---- */
  function renderData(panel, r) {
    var t = state.trace;
    var rows = r.iteration_index === 0
      ? r.candidates.filter(function (c) { return c.y_real !== null; }).map(function (c) { return { round: 0, c: c }; })
      : trainingRows(r.iteration_index);
    var cands = r.iteration_index === 0 ? [] : r.candidates;

    panel.appendChild(h("div", { class: "stage-head" },
      h("div", { class: "stage-head-left" },
        h("h3", { text: "参数分布与训练样本" }),
        h("span", { class: "tag tag-muted", text: "训练 " + rows.length + " 条" }),
        cands.length ? h("span", { class: "tag tag-open", text: "本轮建议 " + cands.length + " 条" }) : null),
      h("div", { class: "legend" },
        h("span", {}, h("i", { class: "lg lg-obs", style: "background:#64748b" }), "历史观测"),
        cands.length ? h("span", {}, h("i", { class: "lg", style: "border-radius:50%;border:2px solid #2563eb;background:#eff6ff" }), "本轮建议") : null)));

    // 3 small-multiple parameter strip cards
    var grid = h("div", { class: "strip-grid" });
    t.variables.forEach(function (v, vi) {
      var info = varInfo(v.name);
      var W = 240, H = 74, x0 = 14, x1 = W - 14, yTrack = 48;
      function X(val) { return x0 + (x1 - x0) * ((val - v.lower_bound) / (v.upper_bound - v.lower_bound)); }
      var svg = s("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": info.label + "分布" });
      svg.appendChild(s("rect", { x: x0, y: yTrack - 3, width: x1 - x0, height: 6, rx: 3, fill: "#e2e8f0" }));
      // coverage bar of observed points
      if (rows.length > 1) {
        var xs = rows.map(function (row) { return row.c.x[vi]; });
        var xmin = X(Math.min.apply(null, xs)), xmax = X(Math.max.apply(null, xs));
        svg.appendChild(s("rect", { x: xmin, y: yTrack - 3, width: Math.max(xmax - xmin, 2), height: 6, rx: 3, fill: "#cbd5e1" }));
      }
      svg.appendChild(s("text", { x: x0, y: H - 4, "text-anchor": "start", text: fmt(v.lower_bound, 1) + info.unit }));
      svg.appendChild(s("text", { x: x1, y: H - 4, "text-anchor": "end", text: fmt(v.upper_bound, 1) + info.unit }));

      rows.forEach(function (row) {
        var cx = X(row.c.x[vi]);
        var tip = tipHandlers("R" + row.round + " · #" + (row.c.candidate_index + 1), [
          info.label + " = " + fmt(row.c.x[vi], info.digits) + info.unit,
          "观测值 = " + fmt(row.c.y_real, 2),
        ]);
        svg.appendChild(s("circle", Object.assign({
          cx: cx, cy: yTrack, r: 4.5, fill: color(row.round), stroke: "#ffffff", "stroke-width": 1.3,
          style: "cursor:pointer",
          onclick: function () { pickCandidate(row.round, row.c.proposal_id); },
        }, tip)));
      });

      // Stagger candidate callout rings across 2 rows when horizontally close so none overlap
      var placed = [];
      cands.forEach(function (c) {
        var cx = X(c.x[vi]);
        var tier = 0;
        for (var p = 0; p < placed.length; p++) {
          if (Math.abs(placed[p].x - cx) < 17 && placed[p].tier === tier) { tier = 1; break; }
        }
        placed.push({ x: cx, tier: tier });
        var cy = tier === 0 ? 13 : 29;
        var tip = tipHandlers("本轮建议 #" + (c.candidate_index + 1), [
          info.label + " = " + fmt(c.x[vi], info.digits) + info.unit,
          "预测 " + fmt(c.predicted_y, 2) + " ± " + fmt(c.uncertainty, 2),
        ]);
        svg.appendChild(s("line", { x1: cx, x2: cx, y1: cy + 7, y2: yTrack - 5, stroke: "#2563eb", "stroke-width": 1.2, "stroke-dasharray": "2 2" }));
        svg.appendChild(s("circle", Object.assign({
          cx: cx, cy: cy, r: 7.5, fill: "#eff6ff", stroke: "#2563eb", "stroke-width": 1.8, style: "cursor:pointer",
          onclick: function () { pickCandidate(r.iteration_index, c.proposal_id); },
        }, tip)));
        svg.appendChild(s("text", { x: cx, y: cy + 3.5, "text-anchor": "middle", fill: "#1d4ed8", "font-size": "9.5", "font-weight": "700", style: "pointer-events:none", text: String(c.candidate_index + 1) }));
      });

      grid.appendChild(h("div", { class: "strip-card" },
        h("div", { class: "strip-card-head" }, h("strong", { text: info.label }), h("span", { text: v.name })),
        svg));
    });
    panel.appendChild(grid);

    // Compact scrollable data table
    var head = ["轮次", "#"].concat(t.variables.map(function (v) { return varInfo(v.name).label; }), ["观测值", "批次", "来源"]);
    var tbody = h("tbody");
    var lastRound = r.iteration_index - 1;
    rows.forEach(function (row) {
      var c = row.c;
      tbody.appendChild(h("tr", {
        "data-pick": "1",
        class: (row.round === lastRound && lastRound > 0 ? "new " : "") + (c.proposal_id === state.candidateId ? "sel" : ""),
        onclick: function () { pickCandidate(row.round, c.proposal_id); },
      },
        h("td", { text: "R" + row.round }),
        h("td", { text: "#" + (c.candidate_index + 1) }),
        c.x.map(function (val, i) { var inf = varInfo(t.variables[i].name); return h("td", { class: "num", text: fmt(val, inf.digits) + inf.unit }); }),
        h("td", { class: "num", style: "font-weight:600", text: fmt(c.y_real, 2) }),
        h("td", { text: c.batch_no || "—" }),
        h("td", {}, simTag())));
    });
    panel.appendChild(h("div", { class: "data-tbl-scroll" },
      h("table", { class: "tbl" },
        h("thead", {}, h("tr", {}, head.map(function (x, i) { return h("th", { class: i >= 2 && i <= t.variables.length + 2 ? "num" : null, text: x }); }))),
        tbody)));
  }

  /* ---- Stage 2: Model Comparison (Ranked Bars + Weight-vs-MAE Scatter) ---- */
  function renderModels(panel, r) {
    if (!r.models.length) {
      panel.appendChild(h("div", { class: "stage-head" },
        h("h3", { text: "模型比较" }),
        h("span", { class: "tag tag-muted", text: r.iteration_index === 0 ? "R0 无代理模型" : "本轮无权重记录" })));
      return;
    }
    var prev = roundOf(r.iteration_index - 1);
    var prevW = {};
    if (prev) prev.models.forEach(function (m) { prevW[m.model_name] = m.weight; });
    var hasPrev = !!(prev && prev.models.length);
    var top3Share = r.models.slice(0, 3).reduce(function (a, m) { return a + (m.weight || 0); }, 0);

    panel.appendChild(h("div", { class: "stage-head" },
      h("div", { class: "stage-head-left" },
        h("h3", { text: "集成权重与误差" }),
        h("span", { class: "tag tag-muted", text: r.models.length + " 模型 · " + r.training_size + " 样本" }),
        h("span", { class: "tag tag-open", text: "Top3 占比 " + fmt(top3Share * 100, 0) + "%" })),
      hasPrev ? h("div", { class: "legend" }, h("span", {}, h("i", { class: "lg", style: "width:3px;height:11px;background:#d97706;border-radius:1px" }), "上轮权重")) : null));

    var grid = h("div", { class: "model-grid" });

    // Left: Ranked weight bar chart
    var maxW = Math.max.apply(null, r.models.map(function (m) { return m.weight || 0; })) || 1;
    var visible = state.showAllModels ? r.models : r.models.slice(0, 8);
    var barCard = h("div", { class: "sub-card" },
      h("div", { class: "sub-card-head" },
        h("span", { text: "权重排名" }),
        r.models.length > 8 ? h("button", {
          class: "btn btn-ghost btn-sm", type: "button",
          onclick: function () { state.showAllModels = !state.showAllModels; renderStage(); },
          text: state.showAllModels ? "收起" : "全部 " + r.models.length + " 个",
        }) : null),
      h("div", { class: "bar-head" },
        h("span", { text: "模型" }), h("span", { text: "权重分布" }), h("span", { text: "权重" }),
        h("span", { text: "MAE" }), h("span", { text: hasPrev ? "Δ上轮" : "可靠度" })));

    visible.forEach(function (m, idx) {
      var dw = hasPrev ? (m.weight || 0) - (prevW[m.model_name] || 0) : null;
      var track = h("div", { class: "bar-track" },
        h("div", { class: "bar-fill", style: "width:" + ((m.weight || 0) / maxW * 100) + "%" }));
      if (hasPrev && prevW[m.model_name] !== undefined) {
        track.appendChild(h("div", { class: "bar-prev", style: "left:" + clamp((prevW[m.model_name] / maxW) * 100, 0, 100) + "%" }));
      }
      barCard.appendChild(h("div", {
        class: "bar-row" + (idx < 3 ? " top" : "") + (m.model_name === state.modelName ? " sel" : ""),
        role: "button", tabindex: "0",
        onclick: function () { pickModel(r, m); },
        onkeydown: function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pickModel(r, m); } },
      },
        h("span", { class: "name", title: m.model_name, text: m.model_name }),
        track,
        h("span", { class: "val", text: fmt(m.weight, 3) }),
        h("span", { class: "mae", text: fmt(m.mae, 2) }),
        hasPrev
          ? h("span", { class: "delta " + (dw > 0.004 ? "up" : dw < -0.004 ? "down" : ""), text: (dw >= 0 ? "+" : "") + fmt(dw, 3) })
          : h("span", { class: "mae", text: fmt(m.reliability_score, 2) })));
    });
    grid.appendChild(barCard);

    // Right: Weight vs MAE scatter plot
    var scatterCard = h("div", { class: "sub-card" },
      h("div", { class: "sub-card-head" }, h("span", { text: "权重 vs MAE" }), h("span", { style: "font-weight:400;color:#667085;font-size:11px", text: "越左上越优" })));
    scatterCard.appendChild(renderModelScatter(r));
    grid.appendChild(scatterCard);
    panel.appendChild(grid);

    var chosen = r.models.filter(function (m) { return m.model_name === state.modelName; })[0];
    if (chosen) {
      panel.appendChild(h("div", { class: "model-detail-strip" },
        h("strong", { text: chosen.model_name }),
        h("span", { text: "权重 " + fmt(chosen.weight, 4) }),
        h("span", { text: "MAE " + fmt(chosen.mae, 3) }),
        h("span", { text: "RMSE " + fmt(chosen.rmse, 3) }),
        h("span", { text: "校准误差 " + fmt(chosen.calibration_error, 3) }),
        h("span", { text: "可靠度 " + fmt(chosen.reliability_score, 3) }),
        chosen.calibration_status ? h("span", { class: "tag tag-muted", text: chosen.calibration_status }) : null));
    }
  }

  function renderModelScatter(r) {
    var ms = r.models;
    var W = 310, H = 235, ml = 38, mr = 14, mt = 14, mb = 30;
    var maes = ms.map(function (m) { return m.mae || 0; });
    var ws = ms.map(function (m) { return m.weight || 0; });
    var maxMae = Math.max.apply(null, maes) * 1.12 || 1;
    var maxW = Math.max.apply(null, ws) * 1.15 || 0.5;
    function X(v) { return ml + (W - ml - mr) * (v / maxMae); }
    function Y(v) { return mt + (H - mt - mb) * (1 - v / maxW); }

    var svg = s("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": "模型权重与 MAE 散点图" });
    // Grid
    for (var i = 0; i <= 3; i++) {
      var wv = (maxW * i) / 3;
      svg.appendChild(s("line", { x1: ml, x2: W - mr, y1: Y(wv), y2: Y(wv), stroke: "#e4e7ec" }));
      svg.appendChild(s("text", { x: ml - 6, y: Y(wv) + 3.5, "text-anchor": "end", fill: "#667085", "font-size": "10", text: fmt(wv, 2) }));
      var mv = (maxMae * i) / 3;
      svg.appendChild(s("line", { x1: X(mv), x2: X(mv), y1: mt, y2: H - mb, stroke: "#eef2f6" }));
      svg.appendChild(s("text", { x: X(mv), y: H - mb + 13, "text-anchor": "middle", fill: "#667085", "font-size": "10", text: fmt(mv, 1) }));
    }
    svg.appendChild(s("text", { x: (ml + W - mr) / 2, y: H - 3, "text-anchor": "middle", fill: "#667085", "font-size": "10.5", text: "MAE" }));

    var lastLabelY = null;
    ms.slice().reverse().forEach(function (m) {
      var rank = ms.indexOf(m);
      var isTop = rank < 3;
      var isSel = m.model_name === state.modelName;
      var cx = X(m.mae || 0), cy = Y(m.weight || 0);
      var rad = 4.2 + clamp((m.reliability_score || 0.3) * 4, 0, 4);
      var tip = tipHandlers(m.model_name, [
        "权重 " + fmt(m.weight, 3) + " · MAE " + fmt(m.mae, 3),
        "RMSE " + fmt(m.rmse, 3) + " · 可靠度 " + fmt(m.reliability_score, 2),
      ]);
      svg.appendChild(s("circle", Object.assign({
        cx: cx, cy: cy, r: isSel ? rad + 2 : rad,
        fill: isTop ? "#2563eb" : "#94a3b8", "fill-opacity": isTop ? 0.85 : 0.6,
        stroke: isSel ? "#101828" : "#ffffff", "stroke-width": isSel ? 2.2 : 1.4,
        style: "cursor:pointer",
        onclick: function () { pickModel(r, m); },
      }, tip)));
      if (rank < 2) {
        var anchor = cx > W - 125 ? "end" : "start";
        var ly = cy + 3.5;
        if (lastLabelY !== null && Math.abs(ly - lastLabelY) < 13) {
          ly = lastLabelY + (cy >= lastLabelY ? 13 : -13);
        }
        lastLabelY = ly;
        svg.appendChild(s("text", {
          x: cx + (anchor === "end" ? -8 : 8), y: ly, "text-anchor": anchor,
          fill: "#1e293b", "font-size": "10", "font-weight": "600", style: "pointer-events:none",
          text: m.model_name.replace("_alpha_", " α="),
        }));
      }
    });
    return svg;
  }

  function pickModel(r, m) {
    state.modelName = m.model_name;
    state.traceInfo = { kind: "model", round: r.iteration_index, model: m };
    render();
  }

  /* ---- Stage 3: Candidates (Unified Forest Plot + Inspector) ---- */
  function forestScale(cands, target, tol) {
    var span = Math.max(tol * 2.5, Math.abs(target) * 0.06, 1);
    var yFloor = (state.trace && state.trace.non_negative) ? 0 : -Infinity;
    var lo = Math.max(yFloor, target - span), hi = target + span;
    cands.forEach(function (c) {
      if (c.predicted_y !== null) {
        var unc = Math.min(c.uncertainty || 0, span * 2.5);
        lo = Math.min(lo, Math.max(yFloor, c.predicted_y - unc));
        hi = Math.max(hi, c.predicted_y + unc);
      }
      if (c.y_real !== null) { lo = Math.min(lo, c.y_real); hi = Math.max(hi, c.y_real); }
    });
    var pad = (hi - lo) * 0.06;
    return { lo: Math.max(yFloor, lo - pad), hi: hi + pad, target: target, tol: tol };
  }

  function forestRulerSvg(sc) {
    var W = 175, H = 18;
    function X(v) { return 8 + (W - 16) * ((clamp(v, sc.lo, sc.hi) - sc.lo) / (sc.hi - sc.lo)); }
    var svg = s("svg", { class: "forest-ruler", viewBox: "0 0 " + W + " " + H });
    svg.appendChild(s("line", { x1: 8, x2: W - 8, y1: 15, y2: 15, stroke: "#d0d5dd" }));
    var tx = X(sc.target);
    var showLo = tx - 8 > 38;
    var showHi = (W - 8) - tx > 42;
    if (showLo) svg.appendChild(s("text", { x: 8, y: 11, "text-anchor": "start", fill: "#667085", "font-size": "9.5", text: fmt(sc.lo, 0) }));
    svg.appendChild(s("text", { x: clamp(tx, 26, W - 26), y: 11, "text-anchor": "middle", fill: "#059669", "font-size": "10", "font-weight": "700", text: fmt(sc.target, yDigits() === 0 ? 0 : 1) }));
    if (showHi) svg.appendChild(s("text", { x: W - 8, y: 11, "text-anchor": "end", fill: "#667085", "font-size": "9.5", text: fmt(sc.hi, 0) }));
    return svg;
  }

  function forestRowSvg(c, sc, previewY) {
    var W = 175, H = 28, mid = H / 2;
    function X(v) { return 8 + (W - 16) * ((clamp(v, sc.lo, sc.hi) - sc.lo) / (sc.hi - sc.lo)); }
    var svg = s("svg", { class: "forest-svg", viewBox: "0 0 " + W + " " + H });
    var bx1 = X(sc.target - sc.tol), bx2 = X(sc.target + sc.tol);
    svg.appendChild(s("rect", { x: bx1, width: Math.max(bx2 - bx1, 3), y: 0, height: H, fill: "rgba(16,185,129,0.16)" }));
    svg.appendChild(s("line", { x1: X(sc.target), x2: X(sc.target), y1: 0, y2: H, stroke: "#059669", "stroke-width": 1.2, "stroke-dasharray": "2 2" }));
    if (c.predicted_y !== null) {
      var yFloor = (state.trace && state.trace.non_negative) ? 0 : -Infinity;
      var xLo = X(Math.max(yFloor, c.predicted_y - (c.uncertainty || 0)));
      var xHi = X(c.predicted_y + (c.uncertainty || 0));
      svg.appendChild(s("rect", { x: xLo, width: Math.max(xHi - xLo, 2), y: mid - 3, height: 6, rx: 3, fill: "rgba(37,99,235,0.22)" }));
      svg.appendChild(s("line", { x1: xLo, x2: xHi, y1: mid, y2: mid, stroke: "#2563eb", "stroke-width": 1.8 }));
      svg.appendChild(s("circle", { cx: X(c.predicted_y), cy: mid, r: 4.5, fill: "#ffffff", stroke: "#2563eb", "stroke-width": 2 }));
    }
    var obs = previewY !== undefined ? previewY : c.y_real;
    if (obs !== null && obs !== undefined) {
      svg.appendChild(s("circle", { cx: X(obs), cy: mid, r: 4.8, fill: "#d97706", stroke: "#ffffff", "stroke-width": 1.5 }));
    }
    return svg;
  }

  function allSaturated(r) {
    var gaps = r.candidates.map(function (c) { return c.optimistic_gap; }).filter(function (v) { return v !== null; });
    return gaps.length > 1 && gaps.filter(function (v) { return v === 0; }).length > 1;
  }

  function uncertaintyNoticeEl(r) {
    if (!r || r.iteration_index === 0 || !r.candidates || !r.candidates.length) return null;
    var opt = r.optimizer || {};
    var avgHit = r.candidates.reduce(function (a, c) { return a + (c.target_hit_probability || 0); }, 0) / r.candidates.length;
    var isExploratory = opt.search_mode === "explore_heavy" || opt.batch_quality === "fragile" || avgHit < 0.20;
    if (!isExploratory) return null;
    return h("div", { class: "explore-callout" },
      h("span", { class: "explore-badge", text: "高不确定探路阶段" }),
      h("span", {
        text: "当前仅积累 " + r.training_size + " 条训练实测，未知区域 ±σ 较宽；本轮按「乐观逼近目标 + 批内分散」派 4 组候选分头探路，预测均值仅作排序参考。",
      }));
  }

  function renderCandidates(panel, r) {
    var t = state.trace;
    if (r.iteration_index === 0) {
      panel.appendChild(h("div", { class: "stage-head" },
        h("h3", { text: "候选筛选" }),
        h("span", { class: "tag tag-muted", text: "R0 为初始采样" })));
      return;
    }
    var open = r.state === "open";
    var opt = r.optimizer || {};
    var sc = forestScale(r.candidates, t.target_y, t.tolerance);
    var maxAcq = Math.max.apply(null, r.candidates.map(function (c) { return c.acquisition_score || 0; })) || 1;

    panel.appendChild(h("div", { class: "stage-head" },
      h("div", { class: "stage-head-left" },
        h("h3", { text: "第 " + r.iteration_index + " 轮候选" }),
        open
          ? h("span", { class: "tag tag-open", text: (r.proposal_count - r.observed_count) + " 条待执行" })
          : simTag("已回填 " + r.observed_count + " 条"),
        opt.search_mode ? h("span", { class: "tag tag-muted", text: opt.search_mode }) : null,
        allSaturated(r) ? h("span", { class: "tag tag-sim", title: "多个候选 optimistic_gap = 0，采集分并列饱和", text: "采集分饱和" }) : null),
      h("div", { class: "legend" },
        h("span", {}, h("i", { class: "lg lg-pred-dot" }), "预测 ±σ"),
        !open ? h("span", {}, h("i", { class: "lg lg-obs", style: "background:#d97706" }), observedLabel()) : null,
        h("span", {}, h("i", { class: "lg lg-band" }), "目标"))));

    var exploreCallout = uncertaintyNoticeEl(r);
    if (exploreCallout) panel.appendChild(exploreCallout);

    var tbody = h("tbody");
    r.candidates.forEach(function (c) {
      tbody.appendChild(h("tr", {
        "data-pick": "1",
        class: c.proposal_id === state.candidateId ? "sel" : "",
        tabindex: "0",
        onclick: function () { pickCandidate(r.iteration_index, c.proposal_id); },
        onkeydown: function (e) { if (e.key === "Enter") pickCandidate(r.iteration_index, c.proposal_id); },
      },
        h("td", {}, h("span", { class: "cand-id", text: "#" + (c.candidate_index + 1) })),
        h("td", {}, h("div", { class: "param-chips" }, t.variables.map(function (v, i) {
          var inf = varInfo(v.name);
          return h("span", { text: fmt(c.x[i], inf.digits) + inf.unit });
        }))),
        h("td", { class: "forest-cell" }, forestRowSvg(c, sc)),
        h("td", { class: "num", text: fmt(c.predicted_y, 1) + " ±" + fmt(c.uncertainty, 1) }),
        h("td", {}, h("span", { class: "meter-cell" },
          h("span", { class: "meter acq" }, h("i", { style: "width:" + clamp((c.acquisition_score || 0) / maxAcq * 100, 0, 100) + "%" })),
          fmt(c.acquisition_score, 2))),
        h("td", {}, h("span", { class: "meter-cell" },
          h("span", { class: "meter" }, h("i", { style: "width:" + clamp((c.target_hit_probability || 0) * 100, 0, 100) + "%" })),
          fmt((c.target_hit_probability || 0) * 100, 0) + "%")),
        h("td", {}, c.selection_role ? h("span", { class: "tag tag-" + c.selection_role, text: roleLabel(c.selection_role) }) : "—"),
        h("td", {}, c.y_real !== null ? [h("strong", { text: fmt(c.y_real, 2) }), " ", simTag()] : h("span", { class: "tag tag-open", text: "待执行" }))));
    });

    var thead = h("thead", {}, h("tr", {},
      h("th", { text: "#" }),
      h("th", { text: t.variables.map(function (v) { return varInfo(v.name).label; }).join(" · ") }),
      h("th", {}, forestRulerSvg(sc)),
      h("th", { class: "num", text: "预测 ±σ" }),
      h("th", { text: "采集分" }),
      h("th", { text: "命中率" }),
      h("th", { text: "角色" }),
      h("th", { text: "状态" })));

    panel.appendChild(h("div", { class: "tbl-wrap" }, h("table", { class: "tbl" }, thead, tbody)));

    var c = curCandidate();
    if (c) panel.appendChild(candidateInspector(r, c));
  }

  function candidateInspector(r, c) {
    var t = state.trace;
    var ranked = r.candidates.slice().sort(function (a, b) { return (b.acquisition_score || 0) - (a.acquisition_score || 0); });
    var rank = ranked.map(function (x) { return x.proposal_id; }).indexOf(c.proposal_id) + 1;
    var epi = Number((c.uncertainty_components && c.uncertainty_components.epistemic_std) || 0);
    var ale = Number((c.uncertainty_components && c.uncertainty_components.aleatoric_std) || 0);
    var sumUnc = epi + ale || 1;

    var box = h("div", { class: "inspector" });
    box.appendChild(h("div", { class: "inspector-top" },
      h("h4", {},
        h("span", { class: "cand-id", style: "background:#2563eb;color:#fff", text: "#" + (c.candidate_index + 1) }),
        t.variables.map(function (v, i) { var inf = varInfo(v.name); return inf.label + " " + fmt(c.x[i], inf.digits) + inf.unit; }).join(" · ")),
      h("button", {
        class: "btn btn-primary btn-sm", type: "button",
        onclick: function () { askChat("为什么推荐这个候选？请结合模型权重和打分说明。"); },
        text: "问助手：为什么推荐 #" + (c.candidate_index + 1),
      })));

    box.appendChild(h("div", { class: "insp-metrics" },
      inspTile("预测 ± σ", fmt(c.predicted_y, 2) + " ± " + fmt(c.uncertainty, 2)),
      inspTile("采集分", fmt(c.acquisition_score, 3) + " (#" + rank + "/" + ranked.length + ")"),
      inspTile("命中概率", fmt((c.target_hit_probability || 0) * 100, 1) + "%"),
      inspTile("新颖度 / 余量", fmt(c.novelty_to_history, 2) + " / " + fmt(c.constraint_margin_min, 2))));

    if (epi > 0 || ale > 0) {
      box.appendChild(h("div", { class: "unc-split" },
        h("span", { class: "lbl", style: "color:#667085;font-size:11.5px;font-weight:600", text: "不确定性" }),
        h("div", { class: "unc-bar" },
          h("div", { class: "unc-epi", style: "width:" + (epi / sumUnc * 100) + "%" }),
          h("div", { class: "unc-ale", style: "width:" + (ale / sumUnc * 100) + "%" })),
        h("div", { class: "unc-legend" },
          h("span", {}, h("i", { style: "background:#2563eb" }), "认知 " + fmt(epi, 2)),
          h("span", {}, h("i", { style: "background:#7c3aed" }), "偶然 " + fmt(ale, 2)))));
    }

    var tags = h("div", { class: "insp-tags" });
    if (c.source_models && c.source_models.length) {
      tags.appendChild(h("span", { class: "lbl", text: "支持模型" }));
      c.source_models.slice(0, 3).forEach(function (m) { tags.appendChild(h("span", { class: "tag", style: "font-family:var(--mono)", text: m })); });
    }
    if (c.risk_flags && c.risk_flags.length) {
      tags.appendChild(h("span", { class: "lbl", style: "margin-left:6px", text: "风险" }));
      c.risk_flags.forEach(function (f) { tags.appendChild(h("span", { class: "tag tag-risk", text: f })); });
    }
    if (tags.childNodes.length) box.appendChild(tags);
    return box;
  }
  function inspTile(k, v) {
    return h("div", { class: "insp-tile" }, h("div", { class: "k", text: k }), h("div", { class: "v", text: v }));
  }

  /* ---- Stage 4: Simulated Backfill (Preview + Dumbbell Residual Chart) ---- */
  function renderBackfill(panel, r) {
    var t = state.trace;
    var latest = latestRound();
    var isLatestOpen = r.state === "open" && latest && latest.iteration_index === r.iteration_index;

    if (r.iteration_index === 0 || !isLatestOpen) {
      panel.appendChild(h("div", { class: "stage-head" },
        h("div", { class: "stage-head-left" },
          h("h3", { text: r.iteration_index === 0 ? "初始样本" : "预测与观测" }),
          simTag(),
          r.mean_abs_residual !== null ? h("span", { class: "tag tag-open", text: "平均残差 " + fmt(r.mean_abs_residual, 2) }) : null),
        h("div", { class: "legend" },
          r.iteration_index > 0 ? h("span", {}, h("i", { class: "lg lg-pred-dot" }), "预测 ±σ") : null,
          h("span", {}, h("i", { class: "lg lg-obs", style: "background:#d97706" }), observedLabel()),
          h("span", {}, h("i", { class: "lg lg-band" }), "目标"))));
      var bfCallout = uncertaintyNoticeEl(r);
      if (bfCallout) panel.appendChild(bfCallout);
      renderResidualChart(panel, r);
      return;
    }

    if (t.status === "succeeded") {
      panel.appendChild(h("div", { class: "stage-head" }, h("h3", { text: "已达标" }), h("span", { class: "tag tag-exploit", text: "误差 " + fmt(t.best_error, 2) })));
      return;
    }

    if (!isRealReplay()) {
      panel.appendChild(h("p", { text: "历史归档会话仅保留已有记录与对话；点击上方任意开源实测案例切换运行真实闭环回放。" }));
      return;
    }
    var draft = state.draft && state.draft.round === r.iteration_index ? state.draft.data : null;
    var byId = {};
    if (draft) draft.observations.forEach(function (o) { byId[o.proposal_id] = o; });
    var brief = t.case_brief || {};
    var barLabel = "历史实测回填 · " + (brief.short_name || t.case_short_name || "真实实验") + (brief.badge ? " (" + brief.badge + ")" : "");

    panel.appendChild(h("div", { class: "backfill-bar" },
      h("span", { class: "backfill-bar-label", text: barLabel }),
      h("div", { class: "backfill-actions" },
        h("button", { class: "btn btn-sm", type: "button", disabled: state.busy, onclick: function () { previewObservations(r); }, text: draft ? "刷新实测预览" : "揭示实测" }),
        h("button", { class: "btn btn-primary btn-sm", type: "button", disabled: !draft || state.busy, onclick: function () { confirmBackfill(r); }, text: "确认回填 " + r.proposal_count + " 条实测并推进" }))));

    var sc = forestScale(r.candidates.map(function (c) {
      var o = byId[c.proposal_id];
      return o ? Object.assign({}, c, { y_real: o.y_real }) : c;
    }), t.target_y, t.tolerance);

    var tbody = h("tbody");
    r.candidates.forEach(function (c) {
      var o = byId[c.proposal_id];
      var delta = o && c.predicted_y !== null ? o.y_real - c.predicted_y : null;
      tbody.appendChild(h("tr", {
        "data-pick": "1",
        class: c.proposal_id === state.candidateId ? "sel" : "",
        onclick: function () { pickCandidate(r.iteration_index, c.proposal_id); },
      },
        h("td", {}, h("span", { class: "cand-id", text: "#" + (c.candidate_index + 1) })),
        h("td", {}, h("div", { class: "param-chips" }, t.variables.map(function (v, i) {
          var inf = varInfo(v.name);
          return h("span", { text: fmt(c.x[i], inf.digits) + inf.unit });
        }))),
        h("td", { class: "forest-cell" }, forestRowSvg(c, sc, o ? o.y_real : null)),
        h("td", { class: "num", text: fmt(c.predicted_y, 2) + " ±" + fmt(c.uncertainty, 1) }),
        h("td", { class: "num", style: o ? "font-weight:700;color:#b45309" : "", text: o ? fmt(o.y_real, 2) : "—" }),
        h("td", { class: "num", text: delta !== null ? (delta >= 0 ? "+" : "") + fmt(delta, 2) : "—" }),
        h("td", {}, o ? simTag() : h("span", { class: "tag tag-open", text: "待执行" }))));
    });

    panel.appendChild(h("div", { class: "tbl-wrap" }, h("table", { class: "tbl" },
      h("thead", {}, h("tr", {},
        h("th", { text: "#" }),
        h("th", { text: t.variables.map(function (v) { return varInfo(v.name).label; }).join(" · ") }),
        h("th", {}, forestRulerSvg(sc)),
        h("th", { class: "num", text: "预测 ±σ" }),
        h("th", { class: "num", text: observedLabel() }),
        h("th", { class: "num", text: "Δ残差" }),
        h("th", { text: "状态" }))),
      tbody)));
  }

  function renderResidualChart(panel, r) {
    var obs = r.candidates.filter(function (c) { return c.y_real !== null; });
    if (!obs.length) return;
    var t = state.trace;
    var yd = yDigits();
    var yFloor = t.non_negative ? 0 : -Infinity;
    var span = Math.max(t.tolerance * 2.0, Math.abs(t.target_y) * 0.05, 1);
    var vals = [Math.max(yFloor, t.target_y - span), t.target_y + span];
    obs.forEach(function (c) {
      vals.push(c.y_real);
      if (c.predicted_y !== null) {
        vals.push(Math.max(yFloor, c.predicted_y));
        if (c.uncertainty) {
          var cap = Math.min(c.uncertainty, span * 2.5);
          vals.push(Math.max(yFloor, c.predicted_y - cap));
          vals.push(c.predicted_y + cap);
        }
      }
    });
    var pad = Math.max((Math.max.apply(null, vals) - Math.min.apply(null, vals)) * 0.08, span * 0.15);
    var lo = Math.max(yFloor, Math.min.apply(null, vals) - pad), hi = Math.max.apply(null, vals) + pad;
    var W = 740, rowH = 34, mt = 14, mb = 28, H = obs.length * rowH + mt + mb;
    var ml = 70, mr = 105;
    function X(v) { return ml + (W - ml - mr) * ((clamp(v, lo, hi) - lo) / (hi - lo)); }

    var svg = s("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": "预测与观测对比" });
    // Grid ticks
    for (var i = 0; i <= 4; i++) {
      var gv = lo + ((hi - lo) * i) / 4;
      svg.appendChild(s("line", { x1: X(gv), x2: X(gv), y1: mt, y2: H - mb, stroke: "#eef2f6" }));
      svg.appendChild(s("text", { x: X(gv), y: H - 9, "text-anchor": "middle", fill: "#667085", "font-size": "10.5", text: fmt(gv, 0) }));
    }
    var bx1 = X(t.target_y - t.tolerance), bx2 = X(t.target_y + t.tolerance);
    svg.appendChild(s("rect", { x: bx1, width: Math.max(bx2 - bx1, 4), y: mt, height: H - mt - mb, fill: "rgba(16,185,129,0.14)" }));
    svg.appendChild(s("line", { x1: X(t.target_y), x2: X(t.target_y), y1: mt, y2: H - mb, stroke: "#059669", "stroke-width": 1.3, "stroke-dasharray": "4 3" }));

    obs.forEach(function (c, idx) {
      var y = mt + 17 + idx * rowH;
      var sel = c.proposal_id === state.candidateId;
      svg.appendChild(s("text", { x: ml - 10, y: y + 4, "text-anchor": "end", fill: sel ? "#2563eb" : "#344054", "font-size": "12", "font-weight": "600", text: "R" + r.iteration_index + " #" + (c.candidate_index + 1) }));
      if (c.predicted_y !== null) {
        if (c.uncertainty) {
          var uLo = X(Math.max(yFloor, c.predicted_y - c.uncertainty));
          var uHi = X(c.predicted_y + c.uncertainty);
          svg.appendChild(s("rect", { x: uLo, width: Math.max(uHi - uLo, 2), y: y - 4, height: 8, rx: 4, fill: "rgba(37,99,235,0.16)" }));
        }
        svg.appendChild(s("line", { x1: X(c.predicted_y), x2: X(c.y_real), y1: y, y2: y, stroke: "#94a3b8", "stroke-width": 2, "stroke-dasharray": "3 2" }));
        svg.appendChild(s("circle", Object.assign({
          cx: X(c.predicted_y), cy: y, r: 5.5, fill: "#ffffff", stroke: "#2563eb", "stroke-width": 2, style: "cursor:pointer",
          onclick: function () { pickCandidate(r.iteration_index, c.proposal_id); },
        }, tipHandlers("R" + r.iteration_index + " #" + (c.candidate_index + 1) + " 预测", ["预测 " + fmt(c.predicted_y, yd) + " ± " + fmt(c.uncertainty, yd)]))));
      }
      svg.appendChild(s("circle", Object.assign({
        cx: X(c.y_real), cy: y, r: 6, fill: "#d97706", stroke: "#ffffff", "stroke-width": 1.8, style: "cursor:pointer",
        onclick: function () { pickCandidate(r.iteration_index, c.proposal_id); },
      }, tipHandlers("R" + r.iteration_index + " #" + (c.candidate_index + 1) + " " + observedLabel(), [
        "观测值 = " + fmt(c.y_real, 2),
        c.residual !== null ? "残差 " + (c.residual >= 0 ? "+" : "") + fmt(c.residual, 2) : "误差 " + fmt(c.error_to_target, 2),
      ]))));
      var rightText = fmt(c.y_real, 1) + (c.residual !== null ? " (" + (c.residual >= 0 ? "+" : "") + fmt(c.residual, 1) + ")" : "");
      svg.appendChild(s("text", { x: W - mr + 10, y: y + 4, fill: "#344054", "font-size": "11.5", "font-weight": "600", text: rightText }));
    });
    panel.appendChild(h("div", { class: "chart-wrap" }, svg));
  }

  /* ---- Backfill API actions ---- */
  function previewObservations(r) {
    state.busy = true; renderCaseSwitcher(); renderStage();
    api("/workspace/tasks/" + encodeURIComponent(state.taskId) + "/reveal-observations", { method: "POST", body: {} })
      .then(function (data) { state.draft = { round: r.iteration_index, data: data }; setNotice("ok", "已生成 " + data.observations.length + " 条实验室实测可回填"); })
      .catch(function (e) { setNotice("error", "预览失败：" + e.message); })
      .then(function () { state.busy = false; renderCaseSwitcher(); renderStage(); });
  }

  function summarizeRound(r) {
    if (!r) return null;
    var top = r.models.length ? r.models[0] : null;
    var sig = r.candidates.length ? r.candidates.reduce(function (a, c) { return a + (c.uncertainty || 0); }, 0) / r.candidates.length : null;
    var hit = r.candidates.length ? r.candidates.reduce(function (a, c) { return a + (c.target_hit_probability || 0); }, 0) / r.candidates.length : null;
    return { top: top, sigma: sig, hit: hit };
  }

  function confirmBackfill(r) {
    var draft = state.draft && state.draft.round === r.iteration_index ? state.draft.data : null;
    if (!draft || state.busy) return;
    var before = state.trace.best_error;
    state.busy = true; renderCaseSwitcher(); renderStage();
    setNotice("busy", "正在记录实测并评估下一轮…");
    api("/tasks/" + encodeURIComponent(state.taskId) + "/observations", { method: "POST", body: draft.observations })
      .then(function () { return api("/workspace/tasks/" + encodeURIComponent(state.taskId) + "/proposals", { method: "POST" }); })
      .then(function (proposed) { return refreshTrace().then(function () { return proposed; }); })
      .then(function (proposed) {
        var newest = latestRound();
        var prevRound = roundOf(r.iteration_index);
        state.draft = null;
        if (newest && newest.iteration_index > r.iteration_index) {
          state.round = newest.iteration_index; state.stage = "candidates"; state.candidateId = null; state.modelName = null;
          var a = summarizeRound(newest);
          var pills = [
            h("span", { class: "notice-pill", text: "误差 " + fmt(before) + " → " + fmt(state.trace.best_error) }),
            h("span", { class: "notice-pill", text: "上轮残差 " + fmt(prevRound && prevRound.mean_abs_residual) }),
          ];
          if (a.top) pills.push(h("span", { class: "notice-pill", text: a.top.model_name + " " + fmt(a.top.weight, 3) }));
          pills.push(h("span", { class: "notice-pill", text: "平均 σ " + fmt(a.sigma, 2) }));
          setNotice("ok", [
            h("strong", { text: "下一轮建议已更新：第 " + newest.iteration_index + " 轮（" + newest.proposal_count + " 条）" }),
            h("div", { class: "notice-pills" }, pills),
          ]);
          addSystemMessage("已回填 R" + r.iteration_index + " 实测结果 → 生成 R" + newest.iteration_index + " 建议");
        } else {
          state.stage = "backfill";
          setNotice("ok", proposed.message || "已回填历史实测");
        }
        state.traceInfo = { kind: "round", round: state.round };
        render(); updateContextPreview();
      })
      .catch(function (e) { setNotice("error", "回填失败：" + e.message); })
      .then(function () { state.busy = false; renderCaseSwitcher(); if (state.trace) renderStage(); });
  }

  /* ---- Compact Traceability Strip ---- */
  function renderTrace() {
    var el = $("tracePanel");
    el.textContent = "";
    var info = state.traceInfo || (state.round !== null ? { kind: "round", round: state.round } : null);
    if (!info) return;
    var r = roundOf(info.round);
    var payload = null, crumbs = [], vals = [];

    if (info.kind === "candidate") {
      var c = (r && r.candidates.filter(function (x) { return x.proposal_id === info.candidate.proposal_id; })[0]) || info.candidate;
      payload = c;
      crumbs = ["R" + info.round, "#" + (c.candidate_index + 1), shortId(c.proposal_id)];
      vals = [
        ["预测", fmt(c.predicted_y, 2) + " ±" + fmt(c.uncertainty, 2)],
        ["采集分", fmt(c.acquisition_score, 3)],
        [observedLabel(), c.y_real === null ? "未回填" : fmt(c.y_real, 2)],
      ];
    } else if (info.kind === "model") {
      payload = info.model;
      crumbs = ["R" + info.round, info.model.model_name];
      vals = [["权重", fmt(info.model.weight, 4)], ["MAE", fmt(info.model.mae, 3)], ["样本", String(r ? r.training_size : "—")]];
    } else if (r) {
      payload = { iteration_index: r.iteration_index, run_id: r.run_id, run_kind: r.run_kind, state: r.state, training_size: r.training_size, proposal_count: r.proposal_count, observed_count: r.observed_count, best_error_after: r.best_error_after };
      crumbs = ["R" + r.iteration_index, shortId(r.run_id)];
      vals = [["类型", r.run_kind || "—"], ["训练", String(r.training_size)], ["最佳误差", fmt(r.best_error_after, 2)]];
    }

    el.appendChild(h("div", { class: "trace-row" },
      h("div", { class: "trace-left" },
        h("span", { class: "trace-badge", text: "溯源" }),
        h("span", { class: "trace-crumbs" }, crumbs.map(function (x, i) { return [i ? " › " : "", h("b", { text: x })]; })),
        h("span", { class: "trace-vals" }, vals.map(function (kv) { return h("span", {}, kv[0] + " ", h("strong", { text: kv[1] })); }))),
      payload ? h("button", {
        class: "btn btn-ghost btn-sm", type: "button",
        onclick: function () { state.showTraceJson = !state.showTraceJson; renderTrace(); },
        text: state.showTraceJson ? "隐藏 JSON" : "JSON",
      }) : null));

    if (payload && state.showTraceJson) {
      el.appendChild(h("pre", { text: JSON.stringify(payload, null, 2) }));
    }
  }

  /* ------------------------------------------------------------------- chat */
  function chatQuick() {
    var c = curCandidate();
    if (c) return ["为什么推荐这个候选？", "它有哪些风险？", "和本批其他候选相比优势在哪？"];
    return ["本轮建议的整体思路？", "对比 5 级逆向基准，AutoLab 优势在哪？", "上一轮模型权重变化说明什么？"];
  }
  function renderQuick() {
    var el = $("quick");
    el.textContent = "";
    chatQuick().forEach(function (q) {
      el.appendChild(h("button", { type: "button", disabled: state.chat.streaming, onclick: function () { askChat(q); }, text: q }));
    });
  }

  function updateContextPreview() {
    renderQuick();
    var chips = $("ctxChips");
    chips.textContent = "";
    var r = curRound(), c = curCandidate();
    if (!state.taskId || !r) return;
    chips.appendChild(h("span", { class: "tag" }, r.iteration_index === 0 ? "R0" : "第 " + r.iteration_index + " 轮"));
    chips.appendChild(h("span", { class: "tag " + (r.state === "open" ? "tag-open" : "tag-muted") }, r.state === "open" ? "待执行" : "已回填"));
    if (c) chips.appendChild(h("span", { class: "tag tag-open" }, "候选 #" + (c.candidate_index + 1)));
    chips.appendChild(simTag());
    var qs = "?round_index=" + r.iteration_index + (c ? "&candidate_id=" + encodeURIComponent(c.proposal_id) : "");
    var token = (updateContextPreview.token = (updateContextPreview.token || 0) + 1);
    api("/workspace/tasks/" + encodeURIComponent(state.taskId) + "/chat-context" + qs).then(function (data) {
      if (token === updateContextPreview.token) $("ctxText").textContent = data.text;
    }).catch(function () { /* preview only */ });
  }

  function chatLog() { return $("chatLog"); }
  function scrollChat() { var el = chatLog(); el.scrollTop = el.scrollHeight; }

  function renderMarkdown(text) {
    var frag = document.createDocumentFragment();
    var lines = String(text || "").split("\n");
    var list = null, para = [];
    function flushPara() { if (para.length) { var p = h("p", {}); inline(p, para.join(" ")); frag.appendChild(p); para = []; } }
    function inline(parent, str) {
      var re = /\[([^\]\n]+)\]\((https?:\/\/[^\s<>()]+)\)|\*\*[^*]+\*\*|`[^`]+`/g, last = 0, m;
      while ((m = re.exec(str))) {
        if (m.index > last) parent.appendChild(document.createTextNode(str.slice(last, m.index)));
        var tok = m[0];
        if (m[2]) {
          try {
            var url = new URL(m[2]);
            if ((url.protocol === "https:" || url.protocol === "http:") && !url.username && !url.password) {
              parent.appendChild(h("a", { href: url.href, target: "_blank", rel: "noopener noreferrer", text: m[1] }));
            } else {
              parent.appendChild(document.createTextNode(tok));
            }
          } catch (e) {
            parent.appendChild(document.createTextNode(tok));
          }
        } else {
          parent.appendChild(tok.charAt(0) === "`" ? h("code", { text: tok.slice(1, -1) }) : h("strong", { text: tok.slice(2, -2) }));
        }
        last = m.index + tok.length;
      }
      if (last < str.length) parent.appendChild(document.createTextNode(str.slice(last)));
    }
    lines.forEach(function (line) {
      var li = /^\s*[-*]\s+(.*)$/.exec(line);
      if (li) {
        flushPara();
        if (!list) { list = h("ul", {}); frag.appendChild(list); }
        var item = h("li", {}); inline(item, li[1]); list.appendChild(item);
      } else if (!line.trim()) { flushPara(); list = null; }
      else { list = null; para.push(line.trim()); }
    });
    flushPara();
    return frag;
  }

  function renderChatMessages() {
    var log = chatLog();
    log.textContent = "";
    if (!state.chat.messages.length) {
      log.appendChild(h("div", { class: "chat-empty", text: "选中轮次或候选，直接提问" }));
    }
    state.chat.messages.forEach(function (m) { log.appendChild(messageEl(m)); });
    scrollChat();
  }
  function messageEl(m) {
    var el = h("div", { class: "msg " + m.role + (m.error ? " err" : "") });
    if (m.role === "user") {
      el.appendChild(h("div", { text: m.text }));
      if (m.ctx) el.appendChild(h("span", { class: "ctx-note", text: m.ctx }));
    } else if (m.role === "system") {
      el.textContent = m.text;
    } else {
      m.bodyEl = h("div", { class: m.pending ? "cursor" : "" });
      m.bodyEl.appendChild(renderMarkdown(m.text));
      m.statusEl = h("div", { class: "thinking", hidden: !m.pending || !!m.text, text: m.status || "思考中…" });
      el.appendChild(m.statusEl);
      el.appendChild(m.bodyEl);
      m.permissionEl = h("div", {});
      renderPermissions(m);
      el.appendChild(m.permissionEl);
      if (m.note) el.appendChild(h("span", { class: "ctx-note", text: m.note }));
      m.el = el;
    }
    return el;
  }
  function renderPermissions(message) {
    if (!message.permissionEl) return;
    message.permissionEl.textContent = "";
    (message.permissions || []).forEach(function (request) {
      var disabled = !message.pending || !!request.decision || request.saving;
      function decide(allow) {
        request.saving = true;
        request.error = "";
        renderPermissions(message);
        api("/workspace/chat/permission", {
          method: "POST", body: { chat_id: message.chatId, permission_id: request.id, allow: allow },
        }).then(function () {
          request.decision = allow ? "已允许本次操作" : "已拒绝";
        }).catch(function (error) { request.error = error.message; }).finally(function () {
          request.saving = false;
          renderPermissions(message);
        });
      }
      var details = Object.keys(request.details || {}).length ? JSON.stringify(request.details, null, 2) : "";
      var rawInput = (request.details || {}).rawInput;
      var label = rawInput && rawInput.BypassSandbox === true ? "请求在沙箱外执行" : "请求授权";
      message.permissionEl.appendChild(h("div", { class: "chat-permission" },
        h("strong", { text: label }), h("p", { text: request.title }),
        details ? h("pre", { text: details }) : null,
        request.decision ? h("span", { text: request.decision }) : h("div", { class: "chat-permission-actions" },
          h("button", { class: "btn btn-primary btn-sm", type: "button", disabled: disabled,
            text: "允许本次", onclick: function () { decide(true); } }),
          h("button", { class: "btn btn-ghost btn-sm", type: "button", disabled: disabled,
            text: "拒绝", onclick: function () { decide(false); } })),
        request.error ? h("p", { role: "alert", text: request.error }) : null));
    });
  }

  function addSystemMessage(text) {
    state.chat.messages.push({ role: "system", text: text });
    renderChatMessages();
  }

  function askChat(question) {
    $("chatInput").value = question;
    sendChat();
  }

  function sendChat() {
    var input = $("chatInput");
    var text = input.value.trim();
    if (!text || state.chat.streaming) return;
    if (!state.taskId) { setNotice("error", "请先新建或选择一个会话"); return; }
    var r = curRound(), c = curCandidate();
    var ctxLabel = r ? ((r.iteration_index === 0 ? "R0" : "第 " + r.iteration_index + " 轮") + (c ? " · #" + (c.candidate_index + 1) : "") + " · " + observedLabel()) : "";
    input.value = "";
    var assistant = { role: "assistant", text: "", pending: true, status: "连接 agy…", chatId: state.chat.id, permissions: [] };
    rememberChat(state.taskId, assistant.chatId);
    state.chat.messages.push({ role: "user", text: text, ctx: ctxLabel }, assistant);
    renderChatMessages();
    setStreaming(true);
    var controller = new AbortController();
    state.chat.controller = controller;
    var body = { chat_id: state.chat.id, task_id: state.taskId, round_index: r ? r.iteration_index : null, candidate_id: c ? c.proposal_id : null, message: text, interactive_permissions: true };
    fetch("/workspace/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal: controller.signal })
      .then(function (res) {
        if (!res.ok) return res.text().then(function (t) { var d; try { d = JSON.parse(t).detail; } catch (e) { d = t; } throw new Error(d || ("HTTP " + res.status)); });
        return readSse(res, function (ev) { handleChatEvent(assistant, ev); });
      })
      .catch(function (e) {
        if (e.name === "AbortError") { assistant.text += (assistant.text ? "\n\n" : "") + "（已停止）"; return; }
        assistant.error = true; assistant.text = "出错了：" + e.message;
      })
      .then(function () {
        assistant.pending = false;
        if (state.chat.id !== assistant.chatId) return;
        setStreaming(false);
        state.chat.controller = null;
        renderChatMessages();
        refreshChatStatus();
        fetchChatMenu(state.taskId).catch(function () { /* refreshed when reopened */ });
      });
  }

  function readSse(res, onEvent) {
    var reader = res.body.getReader(), decoder = new TextDecoder(), buf = "";
    function pump() {
      return reader.read().then(function (chunk) {
        if (chunk.done) return;
        buf += decoder.decode(chunk.value, { stream: true });
        var idx;
        while ((idx = buf.indexOf("\n\n")) >= 0) {
          var raw = buf.slice(0, idx); buf = buf.slice(idx + 2);
          raw.split("\n").forEach(function (line) {
            if (line.indexOf("data:") !== 0) return;
            try { onEvent(JSON.parse(line.slice(5).trim())); } catch (e) { /* ignore malformed */ }
          });
        }
        return pump();
      });
    }
    return pump();
  }

  function handleChatEvent(msg, ev) {
    if (ev.type === "context") { $("ctxText").textContent = ev.text; state.chat.context = ev.text; return; }
    if (ev.type === "quiet") {
      msg.status = ev.message;
      if (msg.statusEl) { msg.statusEl.hidden = false; msg.statusEl.textContent = ev.message; }
      return;
    }
    if (ev.type === "status") { msg.status = ev.message; if (msg.statusEl) msg.statusEl.textContent = ev.message; return; }
    if (ev.type === "thought") { msg.status = "思考中…"; if (msg.statusEl && !msg.text) { msg.statusEl.hidden = false; msg.statusEl.textContent = "思考中…"; } return; }
    if (ev.type === "tool") {
      if (ev.status === "in_progress" && (ev.kind === "search" || / on Web$/.test(ev.title || ""))) {
        msg.status = "正在检索公开来源…";
        if (msg.statusEl && !msg.text) { msg.statusEl.hidden = false; msg.statusEl.textContent = msg.status; }
      }
      return;
    }
    if (ev.type === "permission_request") {
      msg.permissions.push(ev);
      if (msg.statusEl) msg.statusEl.hidden = true;
      renderPermissions(msg);
      scrollChat();
      return;
    }
    if (ev.type === "permission_denied") { msg.note = (msg.note || "") + "（已拒绝工具调用：" + ev.title + "）"; return; }
    if (ev.type === "text") {
      msg.text += ev.text;
      if (msg.statusEl) msg.statusEl.hidden = true;
      if (msg.bodyEl) { msg.bodyEl.textContent = ""; msg.bodyEl.appendChild(renderMarkdown(msg.text)); msg.bodyEl.classList.add("cursor"); }
      scrollChat();
      return;
    }
    if (ev.type === "error") { msg.error = true; msg.text = (msg.text ? msg.text + "\n\n" : "") + "出错了：" + ev.message; return; }
    if (ev.type === "done") msg.pending = false;
  }

  function setStreaming(on) {
    state.chat.streaming = on;
    $("chatSend").disabled = on;
    $("chatStop").hidden = !on;
    $("chatInput").disabled = on;
    $("chatHistory").disabled = on;
    renderQuick();
    if (!on) $("chatInput").focus();
  }

  function refreshChatStatus() {
    return api("/workspace/chat/status").then(function (st) {
      var pill = $("chatStatus");
      if (!st.binary_found) { pill.dataset.state = "down"; pill.textContent = "未找到 agy"; return; }
      pill.dataset.state = st.running ? "ready" : "unknown";
      pill.textContent = st.running ? "已连接" : "待启动";
    }).catch(function () { var pill = $("chatStatus"); pill.dataset.state = "down"; pill.textContent = "不可用"; });
  }

  function warmChat() {
    var pill = $("chatStatus");
    pill.dataset.state = "warming"; pill.textContent = "启动中…";
    api("/workspace/chat/warmup", { method: "POST", body: { chat_id: state.chat.id } }).then(function (res) {
      if (res.ok) { pill.dataset.state = "ready"; pill.textContent = "已连接"; }
      else { pill.dataset.state = "down"; pill.textContent = "不可用"; pill.title = res.error || ""; }
    }).catch(function () { pill.dataset.state = "down"; pill.textContent = "不可用"; });
  }

  function rememberChat(taskId, chatId) {
    try { localStorage.setItem("autolab.ws.chat." + taskId, chatId || "new"); } catch (e) { /* ignore */ }
  }

  function fetchChatMenu(taskId) {
    var menu = $("chatHistory");
    var sessions = Array.from($("sessionSelect").options);
    var current = sessions.find(function (option) { return option.value === taskId; });
    var others = sessions.filter(function (option) { return option.value !== taskId; });
    return Promise.allSettled([current].concat(others).map(function (option) {
      return api("/workspace/chat/history?task_id=" + encodeURIComponent(option.value)).then(function (data) {
        return { taskId: option.value, label: option === current ? "当前实验" : option.textContent, chats: data.chats };
      });
    })).then(function (results) {
      if (taskId !== state.taskId) return [];
      menu.textContent = "";
      menu.appendChild(h("option", { value: "", text: "对话历史" }));
      results.forEach(function (result) {
        if (result.status !== "fulfilled" || !result.value.chats.length) return;
        var group = result.value;
        menu.appendChild(h("optgroup", { label: group.label }, group.chats.map(function (chat) {
          return h("option", { value: chat.chat_id, "data-task-id": group.taskId, text: chat.title });
        })));
      });
      if (results.some(function (result) { return result.status === "rejected"; })) {
        menu.appendChild(h("option", { disabled: true, text: "部分对话加载失败，请刷新重试" }));
      } else if (menu.options.length === 1) {
        menu.appendChild(h("option", { disabled: true, text: "暂无对话" }));
      }
      var currentChats = results[0].status === "fulfilled" ? results[0].value.chats : [];
      menu.value = currentChats.some(function (chat) { return chat.chat_id === state.chat.id; }) ? state.chat.id : "";
      return currentChats;
    });
  }

  function openChat(chatId) {
    var taskId = state.taskId;
    if (state.chat.controller) state.chat.controller.abort();
    var key = chatId || newChatId();
    state.chat.id = key;
    state.chat.controller = null;
    state.chat.messages = [];
    $("chatHistory").value = chatId;
    renderChatMessages();
    if (!chatId) {
      rememberChat(taskId, "");
      setStreaming(false);
      if (taskId) warmChat();
      return Promise.resolve();
    }
    setStreaming(true);
    $("chatStop").hidden = true;
    var pill = $("chatStatus");
    pill.dataset.state = "warming";
    pill.textContent = "加载对话…";
    return api("/workspace/chat/history/" + encodeURIComponent(chatId) + "?task_id=" + encodeURIComponent(taskId)).then(function (data) {
      if (state.chat.id !== key || state.taskId !== taskId) return;
      state.chat.messages = data.messages;
      rememberChat(taskId, chatId);
    }).catch(function (error) {
      if (state.chat.id === key && state.taskId === taskId) addSystemMessage("读取对话失败：" + error.message);
    }).then(function () {
      if (state.chat.id !== key || state.taskId !== taskId) return;
      setStreaming(false);
      renderChatMessages();
      refreshChatStatus();
    });
  }

  function restoreChatForTask(taskId, preferredChatId) {
    if (state.chat.controller) state.chat.controller.abort();
    state.chat.id = newChatId();
    state.chat.controller = null;
    state.chat.messages = [];
    renderChatMessages();
    setStreaming(true);
    $("chatStop").hidden = true;
    var key = state.chat.id;
    return fetchChatMenu(taskId).then(function (chats) {
      if (state.chat.id !== key || state.taskId !== taskId) return;
      if (preferredChatId) return openChat(preferredChatId);
      var saved = null;
      try { saved = localStorage.getItem("autolab.ws.chat." + taskId); } catch (e) { /* ignore */ }
      var chosen = chats.find(function (chat) { return chat.chat_id === saved; });
      return openChat(saved === "new" ? "" : (chosen || chats[0] || {}).chat_id || "");
    }).catch(function (error) {
      if (state.chat.id !== key || state.taskId !== taskId) return;
      setStreaming(false);
      addSystemMessage("对话列表读取失败：" + error.message);
    });
  }

  function resetChat() { openChat(""); }

  /* -------------------------------------------------------------- bootstrap */
  function createSession(caseId) {
    if (state.busy) return;
    var cid = typeof caseId === "string" && caseId ? caseId : (state.activeCaseId || state.featuredCaseId);
    state.activeCaseId = cid;
    state.busy = true;
    renderCaseSwitcher();
    $("newSessionBtn").disabled = true;
    var empty = $("emptyStartBtn"); if (empty) empty.disabled = true;
    stopPlay();
    var caseObj = state.cases.filter(function (c) { return c.case_id === cid; })[0];
    setNotice("busy", "正在启动 " + (caseObj ? caseObj.short_name : cid) + " 实测闭环会话…");
    return api("/workspace/sessions", { method: "POST", body: { case_id: cid } })
      .then(function (res) { return loadSessions(res.task_id).then(function () { return selectTask(res.task_id, { stage: "candidates" }); }); })
      .then(function () {
        var last = latestRound();
        setNotice("ok", (caseObj ? caseObj.short_name + " " : "") + "会话已创建：第 1 轮 " + (last ? last.proposal_count : 0) + " 条待执行建议");
      })
      .catch(function (e) { setNotice("error", "创建失败：" + e.message); })
      .then(function () { state.busy = false; $("newSessionBtn").disabled = false; if (empty) empty.disabled = false; renderCaseSwitcher(); });
  }

  function init() {
    $("newSessionBtn").addEventListener("click", function () { createSession(); });
    $("emptyStartBtn").addEventListener("click", function () { createSession(state.featuredCaseId); });
    $("sessionSelect").addEventListener("change", function (e) { stopPlay(); selectTask(e.target.value).then(function () { setNotice(null); }); });
    $("prevRound").addEventListener("click", function () { stepRound(-1); });
    $("nextRound").addEventListener("click", function () { stepRound(1); });
    $("playBtn").addEventListener("click", togglePlay);
    $("toggleBaseline").addEventListener("change", function () { if (state.trace) renderConvergence(); });
    $("chatForm").addEventListener("submit", function (e) { e.preventDefault(); sendChat(); });
    $("chatInput").addEventListener("keydown", function (e) { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); sendChat(); } });
    $("chatStop").addEventListener("click", function () { if (state.chat.controller) state.chat.controller.abort(); });
    $("chatReset").addEventListener("click", resetChat);
    $("chatHistory").addEventListener("change", function (event) {
      var option = event.target.selectedOptions[0];
      var taskId = option.dataset.taskId;
      if (!taskId || taskId === state.taskId) { openChat(option.value); return; }
      stopPlay();
      selectTask(taskId, { chatId: option.value }).then(function () { setNotice(null); })
        .catch(function (error) { setNotice("error", "打开对话失败：" + error.message); });
    });
    refreshChatStatus();
    var reqCase = new URLSearchParams(location.search).get("case");
    Promise.all([loadCases(), loadSessions()]).then(function (results) {
      var pick = results[1];
      if (reqCase && state.cases.some(function (c) { return c.case_id === reqCase && c.available; })) {
        state.activeCaseId = reqCase;
        var match = state.sessions.filter(function (s) { return !s.archived && s.case_id === reqCase; })[0];
        if (match) return selectTask(match.task_id);
        return createSession(reqCase);
      }
      if (!pick) { $("empty").hidden = false; return; }
      return selectTask(pick);
    }).catch(function (e) { setNotice("error", "加载失败：" + e.message); });
  }

  init();
})();
