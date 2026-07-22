document.addEventListener('DOMContentLoaded', () => {
  const channelInput = document.getElementById('channelInput');
  const btnIngest = document.getElementById('btnIngest');
  const sourcesList = document.getElementById('sourcesList');
  const sourceCountBadge = document.getElementById('sourceCountBadge');
  const chatHistory = document.getElementById('chatHistory');
  const chatInput = document.getElementById('chatInput');
  const btnSend = document.getElementById('btnSend');
  const statChunks = document.getElementById('statChunks');
  const statWords = document.getElementById('statWords');
  const btnSettings = document.getElementById('btnSettings');
  const settingsModal = document.getElementById('settingsModal');
  const apiKeyInput = document.getElementById('apiKeyInput');

  // Load API key from localStorage if saved
  if (localStorage.getItem('nexascribe_api_key')) {
    apiKeyInput.value = localStorage.getItem('nexascribe_api_key');
  }

  btnSettings.addEventListener('click', () => {
    settingsModal.classList.add('active');
  });

  window.closeModal = () => {
    localStorage.setItem('nexascribe_api_key', apiKeyInput.value.trim());
    settingsModal.classList.remove('active');
  };

  // Fetch Sources & RAG Stats
  async function refreshData() {
    try {
      const sourcesRes = await fetch('/api/sources');
      const sourcesData = await sourcesRes.json();
      renderSources(sourcesData.sources);

      const statusRes = await fetch('/api/status');
      const statusData = await statusRes.json();
      
      statChunks.textContent = statusData.rag_stats.total_chunks || 0;
      statWords.textContent = (statusData.rag_stats.total_words || 0).toLocaleString();

      if (statusData.ingestion.status === 'scraping' || statusData.ingestion.status === 'indexing') {
        btnIngest.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Processing...`;
        btnIngest.disabled = true;
      } else {
        btnIngest.innerHTML = `<i class="fa-solid fa-cloud-arrow-down"></i> Ingest Channel`;
        btnIngest.disabled = false;
      }
    } catch (e) {
      console.error('Error fetching status:', e);
    }
  }

  function renderSources(sources) {
    if (!sources || sources.length === 0) {
      sourcesList.innerHTML = `
        <div style="text-align: center; color: var(--text-dim); padding: 40px 20px;">
          <i class="fa-solid fa-cloud-sun" style="font-size: 2rem; margin-bottom: 12px;"></i>
          <p style="font-size: 0.85rem;">No channel sources loaded yet. Enter a YouTube URL above to extract transcripts.</p>
        </div>`;
      sourceCountBadge.textContent = '0 Sources';
      return;
    }

    sourceCountBadge.textContent = `${sources.length} Sources`;
    sourcesList.innerHTML = sources.map(s => `
      <div class="source-item" onclick="viewSource('${s.filename}')">
        <div class="source-title"><i class="fa-regular fa-file-lines"></i> ${escapeHtml(s.title)}</div>
        <div class="source-meta">
          <span>${s.word_count.toLocaleString()} words</span>
          <span>Transcript</span>
        </div>
      </div>
    `).join('');
  }

  // Trigger Ingest Task
  btnIngest.addEventListener('click', async () => {
    const url = channelInput.value.trim();
    if (!url) {
      alert('Please enter a YouTube channel URL.');
      return;
    }

    btnIngest.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Starting...`;
    btnIngest.disabled = true;

    try {
      const res = await fetch('/api/ingest', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ channel_url: url })
      });
      const data = await res.json();
      alert(data.message || 'Ingestion started.');
      refreshData();
    } catch (e) {
      alert('Failed to start ingestion: ' + e.message);
      refreshData();
    }
  });

  // Query RAG
  async function sendQuery() {
    const query = chatInput.value.trim();
    if (!query) return;

    appendMessage(query, 'user');
    chatInput.value = '';

    const loadingId = appendLoadingBubble();

    try {
      const apiKey = apiKeyInput.value.trim();
      const res = await fetch('/api/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: query, api_key: apiKey })
      });
      const data = await res.json();
      removeLoadingBubble(loadingId);
      appendMessage(data.answer, 'assistant', data.retrieved_chunks);
    } catch (e) {
      removeLoadingBubble(loadingId);
      appendMessage('❌ Error querying RAG engine: ' + e.message, 'assistant');
    }
  }

  btnSend.addEventListener('click', sendQuery);
  chatInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendQuery();
    }
  });

  window.quickQuery = (queryText) => {
    chatInput.value = queryText;
    sendQuery();
  };

  window.triggerStudio = async (toolType) => {
    const loadingId = appendLoadingBubble();
    try {
      const apiKey = apiKeyInput.value.trim();
      const res = await fetch('/api/studio', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tool_type: toolType, api_key: apiKey })
      });
      const data = await res.json();
      removeLoadingBubble(loadingId);
      appendMessage(data.content, 'assistant');
    } catch (e) {
      removeLoadingBubble(loadingId);
      appendMessage('❌ Error generating studio insight: ' + e.message, 'assistant');
    }
  };

  window.viewSource = async (filename) => {
    try {
      const res = await fetch(`/api/source_content?filename=${encodeURIComponent(filename)}`);
      const data = await res.json();
      alert(`--- ${data.filename} ---\n\n${data.content.slice(0, 1000)}...\n\n[Full transcript in file]`);
    } catch (e) {
      alert('Could not view source file.');
    }
  };

  function appendMessage(text, sender, chunks = null) {
    const bubble = document.createElement('div');
    bubble.className = `message-bubble msg-${sender}`;

    let html = sender === 'assistant' ? marked.parse(text) : `<p>${escapeHtml(text)}</p>`;

    if (chunks && chunks.length > 0) {
      html += `<div style="margin-top:12px; border-top:1px solid rgba(255,255,255,0.1); padding-top:8px;">
        <span style="font-size:0.75rem; color:var(--text-dim);">Cited Sources:</span><br>`;
      chunks.forEach(c => {
        html += `<span class="citation-chip" title="${escapeHtml(c.text.slice(0,100))}..."><i class="fa-solid fa-quote-left"></i> ${escapeHtml(c.title.slice(0, 30))}... (${c.score})</span>`;
      });
      html += `</div>`;
    }

    bubble.innerHTML = html;
    chatHistory.appendChild(bubble);
    chatHistory.scrollTop = chatHistory.scrollHeight;
  }

  function appendLoadingBubble() {
    const id = 'load_' + Date.now();
    const bubble = document.createElement('div');
    bubble.id = id;
    bubble.className = 'message-bubble msg-assistant';
    bubble.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Synthesizing insights from transcripts...`;
    chatHistory.appendChild(bubble);
    chatHistory.scrollTop = chatHistory.scrollHeight;
    return id;
  }

  function removeLoadingBubble(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
  }

  function escapeHtml(str) {
    return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  // Initial load
  refreshData();
  setInterval(refreshData, 5000);
});
