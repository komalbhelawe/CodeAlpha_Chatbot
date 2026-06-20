function formatTime(d){
  const pad = (n)=> String(n).padStart(2,'0');
  return `${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

function setTheme(mode){
  document.documentElement.setAttribute('data-theme', mode);
  try{ localStorage.setItem('theme', mode); }catch(e){}
}

function initThemeToggle(){
  const btn = document.getElementById('themeToggle');
  if(!btn) return;
  const saved = (function(){ try{ return localStorage.getItem('theme'); }catch(e){ return null; } })();
  if(saved) setTheme(saved);

  const applyLabel = ()=>{
    const cur = document.documentElement.getAttribute('data-theme') || '';
    btn.textContent = cur === 'dark' ? 'Light Mode' : 'Dark Mode';
  };

  btn.addEventListener('click', ()=>{
    const cur = document.documentElement.getAttribute('data-theme') || '';
    const next = cur === 'dark' ? 'light' : 'dark';
    setTheme(next);
    applyLabel();
  });
  applyLabel();
}

function addMessage({who, text, ts, isTyping} ){
  const body = document.getElementById('chatBody');
  if(!body) return;
  const row = document.createElement('div');
  row.className = `bubble-row ${who}`;

  const bubble = document.createElement('div');
  bubble.className = 'bubble-msg';

  if(isTyping){
    bubble.innerHTML = `<div class="typing-demo" aria-hidden="true"><div class="dot"></div><div class="dot dot2"></div><div class="dot dot3"></div></div><div class="msg-meta mt-2">Typing…</div>`;
  } else {
    bubble.textContent = text;
    const meta = document.createElement('div');
    meta.className = 'msg-meta';
    meta.textContent = ts ? ts : '';
    bubble.appendChild(meta);
  }

  row.appendChild(bubble);
  body.appendChild(row);
  body.scrollTop = body.scrollHeight;
}

function initChat(){
  const form = document.getElementById('chatForm');
  const input = document.getElementById('userInput');
  const clearBtn = document.getElementById('clearChat');
  const statusLine = document.getElementById('statusLine');

  if(!form || !input) return;

  clearBtn?.addEventListener('click', ()=>{
    const body = document.getElementById('chatBody');
    if(body) body.innerHTML = '';
    if(statusLine) statusLine.textContent = '';
  });

  form.addEventListener('submit', async (e)=>{
    e.preventDefault();
    const question = input.value.trim();
    if(!question) return;

    addMessage({who:'user', text: question, ts: formatTime(new Date())});
    input.value = '';

    const typingRow = document.createElement('div');
    // Use helper for typing bubble
    addMessage({who:'bot', text:'', isTyping:true});

    if(statusLine) statusLine.textContent = 'Searching FAQ…';

    try{
      const resp = await fetch('/api/ask', {
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body: JSON.stringify({question})
      });
      const data = await resp.json();
      // remove last typing message
      const body = document.getElementById('chatBody');
      if(body && body.lastElementChild) body.removeChild(body.lastElementChild);

      const msg = data && data.answer ? data.answer : 'No response.';
      addMessage({who:'bot', text: msg, ts: formatTime(new Date())});
      if(statusLine){
        statusLine.textContent = data && data.score !== undefined
          ? `Confidence: ${Number(data.score).toFixed(2)}`
          : '';
      }
    }catch(err){
      const body = document.getElementById('chatBody');
      if(body && body.lastElementChild) body.removeChild(body.lastElementChild);
      addMessage({who:'bot', text:'Something went wrong. Please try again.', ts: formatTime(new Date())});
      if(statusLine) statusLine.textContent = '';
    }
  });
}

function initContact(){
  const form = document.getElementById('contactForm');
  if(!form) return;
  form.addEventListener('submit', async (e)=>{
    e.preventDefault();
    const fd = new FormData(form);
    const payload = Object.fromEntries(fd.entries());
    const status = document.getElementById('contactStatus');
    try{
      status.textContent = 'Sending…';
      const resp = await fetch('/api/contact', {
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body: JSON.stringify(payload)
      });
      const data = await resp.json();
      if(resp.ok && data.ok){
        status.textContent = 'Message sent. Thanks!';
        form.reset();
      } else {
        status.textContent = data.error || 'Failed to send.';
      }
    }catch(e2){
      status.textContent = 'Network error. Please try again.';
    }
  });
}

document.addEventListener('DOMContentLoaded', ()=>{
  initThemeToggle();
  initChat();
  initContact();
});

