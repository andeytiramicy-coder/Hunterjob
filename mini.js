let allJobs = [];
let globalResume = "";
let currentSource = localStorage.getItem('mini_source') || 'HH.ru';
const aiCache = {};

async function loadData() {
    const res = await fetch('/api/jobs');
    const data = await res.json();
    allJobs = data.jobs;
    globalResume = data.resume;
    render();
}

function updateCounts() {
    ['HH.ru', 'Kwork', 'FL.ru', 'Habr Career'].forEach(src => {
        const el = document.getElementById('cnt-' + src);
        if (el) el.innerText = allJobs.filter(j => j.source === src).length;
    });
}

function setSource(src) {
    currentSource = src;
    localStorage.setItem('mini_source', src);
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    document.getElementById('tab-' + src)?.classList.add('active');
    render();
}

function applyAiResult(job, data) {
    const box = document.getElementById('ai-verdict-box');
    const pitchEl = document.getElementById('pitch-textarea');
    if (box && box.dataset.jobId === job.id) {
        box.style.borderColor = data.verdict.startsWith('✅') ? '#10b981' : '#ef4444';
        box.innerHTML = `<strong>${data.verdict}</strong><br><span style="color:#cbd5e1;">${data.reason}</span>`;
    }
    if (pitchEl && pitchEl.dataset.jobId === job.id && data.paste) {
        pitchEl.value = data.paste;
    }
}

async function autoAnalyze(job, force = false) {
    const aiEl = document.getElementById('ai-verdict-box');
    if (!aiEl) return;

    if (!force && aiCache[job.id]) {
        applyAiResult(job, aiCache[job.id]);
        return;
    }

    if (force) {
        aiEl.style.borderColor = '#3b82f6';
        aiEl.innerHTML = '🤖 Перегенерирую персональный отклик...';
    }

    try {
        const res = await fetch('/api/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title: job.title, link: job.link, desc: job.desc || '' })
        });
        const data = await res.json();
        aiCache[job.id] = data;
        applyAiResult(job, data);
    } catch (e) {
        aiEl.innerHTML = '⚠️ Не удалось выполнить AI-проверку';
    }
}

async function copyCurrentPitch() {
    const pitchEl = document.getElementById('pitch-textarea');
    const text = pitchEl ? pitchEl.value.trim() : '';
    if (!text) return;
    await navigator.clipboard.writeText(text);
    const st = document.getElementById('status-msg');
    if (st) {
        st.innerText = '📋 Отклик скопирован!';
        setTimeout(() => st.innerText = '', 2000);
    }
}

function regenerateCurrentPitch() {
    const list = allJobs.filter(j => j.source === currentSource);
    if (!list.length) return;
    autoAnalyze(list[0], true);
}

function render() {
    updateCounts();
    const list = allJobs.filter(j => j.source === currentSource);
    document.getElementById('queue-info').innerText = `Осталось в очереди: ${list.length}`;
    const box = document.getElementById('card-container');
    const ctrls = document.getElementById('controls-box');

    if (list.length === 0) {
        ctrls.style.display = 'none';
        box.innerHTML = `<div class="empty">✅ Все карточки в <b>${currentSource}</b> разобраны!<br>Новые появятся автоматически.</div>`;
        return;
    }

    ctrls.style.display = 'flex';
    const job = list[0];
    const initialPitch = (aiCache[job.id] && aiCache[job.id].paste) || job.paste || globalResume;
    box.innerHTML = `
        <div>
            <div class="meta">
                <span>🕒 ${job.created_at}</span>
                <span class="price">${job.price}</span>
            </div>
            <h2>${job.title}</h2>
            <div class="ai-box" id="ai-verdict-box" data-job-id="${job.id}">🤖 ИИ читает полную вакансию и пишет персональный отклик...</div>
            <div class="pitch-box">
                <div class="pitch-head">
                    <span>✍️ Персональный отклик под вакансию:</span>
                    <div class="pitch-actions">
                        <button class="pitch-btn" onclick="copyCurrentPitch()">📋 Копировать</button>
                        <button class="pitch-btn" onclick="regenerateCurrentPitch()">🔄 Перегенерировать</button>
                    </div>
                </div>
                <textarea class="pitch-text" id="pitch-textarea" data-job-id="${job.id}">${initialPitch}</textarea>
            </div>
            <div class="desc">${job.desc || 'Подробности на странице заказа'}</div>
        </div>
    `;
    autoAnalyze(job);
}

async function markAndNext(jobId) {
    allJobs = allJobs.filter(j => j.id !== jobId);
    render();
    await fetch('/api/done/' + jobId, { method: 'POST' });
}

async function applyCurrent() {
    const list = allJobs.filter(j => j.source === currentSource);
    if (!list.length) return;
    const job = list[0];
    const pitchEl = document.getElementById('pitch-textarea');
    const textToCopy = (pitchEl && pitchEl.value.trim()) ? pitchEl.value.trim() : ((job.source === 'HH.ru') ? globalResume : job.paste);
    await navigator.clipboard.writeText(textToCopy);

    const st = document.getElementById('status-msg');
    st.innerText = '📋 Паста скопирована!';
    setTimeout(() => st.innerText = '', 2000);

    window.open(job.link, 'hunter_target');
    await markAndNext(job.id);
}

async function skipCurrent() {
    const list = allJobs.filter(j => j.source === currentSource);
    if (!list.length) return;
    await markAndNext(list[0].id);
}

let lastHrReply = "";

async function copyHrReply() {
    const text = lastHrReply || document.getElementById('hr-ans').innerText.replace(/^✅ Скопировано в буфер!\s*/i, '').trim();
    if (!text) return;
    await navigator.clipboard.writeText(text);
    const btn = document.getElementById('hr-copy-btn');
    if (btn) {
        const prev = btn.innerText;
        btn.innerText = '✅ Скопировано!';
        setTimeout(() => btn.innerText = prev, 1500);
    }
}

async function askHrReply() {
    const inp = document.getElementById('hr-q');
    const out = document.getElementById('hr-ans');
    const copyBtn = document.getElementById('hr-copy-btn');
    const q = inp.value.trim();
    if (!q) return;
    out.innerText = '⏳ Генерирую ответ и копирую в буфер...';
    if (copyBtn) copyBtn.style.display = 'none';
    try {
        const res = await fetch('/api/hr_reply', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question: q })
        });
        const data = await res.json();
        lastHrReply = data.reply || "";
        await navigator.clipboard.writeText(lastHrReply);
        out.innerText = '✅ Скопировано в буфер!\n\n' + lastHrReply;
        if (copyBtn && lastHrReply) copyBtn.style.display = 'inline-block';
        inp.value = '';
    } catch (e) {
        out.innerText = '⚠️ Ошибка запроса к серверу';
    }
}

document.addEventListener('keydown', (e) => {
    if (document.activeElement && document.activeElement.tagName === 'INPUT') return;
    if (e.code === 'Space') { e.preventDefault(); applyCurrent(); }
    else if (e.code === 'ArrowRight') { e.preventDefault(); skipCurrent(); }
});

setSource(currentSource);
loadData();
setInterval(loadData, 30000);
