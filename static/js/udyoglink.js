// UdyogLink client-side helpers: grounded AI assistant modal & cost calculator feedback
document.addEventListener('DOMContentLoaded', () => {
  const aiForm = document.getElementById('ulAssistantForm');
  const aiInput = document.getElementById('ulAssistantInput');
  const aiState = document.getElementById('ulAssistantState');
  const aiOutput = document.getElementById('ulAssistantOutput');

  if (aiForm && aiInput && aiOutput) {
    aiForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const q = aiInput.value.trim();
      if (!q) return;
      aiOutput.innerHTML = `<div class="text-center py-3"><div class="spinner-border spinner-border-sm text-warning me-2"></div>Scanning live database listings...</div>`;
      try {
        const params = new URLSearchParams({ q });
        if (aiState && aiState.value) params.set('state', aiState.value);
        const res = await fetch(`/ai/assistant/api/?${params.toString()}`);
        const data = await res.json();
        let html = `<div class="alert alert-light border mb-3"><strong><i class="bi bi-stars text-warning me-1"></i>AI Summary:</strong> ${data.summary}</div>`;
        if (data.results && data.results.length) {
          html += `<div class="d-grid gap-2">`;
          data.results.forEach((r) => {
            html += `
              <a href="/product/${r.slug}/" class="text-decoration-none text-dark border rounded-3 p-2 bg-white d-flex justify-content-between align-items-center">
                <div>
                  <div class="fw-semibold">${r.name}</div>
                  <div class="small text-muted">${r.company} · ${r.location} · ${r.lead_time_days}d lead</div>
                </div>
                <div class="text-end">
                  <span class="badge bg-warning text-dark">${r.score}% match</span>
                  <div class="small fw-bold text-primary">₹${Number(r.total_landed).toLocaleString('en-IN')}</div>
                </div>
              </a>`;
          });
          html += `</div>`;
        }
        aiOutput.innerHTML = html;
      } catch (err) {
        aiOutput.innerHTML = `<div class="alert alert-danger mb-0">Could not reach assistant endpoint. Please try again.</div>`;
      }
    });
  }
});
