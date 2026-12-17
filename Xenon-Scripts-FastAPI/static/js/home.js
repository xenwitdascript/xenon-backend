(async () => {
  try {
    const res = await fetch('/api/stats', { headers: { 'Accept': 'application/json' } });
    if (!res.ok) return;
    const data = await res.json();
    const s = data.stats || {};
    const set = (id, val) => { const el = document.getElementById(id); if (el && val !== undefined && val !== null) el.textContent = val; };
    set('statScripts', s.published_scripts ?? 0);
    set('statCategories', s.total_categories ?? 0);
    set('statAnnouncements', s.published_announcements ?? 0);
    set('statStatus', s.website_status === 'maintenance' ? 'Maint.' : 'OK');
    set('footerStatus', s.website_status || 'online');
    if (s.latest_update && s.latest_update.title) set('latestUpdateText', s.latest_update.title);
    const statusText = document.getElementById('statusText');
    if (statusText) statusText.textContent = s.website_status === 'maintenance' ? 'Maintenance' : 'Online';
  } catch (e) {
    // keep server-rendered values
  }
})();
