const API_URL = (window.API_URL_OVERRIDE || 'http://localhost:8000');

const chatEl = document.getElementById('chat');
const promptEl = document.getElementById('prompt');
const sendBtn = document.getElementById('send');
const fileInput = document.getElementById('file');
const fileLabel = document.getElementById('file-label');
const sourcesEl = document.getElementById('sources');

const state = {
  messages: []
};

function addMessage(role, content) {
  state.messages.push({ role, content });
  const msg = document.createElement('div');
  msg.className = 'msg';
  msg.setAttribute('data-role', role);
  msg.innerHTML = `<div class="role">${role}</div><div class="bubble">${escapeHtml(content)}</div>`;
  chatEl.appendChild(msg);
  chatEl.scrollTop = chatEl.scrollHeight;
  
 
  const welcome = document.getElementById('welcome');
  if (welcome && state.messages.length > 0) {
    welcome.style.display = 'none';
  }
}

function escapeHtml(str) {
  return str.replace(/[&<>"]/g, s => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[s]));
}

async function uploadFile(file) {
  const fd = new FormData();
  fd.append('file', file);
  const r = await fetch(`${API_URL}/upload`, { method: 'POST', body: fd });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

async function sendQuestion(q) {
  const r = await fetch(`${API_URL}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message: q })
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

fileInput.addEventListener('change', async () => {
  const file = fileInput.files[0];
  if (!file) return;
  fileLabel.textContent = 'Uploading...';
  try {
    const res = await uploadFile(file);
    fileLabel.textContent = `${file.name} • ${res.chunks} chunks`;
    addMessage('system', 'Document indexed. Ask away!');
  } catch (e) {
    console.error(e);
    fileLabel.textContent = 'Upload PDF/TXT';
    addMessage('system', 'Upload failed. Try another file.');
  }
});

promptEl.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendBtn.click();
  }
});

sendBtn.addEventListener('click', async () => {
  const q = promptEl.value.trim();
  if (!q) return;
  promptEl.value = '';
  addMessage('you', q);
  addMessage('assistant', '...');
  const loader = chatEl.lastChild;
  try {
    const res = await sendQuestion(q);
    loader.querySelector('.bubble').textContent = res.answer;
    renderSources(res.sources || []);
  } catch (e) {
    loader.querySelector('.bubble').textContent = 'Error contacting server';
  }
});

function renderSources(sources) {
  sourcesEl.innerHTML = '';
  for (const s of sources) {
    const el = document.createElement('div');
    const src = s.metadata && s.metadata.source ? s.metadata.source : 'context';
    el.className = 'source';
    el.textContent = `${src}  •  score ${s.score.toFixed(3)}`;
    sourcesEl.appendChild(el);
  }
}





