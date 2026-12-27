(function () {
  "use strict";

  const state = { data: null, today: localDate(new Date()), applied: new Set() };
  const elements = {
    headerUpdated: document.getElementById("header-updated"),
    disclaimer: document.getElementById("disclaimer"),
    timeline: document.getElementById("timeline"),
    empty: document.getElementById("empty-state"),
    resultCount: document.getElementById("result-count"),
    search: document.getElementById("search"),
    season: document.getElementById("season"),
    batch: document.getElementById("batch"),
    status: document.getElementById("status"),
    position: document.getElementById("position"),
    referral: document.getElementById("has-referral"),
    applied: document.getElementById("only-applied"),
    reset: document.getElementById("reset"),
    emptyReset: document.getElementById("empty-reset"),
    emptyTitle: document.getElementById("empty-title"),
    emptyMessage: document.getElementById("empty-message"),
    copyCalendar: document.getElementById("copy-calendar"),
    feedback: document.getElementById("action-feedback"),
    appliedCount: document.getElementById("applied-count"),
    total: document.getElementById("stat-total"),
    active: document.getElementById("stat-active"),
    upcoming: document.getElementById("stat-upcoming"),
    ended: document.getElementById("stat-ended")
  };

  function localDate(value) {
    if (typeof value === "string") {
      const parts = value.split("-").map(Number);
      return new Date(parts[0], parts[1] - 1, parts[2]);
    }
    return new Date(value.getFullYear(), value.getMonth(), value.getDate());
  }

  function dateText(value) {
    return value ? value.replace(/-/g, ".") : "长期";
  }

  function dateValue(value) {
    return localDate(value).getTime();
  }

  function loadApplied() {
    try {
      const value = window.localStorage.getItem("spring-calendar:applied");
      const ids = JSON.parse(value || "[]");
      return new Set(Array.isArray(ids) ? ids.filter(function (id) { return typeof id === "string"; }) : []);
    } catch (error) {
      return new Set();
    }
  }

  function saveApplied() {
    try {
      window.localStorage.setItem("spring-calendar:applied", JSON.stringify(Array.from(state.applied)));
    } catch (error) {
      // 隐私模式或存储空间受限时静默降级为当前页面内存状态。
    }
  }

  function isApplied(companyId) {
    return state.applied.has(companyId);
  }

  function getStatus(company) {
    const start = localDate(company.start_date);
    const end = company.end_date ? localDate(company.end_date) : null;
    if (state.today < start) return "upcoming";
    if (end && state.today > end) return "ended";
    return "ongoing";
  }

  function daysBetween(later, earlier) {
    return Math.round((later.getTime() - earlier.getTime()) / 86400000);
  }

  function countdown(company, status) {
    if (status === "upcoming") return `${daysBetween(localDate(company.start_date), state.today)} 天后开始`;
    if (status === "ended") return `已结束 ${daysBetween(state.today, localDate(company.end_date || company.start_date))} 天`;
    if (!company.end_date) return "招满即止";
    return `还剩 ${daysBetween(localDate(company.end_date), state.today)} 天截止`;
  }

  function escapeHtml(value) {
    return String(value == null ? "" : value).replace(/[&<>'"]/g, function (char) {
      return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;" })[char];
    });
  }

  function tagList(values, className) {
    return (values || []).map(function (value) {
      return `<span class="tag ${className || ""}">${escapeHtml(value)}</span>`;
    }).join("");
  }

  function statusLabel(company, status) {
    if (status === "ongoing" && !company.end_date) return "进行中 · 招满即止";
    return { ongoing: "进行中", upcoming: "即将开始", ended: "已结束" }[status];
  }

  function renderEvents(company) {
    return (company.events || []).map(function (event) {
      return `<li><time>${escapeHtml(event.date.slice(5))}</time>${escapeHtml(event.title)}</li>`;
    }).join("");
  }

  function renderCard(company) {
    const status = getStatus(company);
    const applied = isApplied(company.id);
    const referral = company.referral_code || "";
    const cities = (company.cities || []).join("、") || "城市未提供";
    const apply = company.apply_url ? `<a class="text-link" href="${escapeHtml(company.apply_url)}" target="_blank" rel="noopener">去投递 ↗</a>` : "";
    const source = company.source_url ? `<a class="source-link" href="${escapeHtml(company.source_url)}" target="_blank" rel="noopener">来源：${escapeHtml(company.source_type)} ↗</a>` : "";
    const referralBlock = referral
      ? `<div class="referral-code"><code>${escapeHtml(referral)}</code><button class="copy-code" type="button" data-code="${escapeHtml(referral)}" aria-label="复制 ${escapeHtml(company.company)} 的内推码">复制</button></div>${company.referral_note ? `<p class="referral-note">${escapeHtml(company.referral_note)}</p>` : ""}`
      : `<p class="no-referral">暂未收集到内推码</p>`;
    return `<article class="company-card status-${status}${applied ? " is-applied" : ""}">
      <div class="card-top"><div><h3>${escapeHtml(company.company)}</h3><span class="industry">${escapeHtml(company.industry)}</span>${applied ? '<span class="applied-badge">已投</span>' : ""}</div><span class="status-badge">${statusLabel(company, status)}</span></div>
      <div class="tags">${tagList([company.season, company.batch], "category-tag")}</div>
      <div class="date-row"><span class="date-range">${escapeHtml(dateText(company.start_date))} <b>至</b> ${escapeHtml(dateText(company.end_date))}</span><span class="countdown">${countdown(company, status)}</span></div>
      <div class="detail"><strong>岗位</strong><div class="tags">${tagList(company.positions, "position-tag") || "<span>未提供</span>"}</div></div>
      <div class="detail"><strong>城市</strong><span>${escapeHtml(cities)}</span></div>
      <div class="referral"><strong>内推码</strong>${referralBlock}</div>
      ${(company.events || []).length ? `<ul class="events">${renderEvents(company)}</ul>` : ""}
      <div class="card-links"><button class="apply-toggle" type="button" data-company-id="${escapeHtml(company.id)}" aria-pressed="${applied}">${applied ? "已投 ✓" : "标记已投"}</button><a class="calendar-link" href="ics/${encodeURIComponent(company.id)}.ics" download aria-label="把 ${escapeHtml(company.company)} 加入日历">加入日历</a>${apply}${source}</div>
      ${company.note ? `<p class="note">${escapeHtml(company.note)}</p>` : ""}
      <p class="card-updated">更新于 ${escapeHtml(company.updated_at || "")}</p>
    </article>`;
  }

  function sortCompanies(companies) {
    const rank = { ongoing: 0, upcoming: 1, ended: 2 };
    return companies.slice().sort(function (a, b) {
      const statusA = getStatus(a); const statusB = getStatus(b);
      if (rank[statusA] !== rank[statusB]) return rank[statusA] - rank[statusB];
      if (statusA === "ongoing") {
        if (!a.end_date && b.end_date) return 1;
        if (a.end_date && !b.end_date) return -1;
        return (a.end_date ? dateValue(a.end_date) : Infinity) - (b.end_date ? dateValue(b.end_date) : Infinity);
      }
      if (statusA === "upcoming") return dateValue(b.start_date) - dateValue(a.start_date);
      return dateValue(b.start_date) - dateValue(a.start_date);
    });
  }

  function filteredCompanies() {
    const keyword = elements.search.value.trim().toLowerCase();
    return state.data.companies.filter(function (company) {
      const searchable = [company.company, company.industry, company.referral_code, ...(company.positions || []), ...(company.cities || [])].join(" ").toLowerCase();
      return (!keyword || searchable.includes(keyword)) && (!elements.season.value || company.season === elements.season.value) && (!elements.batch.value || company.batch === elements.batch.value) && (!elements.status.value || getStatus(company) === elements.status.value) && (!elements.position.value || (company.positions || []).includes(elements.position.value)) && (!elements.referral.checked || Boolean(company.referral_code)) && (!elements.applied.checked || isApplied(company.id));
    });
  }

  function updateEmptyState(isEmpty) {
    if (!isEmpty) return;
    const hasSpringData = state.data.companies.some(function (company) { return company.season === "春招"; });
    const specialSpringEmpty = elements.season.value === "春招" && !hasSpringData;
    elements.emptyTitle.textContent = specialSpringEmpty ? "2027 春招正式批尚未大规模官宣" : "没有符合条件的记录";
    elements.emptyMessage.textContent = specialSpringEmpty
      ? "目前收录的是 2027 届秋招/提前批与暑期实习信息。春招公告发布后会第一时间更新，也欢迎通过 Issue 投稿。"
      : "试试调整关键词或清除筛选条件。";
    elements.emptyReset.textContent = specialSpringEmpty ? "查看全部方向" : "重置筛选";
  }

  function render() {
    const companies = sortCompanies(filteredCompanies());
    elements.timeline.innerHTML = companies.map(renderCard).join("");
    elements.empty.hidden = companies.length > 0;
    updateEmptyState(companies.length === 0);
    const appliedCount = state.data.companies.filter(function (company) { return isApplied(company.id); }).length;
    elements.resultCount.textContent = `显示 ${companies.length} 条`;
    elements.appliedCount.textContent = `已投 ${appliedCount} 家`;
    document.querySelectorAll(".copy-code").forEach(function (button) {
      button.addEventListener("click", function () { copyText(button.dataset.code, button); });
    });
    document.querySelectorAll(".apply-toggle").forEach(function (button) {
      button.addEventListener("click", function () {
        const companyId = button.dataset.companyId;
        if (isApplied(companyId)) state.applied.delete(companyId);
        else state.applied.add(companyId);
        saveApplied();
        render();
      });
    });
  }

  function updateStats() {
    const counts = { ongoing: 0, upcoming: 0, ended: 0 };
    state.data.companies.forEach(function (company) { counts[getStatus(company)] += 1; });
    elements.total.textContent = state.data.companies.length;
    elements.active.textContent = counts.ongoing;
    elements.upcoming.textContent = counts.upcoming;
    elements.ended.textContent = counts.ended;
  }

  function populatePositions() {
    const positions = [];
    const seen = new Set();
    state.data.companies.forEach(function (company) {
      (company.positions || []).forEach(function (position) {
        if (!seen.has(position)) { seen.add(position); positions.push(position); }
      });
    });
    positions.forEach(function (position) {
      const option = document.createElement("option");
      option.value = position;
      option.textContent = position;
      elements.position.appendChild(option);
    });
  }

  function restoreFiltersFromUrl() {
    const params = new URLSearchParams(window.location.search);
    elements.search.value = params.get("q") || "";
    ["season", "batch", "status"].forEach(function (name) {
      const value = params.get(name) || "";
      const control = elements[name];
      control.value = Array.from(control.options).some(function (option) { return option.value === value; }) ? value : "";
    });
    const position = params.get("pos") || "";
    elements.position.value = Array.from(elements.position.options).some(function (option) { return option.value === position; }) ? position : "";
    elements.referral.checked = params.get("ref") === "1";
    elements.applied.checked = params.get("applied") === "1";
  }

  function updateUrlFromFilters() {
    const url = new URL(window.location.href);
    const values = {
      q: elements.search.value.trim(),
      season: elements.season.value,
      batch: elements.batch.value,
      status: elements.status.value,
      ref: elements.referral.checked ? "1" : "",
      pos: elements.position.value,
      applied: elements.applied.checked ? "1" : ""
    };
    Object.keys(values).forEach(function (key) {
      if (values[key]) url.searchParams.set(key, values[key]);
      else url.searchParams.delete(key);
    });
    history.replaceState(null, "", `${url.pathname}${url.search}${url.hash}`);
  }

  function handleFilterChange() {
    updateUrlFromFilters();
    render();
  }

  function showFeedback(message, target) {
    if (target) {
      const original = target.textContent;
      target.textContent = "已复制";
      setTimeout(function () { target.textContent = original; }, 1600);
    } else {
      elements.feedback.textContent = message;
      setTimeout(function () { elements.feedback.textContent = ""; }, 2600);
    }
  }

  function copyText(text, target, message) {
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(function () { showFeedback(message || "", target); }).catch(function () { fallbackCopy(text, target, message); });
    } else fallbackCopy(text, target, message);
  }

  function fallbackCopy(text, target, message) {
    const input = document.createElement("textarea");
    input.value = text; input.setAttribute("readonly", ""); input.style.position = "fixed"; input.style.opacity = "0";
    document.body.appendChild(input); input.select();
    try { document.execCommand("copy"); showFeedback(message || "", target); } catch (error) { showFeedback("复制失败，请手动复制"); }
    document.body.removeChild(input);
  }

  function reset() {
    elements.search.value = ""; elements.season.value = ""; elements.batch.value = ""; elements.status.value = ""; elements.position.value = ""; elements.referral.checked = false; elements.applied.checked = false;
    updateUrlFromFilters();
    render();
  }

  function freshnessText(updatedAt) {
    const days = daysBetween(state.today, localDate(updatedAt));
    if (days === 0) return "今日更新";
    if (days > 0) return `${days} 天前`;
    return `${Math.abs(days)} 天后更新`;
  }

  function init(data) {
    state.data = data;
    state.applied = loadApplied();
    populatePositions();
    restoreFiltersFromUrl();
    elements.headerUpdated.textContent = `数据更新于 ${data.meta.updated_at}（${freshnessText(data.meta.updated_at)}）`;
    elements.disclaimer.textContent = data.meta.disclaimer;
    updateStats(); render();
    [elements.search, elements.season, elements.batch, elements.status, elements.position, elements.referral, elements.applied].forEach(function (element) { element.addEventListener("input", handleFilterChange); element.addEventListener("change", handleFilterChange); });
    elements.reset.addEventListener("click", reset); elements.emptyReset.addEventListener("click", reset);
    elements.copyCalendar.addEventListener("click", function () {
      if (window.location.protocol === "file:") { showFeedback("请部署后再用"); return; }
      copyText(new URL("calendar.ics", window.location.href).href, null, "订阅链接已复制");
    });
  }

  if (window.__SPRING_DATA__) init(window.__SPRING_DATA__);
  else fetch("data.json").then(function (response) { return response.json(); }).then(init).catch(function () {
    elements.timeline.innerHTML = '<p class="load-error">数据加载失败，请刷新页面重试。</p>';
  });

  if ("serviceWorker" in navigator && location.protocol.startsWith("http")) {
    window.addEventListener("load", function () {
      navigator.serviceWorker.register("./sw.js").catch(function () {});
    });
  }
}());
