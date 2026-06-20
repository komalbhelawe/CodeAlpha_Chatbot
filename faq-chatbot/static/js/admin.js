let mostAskedChart = null;

async function loadAnalytics(){
  const res = await fetch('/api/analytics');
  const data = await res.json();
  document.getElementById('statTotal').textContent = data.totalQuestions;
  document.getElementById('statUnanswered').textContent = data.unanswered;
  document.getElementById('statAccuracy').textContent = `${data.accuracy}%`;

  const labels = (data.mostAsked || []).map(x => x.question);
  const counts = (data.mostAsked || []).map(x => x.count);

  const ctx = document.getElementById('mostAskedChart');
  if(!ctx) return;

  if(mostAskedChart) mostAskedChart.destroy();
  mostAskedChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: 'Questions',
        data: counts,
        backgroundColor: 'rgba(37,99,235,0.55)',
        borderColor: 'rgba(37,99,235,1)',
        borderWidth: 1
      }]
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true }
      }
    }
  });

  const insights = document.getElementById('insights');
  if(insights){
    insights.innerHTML = '';
    const top = (data.mostAsked || [])[0];
    const items = [
      `Most asked: ${top ? top.question : 'N/A'} (${top ? top.count : 0})`,
      `Unanswered: ${data.unanswered}`,
      `Accuracy: ${data.accuracy}%`
    ];
    items.forEach(t => {
      const li = document.createElement('li');
      li.textContent = t;
      insights.appendChild(li);
    });
  }
}

async function searchFaq(){
  const q = document.getElementById('faqSearch')?.value || '';
  const url = q ? `/api/faqs?q=${encodeURIComponent(q)}` : '/api/faqs';
  const res = await fetch(url);
  const data = await res.json();
  const list = document.getElementById('faqList');
  list.innerHTML = '';

  (data.faqs || []).forEach(faq => {
    const div = document.createElement('div');
    div.className = 'faq-item';
    div.innerHTML = `
      <div class="q">${escapeHtml(faq.question)}</div>
      <div class="a">${escapeHtml(faq.answer)}</div>
      <div class="d-flex gap-2 mt-2">
        <button class="btn btn-sm btn-outline-primary" type="button" onclick="editFaq(${faq.id})">Edit</button>
        <button class="btn btn-sm btn-outline-danger" type="button" onclick="deleteFaq(${faq.id})">Delete</button>
      </div>
    `;
    list.appendChild(div);
  });
}

function escapeHtml(str){
  return String(str)
    .replaceAll('&','&amp;')
    .replaceAll('<','<')
    .replaceAll('>','>')
    .replaceAll('"','"')
    .replaceAll("'",'&#039;');
}

let editingId = null;

async function addFaq(){
  const question = document.getElementById('faqQuestion').value.trim();
  const answer = document.getElementById('faqAnswer').value.trim();
  if(!question || !answer) return;

  const method = editingId ? 'PUT' : 'POST';
  const url = editingId ? `/api/faqs/${editingId}` : '/api/faqs';

  const resp = await fetch(url, {
    method,
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({question, answer})
  });

  document.getElementById('faqQuestion').value = '';
  document.getElementById('faqAnswer').value = '';
  editingId = null;
  document.getElementById('addFaqBtn').textContent = 'Add FAQ';

  await searchFaq();
  // Update count not strictly necessary
  await loadAnalytics();
}

async function deleteFaq(id){
  await fetch(`/api/faqs/${id}`, {method:'DELETE'});
  editingId = null;
  document.getElementById('addFaqBtn').textContent = 'Add FAQ';
  await searchFaq();
  await loadAnalytics();
}

async function editFaq(id){
  editingId = id;
  document.getElementById('addFaqBtn').textContent = 'Save Changes';

  const resp = await fetch(`/api/faqs/${id}` , {method:'GET'});
  if(!resp.ok){
    alert('Failed to load FAQ for editing');
    return;
  }
  const data = await resp.json();
  document.getElementById('faqQuestion').value = data.question || '';
  document.getElementById('faqAnswer').value = data.answer || '';
}


function initAdmin(){
  document.getElementById('refreshAnalytics')?.addEventListener('click', loadAnalytics);
  document.getElementById('addFaqBtn')?.addEventListener('click', addFaq);
  document.getElementById('faqSearch')?.addEventListener('input', searchFaq);

  searchFaq();
  loadAnalytics();
}

document.addEventListener('DOMContentLoaded', initAdmin);

