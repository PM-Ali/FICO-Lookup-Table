/* governance-v2.js — Platform Governance audit trail table logic
   Expects global: EVENTS (from audit_data.js) */

(function () {
  'use strict';

  // ── State ──
  let sortKey = 'time';
  let sortDir = -1;
  let currentPage = 1;

  // ── DOM refs ──
  const $ = id => document.getElementById(id);

  // ── Populate dropdown filters dynamically ──
  function populateFilters() {
    const unique = (key) => [...new Set(EVENTS.map(e => e[key]))].sort((a, b) => String(a).localeCompare(String(b)));

    const fillSelect = (id, values, allLabel) => {
      const sel = $(id);
      sel.innerHTML = '';
      const optAll = document.createElement('option');
      optAll.value = '';
      optAll.textContent = allLabel || 'All';
      sel.appendChild(optAll);
      values.forEach(v => {
        const o = document.createElement('option');
        o.value = v;
        o.textContent = v;
        sel.appendChild(o);
      });
    };

    fillSelect('filterEventType', unique('eventType'), 'All Types');
    fillSelect('filterOperation', unique('operation'), 'All Ops');
    fillSelect('filterUser', unique('user'), 'All Users');
    if ($('filterChannel')) fillSelect('filterChannel', unique('channel'), 'All');
  }

  // ── Fuzzy substring match ──
  function fuzzyMatch(query, text) {
    const lq = query.toLowerCase();
    const lt = text.toLowerCase();
    // simple substring first
    if (lt.includes(lq)) return true;
    // character-in-order fuzzy
    let qi = 0;
    for (let i = 0; i < lt.length && qi < lq.length; i++) {
      if (lt[i] === lq[qi]) qi++;
    }
    return qi === lq.length;
  }

  // ── Filter + sort ──
  function getFiltered() {
    const search = ($('searchInput').value || '').trim();
    const fET = $('filterEventType').value;
    const fTime = ($('filterTime').value || '').toLowerCase();
    const fOp = $('filterOperation').value;
    const fUser = $('filterUser').value;
    const fDetails = ($('filterDetails').value || '').toLowerCase();
    const fCh = $('filterChannel') ? $('filterChannel').value : '';

    let data = EVENTS.filter(e => {
      // global search — fuzzy across all fields
      if (search) {
        const hay = e.eventType + ' ' + e.user + ' ' + e.operation + ' ' + e.details;
        if (!fuzzyMatch(search, hay)) return false;
      }
      if (fET && e.eventType !== fET) return false;
      if (fTime && !e.time.toLowerCase().includes(fTime)) return false;
      if (fOp && e.operation !== fOp) return false;
      if (fUser && e.user !== fUser) return false;
      if (fCh && e.channel !== fCh) return false;
      if (fDetails && !e.details.toLowerCase().includes(fDetails)) return false;
      return true;
    });

    data.sort((a, b) => {
      const va = a[sortKey];
      const vb = b[sortKey];
      if (sortKey === 'time') return va < vb ? -1 * sortDir : va > vb ? 1 * sortDir : 0;
      return String(va).localeCompare(String(vb)) * sortDir;
    });

    return data;
  }

  // ── Event badge class ──
  // Business-friendly labels: "Create Aggregation Feature", "Publish Feature Set", etc.
  function ebClass(eventType) {
    const t = eventType || '';
    if (/^(Create|Add|Upload)\b/i.test(t)) return 'eb-c';
    if (/^(Update|Set|Bulk Update)\b/i.test(t)) return 'eb-u';
    if (/^(Delete|Bulk Delete)\b/i.test(t)) return 'eb-d';
    if (/^Publish\b/i.test(t)) return 'eb-p';
    if (/^Archive\b/i.test(t)) return 'eb-a';
    if (/^(View|List|Check)\b/i.test(t)) return 'eb-r';
    if (/^(Toggle|Bulk Toggle)\b/i.test(t)) return 'eb-t';
    return 'eb-r';
  }

  // ── Render ──
  function render() {
    const filtered = getFiltered();
    const ps = parseInt($('pageSize').value) || 25;
    const total = filtered.length;
    const totalPages = Math.max(1, Math.ceil(total / ps));
    if (currentPage > totalPages) currentPage = totalPages;

    $('visibleCount').textContent = total;
    $('pageInfo').textContent = total ? 'Page ' + currentPage + ' of ' + totalPages : 'Page 0 of 0';
    $('prevBtn').disabled = currentPage <= 1;
    $('nextBtn').disabled = currentPage >= totalPages;

    const start = (currentPage - 1) * ps;
    const page = filtered.slice(start, start + ps);

    const body = $('auditBody');
    const empty = $('auditEmpty');

    if (!total) {
      body.innerHTML = '';
      empty.classList.remove('hidden');
      return;
    }
    empty.classList.add('hidden');

    body.innerHTML = page.map((e, i) => {
      const cls = ebClass(e.eventType);
      const opClass = e.operation.includes('(FAILED)') ? 'op op-fail' : 'op';
      // Channel badge styling
      const ch = e.channel || 'API';
      let chStyle = '';
      if (ch === 'UI') chStyle = 'background:rgba(102,229,197,.12);color:var(--fl-success)';
      else if (ch === 'API') chStyle = 'background:rgba(59,130,246,.12);color:var(--fl-info,#3b82f6)';
      else if (ch === 'System') chStyle = 'background:rgba(156,163,175,.12);color:var(--tx-secondary,#9ca3af)';
      else if (ch === 'Load Test') chStyle = 'background:rgba(251,191,36,.12);color:var(--fl-warning,#f59e0b)';
      const chBadge = '<span style="display:inline-block;font-size:11px;font-weight:600;padding:2px 8px;border-radius:8px;' + chStyle + '">' + escHTML(ch) + '</span>';
      return '<tr style="animation-delay:' + (i * 0.03) + 's">'
        + '<td><span class="eb ' + cls + '">' + escHTML(e.eventType) + '</span></td>'
        + '<td class="td-time" style="font-family:\'JetBrains Mono\',monospace;font-size:12px">' + escHTML(e.time) + '</td>'
        + '<td><span class="' + opClass + '">' + escHTML(e.operation) + '</span></td>'
        + '<td style="font-size:13px">' + escHTML(e.user) + '</td>'
        + '<td style="text-align:center">' + chBadge + '</td>'
        + '<td style="cursor:pointer;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:12px;color:var(--tx-primary)" title="' + escAttr(e.details) + '" onclick="toggleWrap(this)">' + escHTML(e.details) + '</td>'
        + '</tr>';
    }).join('');
  }

  function escHTML(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
  function escAttr(s) { return String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }

  // ── Toggle wrap on details column ──
  function toggleWrap(el) {
    if (el.style.whiteSpace === 'normal') {
      el.style.whiteSpace = 'nowrap';
      el.style.overflow = 'hidden';
      el.style.textOverflow = 'ellipsis';
      el.style.maxHeight = '';
    } else {
      el.style.whiteSpace = 'normal';
      el.style.overflow = 'visible';
      el.style.textOverflow = '';
      el.style.wordBreak = 'break-word';
      el.style.maxHeight = '200px';
      el.style.overflowY = 'auto';
    }
  }

  // ── Search autocomplete ──
  let acIndex = [];
  let acHighlight = -1;

  function buildACIndex() {
    const map = new Map(); // text -> tag
    EVENTS.forEach(e => {
      if (e.eventType) map.set(e.eventType, 'TYPE');
      if (e.operation) map.set(e.operation, 'OP');
      if (e.user) map.set(e.user, 'USER');
      // meaningful words from details (length > 4)
      if (e.details) {
        e.details.split(/\s+/).forEach(w => {
          const clean = w.replace(/[^a-zA-Z0-9_\-@.]/g, '');
          if (clean.length > 4 && !map.has(clean)) map.set(clean, 'DETAIL');
        });
      }
    });
    acIndex = [];
    map.forEach((tag, text) => acIndex.push({ text, tag }));
  }

  function showAC(query) {
    const ac = $('searchAC');
    if (!query || query.length < 2) { ac.innerHTML = ''; ac.style.display = 'none'; acHighlight = -1; return; }
    const lq = query.toLowerCase();
    const matches = [];
    for (let i = 0; i < acIndex.length && matches.length < 8; i++) {
      const idx = acIndex[i].text.toLowerCase().indexOf(lq);
      if (idx !== -1) matches.push({ ...acIndex[i], idx });
    }
    if (!matches.length) { ac.innerHTML = ''; ac.style.display = 'none'; acHighlight = -1; return; }

    acHighlight = -1;
    ac.style.display = 'block';
    ac.innerHTML = matches.map((m, i) => {
      const before = escHTML(m.text.slice(0, m.idx));
      const match = escHTML(m.text.slice(m.idx, m.idx + query.length));
      const after = escHTML(m.text.slice(m.idx + query.length));
      return '<div class="search-ac-item" data-idx="' + i + '">'
        + '<span class="ac-tag">' + m.tag + '</span> '
        + before + '<mark>' + match + '</mark>' + after
        + '</div>';
    }).join('');
  }

  function selectACItem(text) {
    const inp = $('searchInput');
    inp.value = text;
    $('searchAC').style.display = 'none';
    acHighlight = -1;
    currentPage = 1;
    render();
  }

  function initSearchAC() {
    const inp = $('searchInput');
    const ac = $('searchAC');

    inp.addEventListener('input', function () {
      showAC(this.value.trim());
      currentPage = 1;
      render();
    });

    inp.addEventListener('keydown', function (ev) {
      const items = ac.querySelectorAll('.search-ac-item');
      if (!items.length || ac.style.display === 'none') {
        if (ev.key === 'Enter') { currentPage = 1; render(); }
        return;
      }
      if (ev.key === 'ArrowDown') {
        ev.preventDefault();
        acHighlight = Math.min(acHighlight + 1, items.length - 1);
        items.forEach((el, i) => el.classList.toggle('active', i === acHighlight));
      } else if (ev.key === 'ArrowUp') {
        ev.preventDefault();
        acHighlight = Math.max(acHighlight - 1, 0);
        items.forEach((el, i) => el.classList.toggle('active', i === acHighlight));
      } else if (ev.key === 'Enter') {
        ev.preventDefault();
        if (acHighlight >= 0 && acHighlight < items.length) {
          // extract text (strip tag span)
          const raw = items[acHighlight].textContent;
          // tag is first word (TYPE/OP/USER/DETAIL) followed by space
          const tagEnd = raw.indexOf(' ');
          selectACItem(tagEnd >= 0 ? raw.slice(tagEnd + 1) : raw);
        } else {
          ac.style.display = 'none';
          currentPage = 1;
          render();
        }
      } else if (ev.key === 'Escape') {
        ac.style.display = 'none';
        acHighlight = -1;
      }
    });

    ac.addEventListener('click', function (ev) {
      const item = ev.target.closest('.search-ac-item');
      if (!item) return;
      const raw = item.textContent;
      const tagEnd = raw.indexOf(' ');
      selectACItem(tagEnd >= 0 ? raw.slice(tagEnd + 1) : raw);
    });

    document.addEventListener('click', function (ev) {
      if (!ac.contains(ev.target) && ev.target !== inp) {
        ac.style.display = 'none';
        acHighlight = -1;
      }
    });
  }

  // ── Sorting ──
  function sortBy(key) {
    if (sortKey === key) {
      sortDir = sortDir === 1 ? -1 : 1;
    } else {
      sortKey = key;
      sortDir = 1;
    }
    ['eventType', 'time', 'operation', 'user', 'channel', 'details'].forEach(k => {
      const el = $('sort-' + k);
      if (el) el.textContent = k === sortKey ? (sortDir === 1 ? '\u2191' : '\u2193') : '\u21D5';
    });
    render();
  }

  // ── Pagination ──
  function prevPage() {
    if (currentPage > 1) { currentPage--; render(); }
  }

  function nextPage() {
    const ps = parseInt($('pageSize').value) || 25;
    const tp = Math.ceil(getFiltered().length / ps);
    if (currentPage < tp) { currentPage++; render(); }
  }

  // ── Export CSV ──
  function exportCSV() {
    const data = getFiltered();
    const header = 'Event Type,Date/Time,Operation,User Name,Channel,What Changed';
    const rows = data.map(e =>
      '"' + e.eventType.replace(/"/g, '""') + '",'
      + '"' + e.time.replace(/"/g, '""') + '",'
      + '"' + e.operation.replace(/"/g, '""') + '",'
      + '"' + e.user.replace(/"/g, '""') + '",'
      + '"' + (e.channel || 'API').replace(/"/g, '""') + '",'
      + '"' + e.details.replace(/"/g, '""') + '"'
    );
    const csv = header + '\n' + rows.join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'audit-trail-' + new Date().toISOString().slice(0, 10) + '.csv';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    showToast('Exported ' + data.length + ' events to CSV', 'info');
  }

  // ── Theme toggle ──
  function toggleTheme() {
    const html = document.documentElement;
    const isDark = html.getAttribute('data-theme') === 'dark';
    html.setAttribute('data-theme', isDark ? 'light' : 'dark');
    $('themeIcon').className = isDark ? 'fi-light_mode fico-icon' : 'fi-dark_mode fico-icon';
    $('themeLabel').textContent = isDark ? 'Dark Mode' : 'Light Mode';
  }

  // ── Sidebar collapse ──
  function toggleSidebar() {
    const sb = document.querySelector('.sidebar');
    const mn = document.querySelector('.main');
    sb.classList.toggle('collapsed');
    const c = sb.classList.contains('collapsed');
    mn.style.marginLeft = c ? '52px' : '220px';
    $('collapseBtn').innerHTML = c
      ? '<i class="fi-arrow_menu_open fico-icon" id="collapseIcon"></i>'
      : '<i class="fi-arrow_menu_close fico-icon" id="collapseIcon"></i> Collapse';
  }

  // ── Toast ──
  let toastTmr;
  function showToast(msg, type) {
    type = type || 'info';
    const el = $('toast');
    const icon = type === 'warning' ? '&#9888;' : type === 'error' ? '&#10060;' : '&#8505;';
    el.innerHTML = icon + ' ' + escHTML(msg);
    el.className = 'toast show ' + type;
    clearTimeout(toastTmr);
    toastTmr = setTimeout(() => el.classList.remove('show'), 4000);
  }

  // ── Refresh: reload audit_data.js (server refreshes on its own timer) ──
  // NEVER clear existing data — table must stay visible throughout
  function refreshData() {
    var prevCount = (typeof EVENTS !== 'undefined') ? EVENTS.length : 0;

    // Just reload the data file — server keeps it fresh on its own timer
    var oldScript = document.querySelector('script[data-audit-reload]');
    if (oldScript) oldScript.remove();
    var s = document.createElement('script');
    s.setAttribute('data-audit-reload', 'true');
    s.src = 'audit_data.js?t=' + Date.now();
    s.onload = function() {
      var newCount = (typeof EVENTS !== 'undefined') ? EVENTS.length : 0;
      var added = newCount - prevCount;
      populateFilters();
      if (typeof buildACIndex === 'function') buildACIndex();
      currentPage = 1;
      render();
      // Update last refreshed timestamp
      var now = new Date();
      var months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
      var ts = months[now.getMonth()] + ' ' + now.getDate() + ', ' + now.getFullYear() + ' ' +
               String(now.getHours()).padStart(2,'0') + ':' + String(now.getMinutes()).padStart(2,'0');
      var el = document.getElementById('lastRefreshed');
      if (el) el.textContent = ts;
      var freshMsg = ' (Note: new events may take 2\u20133 min to appear in the data store)';
      if (added > 0) {
        showToast('Fetched ' + added + ' new events. Total: ' + newCount + '.' + freshMsg, 'success');
      } else if (added < 0) {
        showToast('Refreshed. ' + newCount + ' events loaded.' + freshMsg, 'success');
      } else {
        showToast(newCount + ' events up to date.' + freshMsg, 'info');
      }
    };
    s.onerror = function() { showToast('Data file reload failed. Table unchanged.', 'error'); };
    document.head.appendChild(s);
  }

  // ── Manual refresh: trigger server query then reload data ──
  function manualRefresh() {
    showToast('Fetching latest data from Raw Data Store...', 'info');
    fetch('/api/refresh')
      .then(function(resp) { return resp.json(); })
      .then(function() { refreshData(); })
      .catch(function() { refreshData(); }); // reload file anyway
  }

  // ── Apply filters (reset page, re-render) ──
  function applyFilters() {
    currentPage = 1;
    render();
  }

  // ── Init ──
  function init() {
    populateFilters();
    buildACIndex();
    initSearchAC();

    // Wire up column filter changes
    $('filterEventType').addEventListener('change', applyFilters);
    $('filterOperation').addEventListener('change', applyFilters);
    $('filterUser').addEventListener('change', applyFilters);
    if ($('filterChannel')) $('filterChannel').addEventListener('change', applyFilters);
    $('filterTime').addEventListener('input', applyFilters);
    $('filterDetails').addEventListener('input', applyFilters);
    $('pageSize').addEventListener('change', function () { currentPage = 1; render(); });

    // Set initial sort indicator
    ['eventType', 'time', 'operation', 'user', 'channel', 'details'].forEach(k => {
      const el = $('sort-' + k);
      if (el) el.textContent = k === sortKey ? (sortDir === 1 ? '\u2191' : '\u2193') : '\u21D5';
    });

    render();

    // Auto-refresh every 3 minutes (180s — data store has ~2-3 min commit delay)
    setInterval(function () {
      if (window.location.protocol !== 'file:') {
        refreshData();
      }
    }, 180000);
  }

  // Expose globals for onclick handlers in HTML
  window.sortBy = sortBy;
  window.prevPage = prevPage;
  window.nextPage = nextPage;
  window.exportCSV = exportCSV;
  window.toggleTheme = toggleTheme;
  window.toggleSidebar = toggleSidebar;
  window.showToast = showToast;
  window.toggleWrap = toggleWrap;
  window.refreshData = manualRefresh;
  window.applyFilters = applyFilters;

  // Boot
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
