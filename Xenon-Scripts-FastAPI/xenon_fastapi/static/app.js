(() => {
  'use strict';
  const API = '/api';
  let adminToken = null;
  let scripts = [];
  let signInStep = 1;

  const $ = (id) => document.getElementById(id);
  const tabs = [...document.querySelectorAll('.tab[data-tab]')];
  const panels = {
    scripts: $('tab-scripts'),
    discord: $('tab-discord'),
    suggestions: $('tab-suggestions')
  };
  const userBadge = $('userBadge');
  const userBadgeText = $('userBadgeText');
  const authToggleBtn = $('authToggleBtn');
  const adminLocked = $('adminLocked');
  const addScriptForm = $('addScriptForm');
  const signedInAs = $('signedInAs');
  const signInModal = $('signInModal');
  const signInForm = $('signInForm');
  const signInNote = $('signInNote');
  const scriptList = $('scriptList');
  const emptyState = $('emptyState');
  const scriptCount = $('scriptCount');
  const scriptSearch = $('scriptSearch');
  const suggestionForm = $('suggestionForm');
  const suggestionName = $('suggestionName');
  const suggestionType = $('suggestionType');
  const suggestionText = $('suggestionText');
  const suggestionCharCount = $('suggestionCharCount');
  const suggestionNote = $('suggestionNote');
  const suggestionSubmitBtn = $('suggestionSubmitBtn');
  const toastEl = $('toast');

  function showToast(message, type) {
    toastEl.textContent = message;
    toastEl.className = 'toast visible' + (type === 'error' ? ' error' : '');
    clearTimeout(showToast.timer);
    showToast.timer = setTimeout(() => toastEl.classList.remove('visible'), 2800);
  }
  function setNote(el, message, type) {
    el.textContent = message || '';
    el.className = 'form-note' + (type ? ' ' + type : '');
  }
  function escapeHtml(value) {
    return String(value ?? '').replace(/[&<>"']/g, ch => ({
      '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
    })[ch]);
  }
  async function api(path, options = {}) {
    const headers = { ...(options.headers || {}) };
    if (options.body && !(options.body instanceof FormData)) headers['Content-Type'] = 'application/json';
    if (adminToken) headers.Authorization = `Bearer ${adminToken}`;
    const response = await fetch(API + path, { ...options, headers });
    let data = {};
    try { data = await response.json(); } catch (_) {}
    if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
    return data;
  }
  function isAdmin() { return Boolean(adminToken); }
  function updateAuthUI() {
    const admin = isAdmin();
    userBadge.classList.toggle('signed-in', admin);
    userBadgeText.textContent = admin ? 'Admin signed in' : 'Not signed in';
    authToggleBtn.textContent = admin ? 'Sign out' : 'Sign in';
    adminLocked.classList.toggle('hidden', admin);
    addScriptForm.classList.toggle('visible', admin);
    signedInAs.textContent = admin ? 'Admin' : '';
  }
  function setActiveTab(name) {
    tabs.forEach(btn => {
      const active = btn.dataset.tab === name;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-selected', active ? 'true' : 'false');
    });
    Object.entries(panels).forEach(([key, panel]) => panel.classList.toggle('active', key === name));
    try { history.replaceState(null, '', '#' + name); } catch (_) {}
  }
  function initTabs() {
    tabs.forEach(btn => btn.addEventListener('click', () => setActiveTab(btn.dataset.tab)));
    const hash = (location.hash || '').slice(1).toLowerCase();
    if (panels[hash]) setActiveTab(hash);
  }
  function setSignInStep(step) {
    signInStep = step;
    const sub = $('signInStepSub'), label = $('signInLabel');
    const input = $('signInInput'), submit = $('signInSubmitBtn');
    setNote(signInNote, '');
    input.value = '';
    document.querySelectorAll('[data-step-dot]').forEach(dot => {
      const n = Number(dot.dataset.stepDot);
      dot.classList.toggle('active', n <= step);
      dot.classList.toggle('current', n === step);
    });
    if (step === 1) {
      sub.textContent = 'Step 1 of 2: Enter the admin keyword to continue.';
      label.textContent = 'Admin keyword'; input.type = 'text';
      input.placeholder = 'Enter admin keyword'; submit.textContent = 'Continue';
    } else {
      sub.textContent = 'Step 2 of 2: Enter the admin password.';
      label.textContent = 'Password'; input.type = 'password';
      input.placeholder = 'Enter password'; submit.textContent = 'Sign in';
    }
    setTimeout(() => input.focus(), 40);
  }
  function openSignInModal() {
    setSignInStep(1); signInModal.classList.add('visible');
    signInModal.setAttribute('aria-hidden', 'false'); document.body.classList.add('modal-open');
  }
  function closeSignInModal() {
    signInModal.classList.remove('visible'); signInModal.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('modal-open'); setNote(signInNote, ''); setSignInStep(1);
  }
  async function handleSignIn(value) {
    if (!value.trim()) { setNote(signInNote, 'Please enter the required value.', 'error'); return; }
    if (signInStep === 1) {
      // The keyword is only a first-step UX gate. The server verifies both values.
      window._xenonKeyword = value.trim();
      setSignInStep(2);
      return;
    }
    try {
      const result = await api('/admin/login', {
        method: 'POST',
        body: JSON.stringify({ keyword: window._xenonKeyword || '', password: value })
      });
      adminToken = result.access_token;
      window._xenonKeyword = '';
      updateAuthUI(); await loadScripts(); closeSignInModal();
      showToast('Signed in as admin.');
    } catch (err) {
      window._xenonKeyword = '';
      setNote(signInNote, err.message || 'Sign-in failed.', 'error');
      setSignInStep(1);
    }
  }
  async function signOut() {
    adminToken = null; updateAuthUI(); await loadScripts(); showToast('Signed out.');
  }
  function formatDate(value) {
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? '' : date.toLocaleDateString(undefined, {
      year: 'numeric', month: 'short', day: 'numeric'
    });
  }
  function filteredScripts() {
    const query = (scriptSearch.value || '').trim().toLowerCase();
    const ordered = [...scripts].sort((a,b) => new Date(b.created_at) - new Date(a.created_at));
    return query ? ordered.filter(s => [s.name,s.game,s.description,s.author].join(' ').toLowerCase().includes(query)) : ordered;
  }
  function renderScripts() {
    const list = filteredScripts();
    scriptCount.textContent = `${list.length} ${list.length === 1 ? 'script' : 'scripts'}`;
    if (!list.length) {
      scriptList.innerHTML = ''; emptyState.classList.add('visible');
      const q = scriptSearch.value.trim();
      emptyState.querySelector('.empty-title').textContent = q ? 'No matching scripts' : 'No scripts yet';
      emptyState.querySelector('.empty-sub').textContent = q ? 'Try a different search term.' : 'Scripts added by admins will show up here.';
      return;
    }
    emptyState.classList.remove('visible');
    scriptList.innerHTML = list.map(s => {
      const date = formatDate(s.created_at);
      const meta = `${escapeHtml(s.author || 'Admin')}${date ? ' · ' + escapeHtml(date) : ''}`;
      return `<article class="script-card" data-id="${escapeHtml(s.id)}">
        <div class="script-card-top"><div class="script-card-meta">
          <h3 class="script-name">${escapeHtml(s.name || 'Untitled')}</h3>
          ${s.game ? `<span class="script-game">${escapeHtml(s.game)}</span>` : ''}
        </div><div class="script-card-actions">
          <button class="btn btn-ghost btn-small btn-copy" type="button" data-action="copy" data-id="${escapeHtml(s.id)}"><span>Copy</span></button>
          ${isAdmin() ? `<button class="btn btn-small btn-delete" type="button" data-action="delete" data-id="${escapeHtml(s.id)}"><span>Delete</span></button>` : ''}
        </div></div>
        ${s.description ? `<p class="script-desc">${escapeHtml(s.description)}</p>` : ''}
        <pre class="script-preview"><code>${escapeHtml(s.content)}</code></pre>
        <div class="script-footer"><p class="script-by">Added by <span>${meta}</span></p></div>
      </article>`;
    }).join('');
  }
  async function loadScripts() {
    try { const result = await api('/scripts'); scripts = result.scripts || []; renderScripts(); }
    catch (err) { showToast('Could not load scripts: ' + err.message, 'error'); }
  }
  async function addScript(event) {
    event.preventDefault(); setNote($('addScriptNote'), '');
    if (!isAdmin()) { openSignInModal(); return; }
    const payload = {
      name: $('scriptName').value.trim(), game: $('scriptGame').value.trim(),
      description: $('scriptDesc').value.trim(), content: $('scriptContent').value.trim()
    };
    if (!payload.name || !payload.content) { setNote($('addScriptNote'), 'Script name and content are required.', 'error'); return; }
    try {
      await api('/scripts', { method: 'POST', body: JSON.stringify(payload) });
      $('addScriptForm').reset(); await loadScripts();
      setNote($('addScriptNote'), 'Script added successfully.', 'success'); showToast('Script added.');
    } catch (err) { setNote($('addScriptNote'), err.message, 'error'); }
  }
  async function deleteScript(id) {
    if (!isAdmin()) { showToast('Admin access required.', 'error'); return; }
    const script = scripts.find(s => String(s.id) === String(id));
    if (!script || !confirm(`Delete "${script.name}"? This cannot be undone.`)) return;
    try { await api('/scripts/' + encodeURIComponent(id), { method: 'DELETE' }); await loadScripts(); showToast('Script deleted.'); }
    catch (err) { showToast(err.message, 'error'); }
  }
  async function copyScript(id, button) {
    const item = scripts.find(s => String(s.id) === String(id));
    if (!item) return;
    try {
      await navigator.clipboard.writeText(item.content || '');
      const span = button.querySelector('span'); span.textContent = 'Copied!';
      button.classList.add('copied'); setTimeout(() => { span.textContent = 'Copy'; button.classList.remove('copied'); }, 1600);
      showToast('Script copied to clipboard.');
    } catch (_) { showToast('Could not copy. Please copy manually.', 'error'); }
  }
  function initAuth() {
    authToggleBtn.addEventListener('click', () => isAdmin() ? signOut() : openSignInModal());
    $('openSignInBtn').addEventListener('click', openSignInModal);
    $('closeSignInBtn').addEventListener('click', closeSignInModal);
    $('cancelSignInBtn').addEventListener('click', closeSignInModal);
    signInModal.addEventListener('click', e => { if (e.target === signInModal) closeSignInModal(); });
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && signInModal.classList.contains('visible')) closeSignInModal(); });
    signInForm.addEventListener('submit', e => { e.preventDefault(); handleSignIn($('signInInput').value); });
  }
  function initScripts() {
    scriptSearch.addEventListener('input', renderScripts);
    addScriptForm.addEventListener('submit', addScript);
    scriptList.addEventListener('click', e => {
      const btn = e.target.closest('[data-action]'); if (!btn) return;
      const id = btn.dataset.id;
      if (btn.dataset.action === 'copy') copyScript(id, btn);
      if (btn.dataset.action === 'delete') deleteScript(id);
    });
  }
  async function submitSuggestion(event) {
    event.preventDefault(); setNote(suggestionNote, '');
    const payload = {
      name: suggestionName.value.trim() || 'Anonymous',
      type: suggestionType.value || 'Suggestion',
      text: suggestionText.value.trim()
    };
    if (payload.text.length < 5) { setNote(suggestionNote, 'Please add at least 5 characters.', 'error'); return; }
    suggestionSubmitBtn.disabled = true;
    try {
      await api('/suggestions', { method: 'POST', body: JSON.stringify(payload) });
      suggestionForm.reset(); updateSuggestionCount();
      setNote(suggestionNote, 'Your suggestion was sent. Thank you!', 'success'); showToast('Suggestion sent!');
    } catch (err) { setNote(suggestionNote, err.message || 'Could not send suggestion.', 'error'); }
    finally {
      suggestionSubmitBtn.disabled = false;
      suggestionSubmitBtn.innerHTML = '<svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="22" y1="2" x2="11" y2="13"></line><polygon points="22 2 15 22 11 13 2 9 22 2"></polygon></svg>Send suggestion';
    }
  }
  function updateSuggestionCount() { suggestionCharCount.textContent = String(suggestionText.value.length); }
  function init() {
    $('footerYear').textContent = String(new Date().getFullYear());
    initTabs(); initAuth(); initScripts(); updateAuthUI();
    suggestionText.addEventListener('input', updateSuggestionCount);
    suggestionForm.addEventListener('submit', submitSuggestion);
    loadScripts();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
