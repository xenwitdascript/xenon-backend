(() => {
  const form = document.getElementById('suggestionForm');
  const note = document.getElementById('suggestionNote');
  const text = document.getElementById('suggestionText');
  const count = document.getElementById('suggestionCount');
  const btn = document.getElementById('suggestionSubmit');
  if (text && count) {
    const update = () => { count.textContent = `${text.value.length} / 1500`; };
    text.addEventListener('input', update); update();
  }
  if (!form) return;
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    note.textContent = '';
    note.className = 'form-note';
    const payload = {
      name: document.getElementById('suggestionName').value.trim() || 'Anonymous',
      type: document.getElementById('suggestionType').value,
      text: text.value.trim()
    };
    if (payload.text.length < 5) {
      note.textContent = 'Please enter a longer suggestion.'; note.classList.add('error'); return;
    }
    btn.disabled = true; btn.textContent = 'Sending...';
    try {
      const res = await fetch('/api/suggestions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || 'Could not send suggestion.');
      form.reset(); if (count) count.textContent = '0 / 1500';
      note.textContent = 'Suggestion sent successfully.'; note.classList.add('success');
      window.showToast && window.showToast('Suggestion sent.');
    } catch (err) {
      note.textContent = err.message || 'Could not send suggestion.'; note.classList.add('error');
      window.showToast && window.showToast(note.textContent, true);
    } finally {
      btn.disabled = false; btn.textContent = 'Send suggestion';
    }
  });
})();
