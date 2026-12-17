(() => {
  const boot = window.__ADMIN_BOOTSTRAP__ || { scripts: [], announcements: [], settings: {} };
  let scripts = boot.scripts || [];
  let announcements = boot.announcements || [];

  const $ = (id) => document.getElementById(id);
  const note = (el, msg, err=false) => { if(!el) return; el.textContent = msg; el.className = 'form-note ' + (err ? 'error' : 'success'); };

  async function api(path, opts={}) {
    const res = await fetch(path, {
      headers: { 'Content-Type': 'application/json', ...(opts.headers||{}) },
      credentials: 'same-origin',
      ...opts,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
    return data;
  }
  const esc = (s='') => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const fmtDate = (v) => v ? String(v).slice(0,10) : '';

  function renderScripts(filter='') {
    const el = $('scriptsList');
    const q = filter.trim().toLowerCase();
    const items = scripts.filter(s => !q || [s.title,s.description,s.category,s.content].join(' ').toLowerCase().includes(q));
    if (!items.length) { el.innerHTML = '<div class="empty-card"><h3>No scripts found</h3><p>Create one or adjust your search.</p></div>'; return; }
    el.innerHTML = items.map(s => `
      <div class="admin-item" data-script-id="${s.id}">
        <div class="admin-item-top"><div>
          <h3>${esc(s.title)}</h3>
          <p>${esc(s.description || 'No description')}</p>
        </div></div>
        <div class="admin-item-meta">
          <span class="chip">${esc(s.category || 'General')}</span>
          ${s.published ? '<span class="chip chip-accent">Published</span>' : '<span class="chip chip-warn">Draft</span>'}
          ${s.featured ? '<span class="chip">Featured</span>' : ''}
          <span class="muted small">ID ${s.id}</span>
          <span class="muted small">Updated ${fmtDate(s.updated_at)}</span>
        </div>
        <div class="admin-item-actions">
          <button class="btn btn-small btn-secondary" data-action="edit-script" data-id="${s.id}">Edit</button>
          <button class="btn btn-small btn-ghost" data-action="toggle-publish-script" data-id="${s.id}">${s.published ? 'Unpublish' : 'Publish'}</button>
          <button class="btn btn-small btn-ghost" data-action="toggle-feature-script" data-id="${s.id}">${s.featured ? 'Unfeature' : 'Feature'}</button>
          <button class="btn btn-small btn-danger" data-action="delete-script" data-id="${s.id}">Delete</button>
        </div>
      </div>`).join('');
  }

  function renderAnnouncements() {
    const el = $('announcementsList');
    if (!announcements.length) { el.innerHTML = '<div class="empty-card"><h3>No announcements yet</h3><p>Create one to show updates on the site.</p></div>'; return; }
    el.innerHTML = announcements.map(a => `
      <div class="admin-item">
        <div class="admin-item-top"><div><h3>${esc(a.title)}</h3><p>${esc((a.description||'').slice(0,140))}${(a.description||'').length>140?'...':''}</p></div></div>
        <div class="admin-item-meta">
          <span class="chip">${esc(a.type||'update')}</span>
          ${a.published ? '<span class="chip chip-accent">Published</span>' : '<span class="chip chip-warn">Draft</span>'}
          <span class="muted small">${fmtDate(a.created_at)}</span>
        </div>
        <div class="admin-item-actions">
          <button class="btn btn-small btn-secondary" data-action="edit-announcement" data-id="${a.id}">Edit</button>
          <button class="btn btn-small btn-ghost" data-action="toggle-publish-announcement" data-id="${a.id}">${a.published ? 'Unpublish' : 'Publish'}</button>
          <button class="btn btn-small btn-danger" data-action="delete-announcement" data-id="${a.id}">Delete</button>
        </div>
      </div>`).join('');
  }

  async function refreshAll() {
    const [s, a, st] = await Promise.all([
      api('/api/admin/scripts'),
      api('/api/admin/announcements'),
      api('/api/admin/stats')
    ]);
    scripts = s.scripts || [];
    announcements = a.announcements || [];
    renderScripts($('scriptSearch').value);
    renderAnnouncements();
    const stats = st.stats || {};
    const set = (id,v)=>{const el=$(id); if(el) el.textContent=v;};
    set('statTotalScripts', stats.total_scripts ?? 0);
    set('statPublishedScripts', stats.published_scripts ?? 0);
    set('statDraftScripts', stats.draft_scripts ?? 0);
    set('statAnnouncements', stats.total_announcements ?? 0);
  }

  function resetScriptForm() {
    $('scriptId').value=''; $('scriptTitle').value=''; $('scriptCategory').value=''; $('scriptDescription').value='';
    $('scriptContent').value=''; $('scriptPublished').checked=true; $('scriptFeatured').checked=false;
    $('scriptSaveBtn').textContent='Save script';
    $('scriptFormNote').textContent=''; $('scriptFormNote').className='form-note';
  }
  function resetAnnouncementForm() {
    $('announcementId').value=''; $('announcementTitle').value=''; $('announcementDescription').value='';
    $('announcementAuthor').value='Admin'; $('announcementType').value='update'; $('announcementPublished').checked=true;
    $('announcementFormNote').textContent=''; $('announcementFormNote').className='form-note';
  }

  // Script form
  $('scriptForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = $('scriptId').value.trim();
    const payload = {
      title: $('scriptTitle').value.trim(),
      category: $('scriptCategory').value.trim() || 'General',
      description: $('scriptDescription').value.trim(),
      content: $('scriptContent').value,
      published: $('scriptPublished').checked,
      featured: $('scriptFeatured').checked,
    };
    if (!payload.title) return note($('scriptFormNote'), 'Title is required.', true);
    try {
      if (id) await api('/api/admin/scripts/' + id, { method:'PUT', body: JSON.stringify(payload) });
      else await api('/api/admin/scripts', { method:'POST', body: JSON.stringify(payload) });
      note($('scriptFormNote'), id ? 'Script updated.' : 'Script created.');
      resetScriptForm();
      await refreshAll();
      window.showToast && window.showToast(id ? 'Script updated.' : 'Script created.');
    } catch (err) { note($('scriptFormNote'), err.message, true); window.showToast && window.showToast(err.message, true); }
  });
  $('scriptResetBtn').addEventListener('click', resetScriptForm);
  $('scriptSearch').addEventListener('input', (e) => renderScripts(e.target.value));

  // Announcement form
  $('announcementForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = $('announcementId').value.trim();
    const payload = {
      title: $('announcementTitle').value.trim(),
      description: $('announcementDescription').value.trim(),
      author: $('announcementAuthor').value.trim() || 'Admin',
      type: $('announcementType').value,
      published: $('announcementPublished').checked,
    };
    if (!payload.title) return note($('announcementFormNote'), 'Title is required.', true);
    try {
      if (id) await api('/api/admin/announcements/' + id, { method:'PUT', body: JSON.stringify(payload) });
      else await api('/api/admin/announcements', { method:'POST', body: JSON.stringify(payload) });
      note($('announcementFormNote'), id ? 'Announcement updated.' : 'Announcement created.');
      resetAnnouncementForm();
      await refreshAll();
      window.showToast && window.showToast(id ? 'Announcement updated.' : 'Announcement created.');
    } catch (err) { note($('announcementFormNote'), err.message, true); window.showToast && window.showToast(err.message, true); }
  });
  $('announcementResetBtn').addEventListener('click', resetAnnouncementForm);

  // Settings form
  $('settingsForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
      website_name: $('settingWebsiteName').value.trim(),
      website_description: $('settingWebsiteDescription').value.trim(),
      discord_invite: $('settingDiscordInvite').value.trim(),
      announcement_banner: $('settingAnnouncementBanner').value.trim(),
      maintenance_message: $('settingMaintenanceMessage').value.trim(),
      maintenance_mode: $('settingMaintenanceMode').checked,
    };
    try {
      await api('/api/admin/settings', { method:'PUT', body: JSON.stringify(payload) });
      note($('settingsFormNote'), 'Settings saved.');
      window.showToast && window.showToast('Settings saved.');
    } catch (err) { note($('settingsFormNote'), err.message, true); window.showToast && window.showToast(err.message, true); }
  });

  // Delegated actions
  document.addEventListener('click', async (e) => {
    const btn = e.target.closest('[data-action]');
    if (!btn) return;
    const action = btn.dataset.action;
    const id = Number(btn.dataset.id);
    try {
      if (action === 'edit-script') {
        const s = scripts.find(x => Number(x.id) === id); if (!s) return;
        $('scriptId').value = s.id; $('scriptTitle').value = s.title || ''; $('scriptCategory').value = s.category || '';
        $('scriptDescription').value = s.description || ''; $('scriptContent').value = s.content || '';
        $('scriptPublished').checked = !!s.published; $('scriptFeatured').checked = !!s.featured;
        $('scriptSaveBtn').textContent = 'Update script';
        window.scrollTo({ top: 0, behavior: 'smooth' });
      } else if (action === 'toggle-publish-script') {
        const s = scripts.find(x => Number(x.id) === id); if (!s) return;
        await api('/api/admin/scripts/' + id, { method:'PUT', body: JSON.stringify({ published: !s.published }) });
        await refreshAll(); window.showToast && window.showToast('Script updated.');
      } else if (action === 'toggle-feature-script') {
        const s = scripts.find(x => Number(x.id) === id); if (!s) return;
        await api('/api/admin/scripts/' + id, { method:'PUT', body: JSON.stringify({ featured: !s.featured }) });
        await refreshAll(); window.showToast && window.showToast('Script updated.');
      } else if (action === 'delete-script') {
        const s = scripts.find(x => Number(x.id) === id);
        if (!confirm(`Delete script "${s ? s.title : id}"? This cannot be undone.`)) return;
        await api('/api/admin/scripts/' + id, { method:'DELETE' });
        await refreshAll(); window.showToast && window.showToast('Script deleted.');
      } else if (action === 'edit-announcement') {
        const a = announcements.find(x => Number(x.id) === id); if (!a) return;
        $('announcementId').value = a.id; $('announcementTitle').value = a.title || ''; $('announcementDescription').value = a.description || '';
        $('announcementAuthor').value = a.author || 'Admin'; $('announcementType').value = a.type || 'update'; $('announcementPublished').checked = !!a.published;
        window.scrollTo({ top: 0, behavior: 'smooth' });
      } else if (action === 'toggle-publish-announcement') {
        const a = announcements.find(x => Number(x.id) === id); if (!a) return;
        await api('/api/admin/announcements/' + id, { method:'PUT', body: JSON.stringify({ published: !a.published }) });
        await refreshAll(); window.showToast && window.showToast('Announcement updated.');
      } else if (action === 'delete-announcement') {
        const a = announcements.find(x => Number(x.id) === id);
        if (!confirm(`Delete announcement "${a ? a.title : id}"?`)) return;
        await api('/api/admin/announcements/' + id, { method:'DELETE' });
        await refreshAll(); window.showToast && window.showToast('Announcement deleted.');
      }
    } catch (err) {
      window.showToast && window.showToast(err.message || 'Action failed.', true);
    }
  });

  // Initial render
  renderScripts();
  renderAnnouncements();
})();
