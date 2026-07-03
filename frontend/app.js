/**
 * AXIOM — Frontend Application Logic
 * Handles all API interactions, state management, and UI rendering.
 */

const API_BASE = '';

// ============================================================
// Tab Navigation
// ============================================================
document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
        btn.classList.add('active');
        const tab = btn.dataset.tab;
        document.getElementById(`content-${tab}`).classList.add('active');

        // Load data for the tab
        if (tab === 'graph') loadGraphData();
        if (tab === 'timeline') loadEquipmentList();
    });
});

// ============================================================
// System Health Check
// ============================================================
async function checkHealth() {
    try {
        const res = await fetch(`${API_BASE}/health`);
        const data = await res.json();
        const el = document.getElementById('system-status');
        const dot = el.querySelector('.status-dot');
        const text = el.querySelector('.status-text');

        if (data.status === 'healthy') {
            text.textContent = 'All Systems Online';
            el.classList.remove('error');
        } else {
            const active = Object.entries(data.services).filter(([_, v]) => v).length;
            const total = Object.keys(data.services).length;
            text.textContent = `${active}/${total} Services`;
            if (active < total / 2) el.classList.add('error');
        }

        // Load initial data
        loadGraphStats();
        loadTelemetry();
    } catch (e) {
        const el = document.getElementById('system-status');
        el.querySelector('.status-text').textContent = 'Offline';
        el.classList.add('error');
    }
}

// ============================================================
// Graph Stats
// ============================================================
async function loadGraphStats() {
    try {
        const res = await fetch(`${API_BASE}/api/v1/graph/stats`);
        const data = await res.json();
        const stats = data.stats;
        const map = {
            'stat-equipment': stats.equipment || 0,
            'stat-documents': stats.document || 0,
            'stat-events': stats.event || 0,
            'stat-relationships': stats.relationships || 0,
            'stat-persons': stats.person || 0,
            'stat-regulations': stats.regulation || 0,
        };
        for (const [id, val] of Object.entries(map)) {
            const el = document.getElementById(id);
            if (el) animateCounter(el, val);
        }
    } catch (e) {
        console.warn('Graph stats unavailable:', e);
    }
}

function animateCounter(el, target) {
    const duration = 800;
    const start = parseInt(el.textContent) || 0;
    const range = target - start;
    const startTime = performance.now();

    function update(now) {
        const elapsed = now - startTime;
        const progress = Math.min(elapsed / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        el.textContent = Math.round(start + range * eased);
        if (progress < 1) requestAnimationFrame(update);
    }
    requestAnimationFrame(update);
}

// ============================================================
// Telemetry
// ============================================================
async function loadTelemetry() {
    try {
        const res = await fetch(`${API_BASE}/api/v1/telemetry/latest`);
        const data = await res.json();
        const container = document.getElementById('telemetry-display');

        if (!data.readings || data.readings.length === 0) {
            container.innerHTML = '<p class="panel-hint">No telemetry data yet. Start Docker services to enable the SCADA simulator.</p>';
            return;
        }

        container.innerHTML = data.readings.map(r => {
            let cls = '';
            if (r.status_code === 2) cls = 'danger';
            else if (r.status_code === 1) cls = 'alarm';

            return `<div class="telemetry-reading">
                <span class="telemetry-tag">${r.tag_id}</span>
                <span class="telemetry-value ${cls}">${r.val} ${r.unit}</span>
            </div>`;
        }).join('');
    } catch (e) {
        document.getElementById('telemetry-display').innerHTML =
            '<p class="panel-hint">Telemetry unavailable — database may be offline.</p>';
    }
}

// ============================================================
// File Upload / Drag & Drop
// ============================================================
const dropZone = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');

if (dropZone) {
    ['dragenter', 'dragover'].forEach(evt => {
        dropZone.addEventListener(evt, e => { e.preventDefault(); dropZone.classList.add('drag-over'); });
    });
    ['dragleave', 'drop'].forEach(evt => {
        dropZone.addEventListener(evt, e => { e.preventDefault(); dropZone.classList.remove('drag-over'); });
    });
    dropZone.addEventListener('drop', e => {
        const files = e.dataTransfer.files;
        handleFiles(files);
    });
}

if (fileInput) {
    fileInput.addEventListener('change', () => handleFiles(fileInput.files));
}

async function handleFiles(files) {
    for (const file of files) {
        await uploadFile(file);
    }
    // Refresh stats after upload
    loadGraphStats();
}

async function uploadFile(file) {
    const resultsDiv = document.getElementById('upload-results');

    // Show uploading state
    const item = document.createElement('div');
    item.className = 'upload-result-item';
    item.innerHTML = `
        <span class="result-icon">⏳</span>
        <div class="result-details">
            <div class="result-filename">${file.name}</div>
            <div class="result-meta">Processing...</div>
        </div>
    `;
    resultsDiv.prepend(item);

    try {
        const formData = new FormData();
        formData.append('file', file);

        const res = await fetch(`${API_BASE}/api/v1/documents/ingest`, {
            method: 'POST',
            body: formData,
        });

        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();

        item.className = 'upload-result-item success';
        item.innerHTML = `
            <span class="result-icon">✅</span>
            <div class="result-details">
                <div class="result-filename">${data.filename}</div>
                <div class="result-meta">
                    Type: ${data.doc_type} · ID: ${data.document_id} · 
                    Entities: ${data.entities_found || 0} · Graph nodes: ${data.graph_nodes_created || 0}
                </div>
            </div>
        `;
    } catch (e) {
        item.className = 'upload-result-item error';
        item.innerHTML = `
            <span class="result-icon">❌</span>
            <div class="result-details">
                <div class="result-filename">${file.name}</div>
                <div class="result-meta">Upload failed: ${e.message}</div>
            </div>
        `;
    }
}

// ============================================================
// Chat / Reasoning
// ============================================================
function askExample(query) {
    document.getElementById('chat-input').value = query;
    sendQuery();
}

async function sendQuery() {
    const input = document.getElementById('chat-input');
    const query = input.value.trim();
    if (!query) return;

    const enableDebate = document.getElementById('enable-debate').checked;
    input.value = '';

    // Add user message
    const messages = document.getElementById('chat-messages');
    const welcome = messages.querySelector('.chat-welcome');
    if (welcome) welcome.remove();

    messages.innerHTML += `
        <div class="msg msg-user">
            <div class="msg-bubble">${escapeHtml(query)}</div>
        </div>
    `;

    // Show loading
    const loadingId = `loading-${Date.now()}`;
    messages.innerHTML += `
        <div class="msg msg-system" id="${loadingId}">
            <div class="msg-bubble">
                <div class="loading-spinner"><div class="spinner"></div></div>
                <p style="text-align:center;color:var(--text-muted);font-size:0.82rem;margin-top:12px">
                    Retrieving evidence • Running agent debate • Validating physics constraints...
                </p>
            </div>
        </div>
    `;
    messages.scrollTop = messages.scrollHeight;

    try {
        const res = await fetch(`${API_BASE}/api/v1/reasoning/query`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                query: query,
                user_context: {
                    user_id: 'web_user',
                    role: 'Field Technician',
                    location_gps: [19.0760, 72.8777],
                },
                enable_agent_debate: enableDebate,
            }),
        });

        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();

        // Remove loading
        document.getElementById(loadingId)?.remove();

        // Render response
        renderResponse(data, messages);
        renderEvidencePanel(data);
    } catch (e) {
        document.getElementById(loadingId)?.remove();
        messages.innerHTML += `
            <div class="msg msg-system">
                <div class="msg-bubble">
                    <p style="color:var(--accent-rose)">⚠️ Error: ${e.message}</p>
                    <p style="color:var(--text-muted);font-size:0.82rem;margin-top:8px">
                        Make sure Docker services (Neo4j, PostgreSQL) are running and the backend is started.
                    </p>
                </div>
            </div>
        `;
    }

    messages.scrollTop = messages.scrollHeight;
}

function renderResponse(data, container) {
    const recClass = `rec-${data.recommendation}`;
    const recIcon = {
        'APPROVE': '✅', 'REJECT': '🚫', 'CAUTION': '⚠️',
        'INSUFFICIENT_EVIDENCE': 'ℹ️',
    }[data.recommendation] || '❓';

    const dciColor = data.confidence_score >= 70 ? 'var(--status-approve)' :
                     data.confidence_score >= 40 ? 'var(--status-caution)' :
                     'var(--status-reject)';

    let physicsHtml = '';
    if (data.physics_gate_result) {
        const pg = data.physics_gate_result;
        physicsHtml = `
            <div class="physics-gate-badge ${pg.passed ? 'physics-pass' : 'physics-fail'}">
                ${pg.passed ? '✅ Physics Gate: PASS' : '🚫 Physics Gate: FAIL — ' + (pg.violations?.[0]?.description || 'Constraint violated')}
            </div>
        `;
    }

    let contradictionsHtml = '';
    if (data.contradictions_found && data.contradictions_found.length > 0) {
        contradictionsHtml = `
            <div style="margin-top:12px;padding:10px;background:rgba(239,68,68,0.06);border:1px solid rgba(239,68,68,0.15);border-radius:8px;">
                <strong style="color:var(--accent-rose);font-size:0.82rem;">⚠️ ${data.contradictions_found.length} Contradiction(s) Found</strong>
                ${data.contradictions_found.map(c => `<p style="font-size:0.78rem;color:var(--text-secondary);margin-top:4px;">${c.description}</p>`).join('')}
            </div>
        `;
    }

    container.innerHTML += `
        <div class="msg msg-system">
            <div class="msg-bubble">
                <div class="msg-header">
                    <span class="msg-label">AXIOM Response</span>
                </div>
                <div class="msg-recommendation ${recClass}">
                    ${recIcon} ${data.recommendation}
                </div>
                ${physicsHtml}
                <div class="msg-body">${data.summary || ''}</div>
                ${contradictionsHtml}
                <div class="msg-dci">
                    <span class="dci-score" style="color:${dciColor}">${data.confidence_score?.toFixed(1) || '—'}</span>
                    <span class="dci-label"> / 100 Decision Confidence Index</span>
                </div>
            </div>
        </div>
    `;
}

function renderEvidencePanel(data) {
    const panel = document.getElementById('evidence-panel');
    let html = '<h3>📋 Evidence Panel</h3>';

    // Agent Opinions
    if (data.agent_opinions && Object.keys(data.agent_opinions).length > 0) {
        html += '<div class="section-title">Agent Opinions</div>';
        for (const [name, op] of Object.entries(data.agent_opinions)) {
            const recColor = { 'APPROVE': 'var(--status-approve)', 'REJECT': 'var(--status-reject)', 'CAUTION': 'var(--status-caution)' }[op.recommendation] || 'var(--text-muted)';
            html += `
                <div class="agent-opinion ${op.recommendation}">
                    <div class="agent-name">${name.replace(/_/g, ' ')}</div>
                    <span class="agent-rec" style="color:${recColor};background:${recColor}15">${op.recommendation} (${(op.confidence * 100).toFixed(0)}%)</span>
                    <div class="agent-reason">${op.reason || ''}</div>
                </div>
            `;
        }
    }

    // Evidence Trace
    if (data.evidence_trace && data.evidence_trace.length > 0) {
        html += '<div class="section-title">Evidence Sources</div>';
        for (const ev of data.evidence_trace) {
            html += `
                <div class="evidence-item">
                    <div class="evidence-title">${ev.source_title}</div>
                    <div class="evidence-quote">"${ev.exact_quote}"</div>
                </div>
            `;
        }
    }

    // Contradictions
    if (data.contradictions_found && data.contradictions_found.length > 0) {
        html += '<div class="section-title">⚠️ Contradictions</div>';
        for (const c of data.contradictions_found) {
            html += `
                <div class="contradiction-item">
                    <div class="contradiction-title">${c.type}</div>
                    <div class="contradiction-desc">${c.description}</div>
                </div>
            `;
        }
    }

    // Missing Information
    if (data.missing_information && data.missing_information.length > 0) {
        html += '<div class="section-title">Missing Information</div>';
        for (const m of data.missing_information) {
            html += `<p style="font-size:0.78rem;color:var(--text-muted);margin-bottom:4px;">• ${m}</p>`;
        }
    }

    // Debate Transcript
    if (data.debate_transcript && data.debate_transcript.length > 0) {
        html += '<div class="section-title">Debate Transcript</div>';
        const turns = {};
        for (const entry of data.debate_transcript) {
            if (!turns[entry.turn_number]) turns[entry.turn_number] = [];
            turns[entry.turn_number].push(entry);
        }
        for (const [turn, entries] of Object.entries(turns)) {
            html += `<p style="font-size:0.72rem;color:var(--accent-violet);font-weight:700;margin:8px 0 4px;">Turn ${turn}</p>`;
            for (const e of entries) {
                html += `<p style="font-size:0.75rem;color:var(--text-secondary);margin-bottom:2px;"><strong>${e.agent_name.replace(/_/g, ' ')}:</strong> ${e.position} (${(e.revised_confidence * 100).toFixed(0)}%)</p>`;
            }
        }
    }

    panel.innerHTML = html;
}

// ============================================================
// Timeline
// ============================================================
async function loadEquipmentList() {
    try {
        const res = await fetch(`${API_BASE}/api/v1/graph/equipment`);
        const data = await res.json();
        const select = document.getElementById('timeline-equipment');
        select.innerHTML = '<option value="">Select equipment...</option>';
        for (const eq of data.equipment || []) {
            select.innerHTML += `<option value="${eq.tag}">${eq.tag} — ${eq.name}</option>`;
        }
    } catch (e) {
        console.warn('Equipment list unavailable:', e);
    }
}

async function loadTimeline() {
    const tag = document.getElementById('timeline-equipment').value;
    if (!tag) return;

    const view = document.getElementById('timeline-view');
    view.innerHTML = '<div class="loading-spinner"><div class="spinner"></div></div>';

    try {
        const res = await fetch(`${API_BASE}/api/v1/timeline/${encodeURIComponent(tag)}`);
        const data = await res.json();

        if (!data.events || data.events.length === 0) {
            view.innerHTML = '<p class="panel-hint">No events found for this equipment.</p>';
            return;
        }

        let html = `<h3>📊 ${data.equipment_tag} — ${data.equipment_name}</h3>`;
        html += `<p style="color:var(--text-muted);font-size:0.82rem;margin-bottom:20px;">${data.count} events in timeline</p>`;

        for (const evt of data.events) {
            const etype = evt.event_type || 'unknown';
            const badgeClass = `badge-${etype}`;
            const time = evt.timestamp ? new Date(evt.timestamp).toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }) : '—';

            html += `
                <div class="timeline-event ${etype}">
                    <div class="event-time">${time}</div>
                    <div class="event-content">
                        <span class="event-type-badge ${badgeClass}">${etype.replace('_', ' ')}</span>
                        <div class="event-desc">${evt.description || ''}</div>
                        ${evt.root_cause ? `<div class="event-meta"><strong>Root Cause:</strong> ${evt.root_cause}</div>` : ''}
                        ${evt.corrective_action ? `<div class="event-meta"><strong>Action:</strong> ${evt.corrective_action}</div>` : ''}
                        ${evt.performed_by ? `<div class="event-meta"><strong>By:</strong> ${evt.performed_by}</div>` : ''}
                        ${evt.document_title ? `<div class="event-meta">📄 ${evt.document_title}</div>` : ''}
                    </div>
                </div>
            `;
        }

        view.innerHTML = html;
    } catch (e) {
        view.innerHTML = `<p style="color:var(--accent-rose)">Error loading timeline: ${e.message}</p>`;
    }
}

// ============================================================
// Graph Tab
// ============================================================
async function loadGraphData() {
    // Load contradictions
    try {
        const res = await fetch(`${API_BASE}/api/v1/graph/contradictions`);
        const data = await res.json();
        const container = document.getElementById('contradictions-list');

        if (!data.contradictions || data.contradictions.length === 0) {
            container.innerHTML = '<p class="panel-hint">No contradictions detected in the knowledge graph.</p>';
        } else {
            container.innerHTML = data.contradictions.map(c => `
                <div class="contradiction-item">
                    <div class="contradiction-title">
                        ${c.field || 'Document Conflict'}: ${c.old_value || ''} → ${c.new_value || ''}
                    </div>
                    <div class="contradiction-desc">
                        ${c.newer_title || ''} supersedes ${c.older_title || ''}.
                        Reason: ${c.reason || 'N/A'}
                    </div>
                </div>
            `).join('');
        }
    } catch (e) {
        document.getElementById('contradictions-list').innerHTML =
            '<p class="panel-hint">Cannot load contradictions — check backend connection.</p>';
    }

    // Load equipment registry
    try {
        const res = await fetch(`${API_BASE}/api/v1/graph/equipment`);
        const data = await res.json();
        const container = document.getElementById('equipment-registry');

        if (!data.equipment || data.equipment.length === 0) {
            container.innerHTML = '<p class="panel-hint">No equipment in graph. Run the seed script first.</p>';
        } else {
            container.innerHTML = data.equipment.map(eq => {
                const stateClass = `state-${eq.operating_state || 'operational'}`;
                return `
                    <div class="equipment-card" onclick="showEquipmentDetail('${eq.tag}')">
                        <span class="eq-tag">${eq.tag}</span>
                        <span class="eq-name">${eq.name}</span>
                        <span class="eq-class">${eq.equipment_class || '—'}</span>
                        <span class="eq-state ${stateClass}">${eq.operating_state || '—'}</span>
                    </div>
                `;
            }).join('');
        }
    } catch (e) {
        document.getElementById('equipment-registry').innerHTML =
            '<p class="panel-hint">Cannot load equipment — check backend connection.</p>';
    }
}

async function showEquipmentDetail(tag) {
    // Switch to timeline tab with this equipment pre-selected
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
    document.getElementById('tab-timeline').classList.add('active');
    document.getElementById('content-timeline').classList.add('active');

    await loadEquipmentList();
    document.getElementById('timeline-equipment').value = tag;
    loadTimeline();
}

// ============================================================
// Utilities
// ============================================================
function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

// ============================================================
// Initialize
// ============================================================
document.addEventListener('DOMContentLoaded', () => {
    checkHealth();
    // Auto-refresh telemetry every 10 seconds
    setInterval(loadTelemetry, 10000);
});
