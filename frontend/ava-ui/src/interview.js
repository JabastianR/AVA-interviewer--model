/*
 * interview.js — Ava IS the interviewer; the Mock-Live engine is her brain.
 *
 *   BODY  (main.js)      : Ava's face and voice, her ears (microphone / typing), captions, barge-in, avatar credits
 *   BRAIN (Docker "brain"): resume reading, 12-slot plan, adaptive questions, coding round, scoring, pacing, report
 *   THIS FILE            : the nervous system between them — one WebSocket plus every Mock-Live feature on Ava's screen:
 *      setup form + resume upload · session bar (phases, timer, pacing) · "brain" panel (topic / concept graph) ·
 *      candidate camera · Monaco code workspace (run / submit / hint, 15-minute countdown) · anti-cheat telemetry
 *      (tab switch, window blur, large paste) · skip / end · reconnect · full scored report with PDF download.
 *
 * main.js hands in helpers (h) and calls interview.answer(text) for everything the candidate says or types.
 */
export function createInterview(h) {
  const $ = h.$;
  const S = {
    ws: null, sid: null, active: false, waiting: false, ending: false, reportShown: false,
    startedAt: 0, timerT: null, retries: 0,
    phase: 'INIT', qIndex: 0, maxTech: 8, dept: '', pacing: '', violations: 0, lastProctorAt: 0,
    challengeKey: '', codeEndsAt: 0, codeT: null, camStream: null, monaco: null, editor: null, monacoTried: false, lang: 'python',
  };

  const PHASES = [['INTRO', 'Intro'], ['TECHNICAL', 'Technical'], ['CODING', 'Coding'], ['HR', 'HR'], ['EVALUATION', 'Report']];
  const wsUrl = id => (location.protocol === 'https:' ? 'wss:' : 'ws:') + '//' + location.host + '/ws/interview/' + encodeURIComponent(id) + '?tts=0';   // Ava speaks with her own voice: no server audio
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const send = obj => { if (S.ws && S.ws.readyState === 1) { S.ws.send(JSON.stringify(obj)); return true; } return false; };
  const fmt = v => (v == null ? '' : typeof v === 'string' ? v : JSON.stringify(v));
  const mmss = s => String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(Math.max(0, s) % 60).padStart(2, '0');

  /* =============================== session bar + brain panel =============================== */
  function renderBar() {
    const bar = $('sbar'); bar.innerHTML = '';
    const idx = Math.max(0, PHASES.findIndex(p => p[0] === S.phase));
    PHASES.forEach((p, i) => bar.appendChild(el('span', 'ph' + (i === idx ? ' now' : i < idx ? ' done' : ''), p[1])));
    const q = el('span', 'chip', S.phase === 'TECHNICAL' ? 'Q ' + Math.min(S.qIndex, S.maxTech) + '/' + S.maxTech : S.phase === 'HR' ? 'HR round' : S.phase === 'CODING' ? 'Coding' : S.dept || '');
    bar.appendChild(q);
    if (S.pacing) bar.appendChild(el('span', 'chip pace-' + String(S.pacing).toLowerCase(), 'Pace: ' + S.pacing));
    const v = el('span', 'chip' + (S.violations ? ' warn' : ''), '🛡 ' + S.violations + '/3'); v.title = 'Integrity alerts (tab switches, large pastes)'; bar.appendChild(v);
    bar.appendChild(el('span', 'chip', $('liveTimer').textContent || ''));
  }
  function renderBrain(m) {
    if (!m) return;
    const box = $('brainBody');
    const path = Array.isArray(m.graph_path_traversed) ? m.graph_path_traversed : [];
    const rows = [
      ['Topic node', m.graph_node || '—'],
      ['Question style', (m.graph_archetype || '—').toString().replace(/_/g, ' ').toLowerCase()],
      ['Depth', m.graph_depth_level != null ? 'level ' + m.graph_depth_level : '—'],
      ['Concepts touched', String(path.length)],
      ['Source', m.slot_source || '—'],
    ];
    box.innerHTML = '';
    rows.forEach(r => { const d = el('div', 'br'); d.appendChild(el('span', '', r[0])); d.appendChild(el('b', '', r[1])); box.appendChild(d); });
  }
  function tick() {
    const s = Math.floor((Date.now() - S.startedAt) / 1000);
    $('liveTimer').textContent = '⏱ ' + mmss(s);
    renderBar();
  }

  /* =============================== camera (candidate preview) =============================== */
  async function camOn() {
    if (S.camStream) return;
    try {
      S.camStream = await navigator.mediaDevices.getUserMedia({ video: { width: 320, height: 240 }, audio: false });
      $('camVid').srcObject = S.camStream; $('camBox').hidden = false; $('camBtn').classList.add('on');
    } catch (_) { h.sys('Camera not available — continuing without the preview.'); }
  }
  function camOff() {
    if (S.camStream) { S.camStream.getTracks().forEach(t => t.stop()); S.camStream = null; }
    $('camVid').srcObject = null; $('camBox').hidden = true; $('camBtn').classList.remove('on');
  }

  /* =============================== proctoring (anti-cheat telemetry) =============================== */
  function proctor(event, details) {
    if (!S.active || S.phase === 'INTRO') return;
    const now = Date.now(); if (now - S.lastProctorAt < 15000) return;   // one alert per 15 s at most
    S.lastProctorAt = now; send({ type: 'proctor_event', event, details });
  }
  document.addEventListener('visibilitychange', () => { if (document.hidden) proctor('tab_switch', 'Candidate left the interview tab'); });
  addEventListener('blur', () => { if (S.phase === 'CODING') proctor('blur', 'Window lost focus during the coding round'); });

  /* =============================== start / stop =============================== */
  async function start() {
    if (S.active) return;
    const name = $('liveName').value.trim() || 'Candidate';
    const role = $('liveRole').value.trim() || 'Software Engineer';
    const custom = $('liveDeptOther').value.trim();
    const dept = custom || $('liveDept').value;
    const fd = new FormData();
    fd.append('username', name); fd.append('role', role); fd.append('domain', dept); fd.append('department', dept);
    const f = $('liveResume').files[0]; if (f) fd.append('file', f, f.name);
    $('liveStart').disabled = true; $('liveStart').textContent = 'Preparing…';
    h.setStatus('Reading your resume and planning the interview…', 'wait');
    try {
      const r = await fetch('/api/interview/start', { method: 'POST', body: fd });
      if (!r.ok) { let t = ''; try { t = (await r.json()).detail || ''; } catch (_) {} throw new Error(t || ('server answered ' + r.status)); }
      const j = await r.json();
      beginSession(j, dept, true);
    } catch (e) {
      h.sys('We could not start your interview (' + e.message + '). Please wait a moment and try again.');
      h.setStatus('Interview engine unavailable', 'bad');
    } finally { $('liveStart').disabled = false; $('liveStart').textContent = 'Start interview'; }
  }

  /** Opens the live session on the engine's reply. `wantCam`: show the candidate camera preview. */
  function beginSession(j, deptFallback, wantCam) {
    Object.assign(S, { sid: j.sessionId, active: true, waiting: true, ending: false, retries: 0, reportShown: false, challengeKey: '', phase: 'INTRO', qIndex: 0, violations: 0, dept: j.department_label || deptFallback || '', pacing: '' });
    S.startedAt = Date.now(); clearInterval(S.timerT); S.timerT = setInterval(tick, 1000);
    h.onActive(true); setUi(true); tick(); if (wantCam) camOn();
    h.sys('Interview started · ' + S.dept + (j.total_topics_queued ? ' · ' + j.total_topics_queued + ' topics from your resume' : ''));
    connect();
  }

  /* ---- Arrival from Mock-Live's landing + details pages (?session=...) ---- */
  function readHandoff() {
    const q = new URLSearchParams(location.search); const sid = q.get('session');
    if (!sid || !/^[0-9a-fA-F-]{8,64}$/.test(sid)) return null;
    let hs = {}; try { hs = JSON.parse(sessionStorage.getItem('ava_handoff') || '{}'); } catch (_) {}
    if (hs.sessionId && hs.sessionId !== sid) hs = {};
    return { sessionId: sid, name: hs.name || '', departmentLabel: hs.departmentLabel || '', totalTopics: hs.totalTopics, camera: q.get('camera') === '1' || !!hs.camera };
  }
  function showBegin() {
    const hd = readHandoff(); if (!hd || S.active) return false;
    $('beginHi').textContent = hd.name ? 'Hi ' + hd.name + ', your interview is ready' : 'Your interview is ready';
    $('beginSub').textContent = (hd.departmentLabel ? hd.departmentLabel + ' · ' : '') + 'Ava has read your details and will ask you questions out loud. Allow your microphone when the browser asks.';
    $('beginOverlay').hidden = false;
    $('beginBtn').onclick = () => {                          // the click is also what lets the browser play Ava's voice
      $('beginOverlay').hidden = true;
      beginSession({ sessionId: hd.sessionId, department_label: hd.departmentLabel, total_topics_queued: hd.totalTopics }, hd.departmentLabel, hd.camera);
    };
    return true;
  }

  function setUi(on) {
    $('liveBtn').hidden = on; $('liveEnd').hidden = !on; $('liveSkip').hidden = !on; $('liveTimer').hidden = !on;
    $('sbar').hidden = !on; $('brainBox').hidden = !on; $('camBtn').hidden = !on;
    if (on) $('livePanel').hidden = true;
    if (!on) { hideCode(); camOff(); clearInterval(S.timerT); $('liveTimer').textContent = ''; }
  }

  function connect() {
    const ws = new WebSocket(wsUrl(S.sid)); S.ws = ws;
    ws.onopen = () => { if (S.retries === 0) send({ type: 'ready_signal' }); };
    ws.onmessage = ev => { let m; try { m = JSON.parse(ev.data); } catch (_) { return; } handle(m); };
    ws.onclose = () => {
      if (S.ws !== ws) return;
      if (S.active && !S.ending && !S.reportShown) {
        if (S.retries < 3) { S.retries++; h.sys('Connection to the interview engine lost — reconnecting (' + S.retries + '/3)…'); setTimeout(() => { if (S.active) connect(); }, 1500); }
        else h.sys('The interview engine disconnected. Press ⏹ End and start again.');
      }
    };
    ws.onerror = () => {};
  }

  function stop(silent) {
    const was = S.active;
    S.active = false; S.waiting = false; S.ending = true;
    try { S.ws && S.ws.close(); } catch (_) {}
    S.ws = null; h.onActive(false); setUi(false);
    if (was && !silent) h.setStatus('Interview ended', 'ok');
  }

  /* =============================== messages from the brain =============================== */
  function handle(m) {
    switch (m.type) {
      case 'status': h.setStatus(m.message || 'Thinking…', 'wait'); break;
      case 'user_transcription': break;
      case 'proctor_warning':
        S.violations = m.violations || m.total_violations || S.violations + 1; renderBar();
        h.sys('⚠ Integrity alert ' + S.violations + '/3 — please stay on this tab and answer in your own words.'); break;
      case 'error':
        S.waiting = false; h.sys('Interview engine: ' + (m.message || 'error'));
        if (/not initialized/i.test(m.message || '')) stop(true); break;
      case 'code_result': S.waiting = false; showCodeResult(m); break;
      case 'reconnected': case 'question': S.retries = 0; S.waiting = false; onQuestion(m); break;
      case 'completed': S.waiting = false; onCompleted(m); break;
      default: break;
    }
  }

  function onQuestion(m) {
    if (m.phase) S.phase = m.phase;
    if (m.question_index != null) S.qIndex = m.question_index;
    if (m.pacing_mode) S.pacing = m.pacing_mode;
    if (m.department_label) S.dept = m.department_label;
    renderBar(); renderBrain(m);
    const full = m.question || '';
    if (full.startsWith('__')) return;                       // internal marker, never spoken
    const isCode = m.phase === 'CODING' || m.question_type === 'coding_challenge';
    let spoken = full;
    if (isCode) {
      const parts = full.split('\n---\n');
      spoken = parts[0];
      showCode(m, parts.length > 1 ? parts.slice(1).join('\n---\n') : '');
    } else hideCode();
    h.say(spoken, m.question_type);
  }

  function onCompleted(m) {
    S.ending = true; S.reportShown = true; S.phase = 'EVALUATION';
    if (m.closing_text) h.say(m.closing_text, 'closing');
    if (m.report) renderReport(m.report);
    S.active = false; S.waiting = false;
    try { S.ws && S.ws.close(); } catch (_) {}
    S.ws = null; h.onActive(false); setUi(false);
    h.setStatus('Interview complete', 'ok');
  }

  /* =============================== report =============================== */
  function renderReport(r) {
    const num = v => (v == null || isNaN(+v)) ? null : Math.round(+v);
    const card = el('div', 'm card-msg report');
    card.appendChild(el('b', '', '📋 Placement report — ' + (r.candidate_name || '')));
    const top = el('div', 'rp-top');
    top.appendChild(el('div', 'rp-big', (num(r.overall_score) ?? '–') + '/100'));
    const side = el('div', ''); side.appendChild(el('div', '', 'Placement score ' + (r.fps != null ? r.fps : '–') + '/10'));
    side.appendChild(el('div', 'rp-verdict', [r.campus_verdict, r.readiness_band].filter(Boolean).join(' · '))); top.appendChild(side);
    card.appendChild(top);
    [['Technical', r.technical_score], ['Coding', r.coding_score], ['HR', r.hr_score]].forEach(([k, v]) => {
      const n = num(v); const row = el('div', 'rp-row'); row.appendChild(el('span', '', k));
      const bar = el('div', 'rp-bar'); const fill = el('i', ''); fill.style.width = (n || 0) + '%'; bar.appendChild(fill); row.appendChild(bar);
      row.appendChild(el('b', '', n == null ? '–' : String(n))); card.appendChild(row);
    });
    const para = (t, txt) => { if (!txt) return; card.appendChild(el('div', 'rp-h', t)); card.appendChild(el('div', '', txt)); };
    para('Summary', r.performance_summary); para('Verdict reasoning', r.verdict_reasoning);
    para('Technical round', r.technical_performance); para('Coding round', r.coding_performance); para('HR round', r.hr_performance);
    const list = (t, arr) => {
      if (!Array.isArray(arr) || !arr.length) return;
      card.appendChild(el('div', 'rp-h', t));
      arr.slice(0, 8).forEach(x => card.appendChild(el('div', '', '• ' + (typeof x === 'string' ? x : x.topic ? (x.topic + (x.action ? ': ' + x.action : '')) : JSON.stringify(x)))));
    };
    list('Strengths', r.strengths); list('Work on', r.areas_for_improvement); list('Study roadmap', r.study_roadmap || r.career_roadmaps); list('Notable moments', r.notable_moments);
    const a = el('a', 'rp-pdf', '⬇ Download full PDF report');
    a.href = '/api/interview/' + encodeURIComponent(S.sid || r.session_id) + '/download-pdf'; a.target = '_blank'; a.rel = 'noopener';
    card.appendChild(a);
    $('log').appendChild(card); $('log').scrollTop = $('log').scrollHeight;
  }

  /* =============================== coding workspace (Monaco) =============================== */
  const MONACO = 'https://cdn.jsdelivr.net/npm/monaco-editor@0.52.0/min/vs';
  function loadMonaco() {
    if (S.monaco || S.monacoTried) return Promise.resolve(S.monaco);
    S.monacoTried = true;
    return new Promise(res => {
      const s = document.createElement('script'); s.src = MONACO + '/loader.js';
      s.onerror = () => res(null);
      s.onload = () => {
        try { window.require.config({ paths: { vs: MONACO } }); window.require(['vs/editor/editor.main'], () => { S.monaco = window.monaco; res(S.monaco); }, () => res(null)); }
        catch (_) { res(null); }
      };
      document.head.appendChild(s); setTimeout(() => res(S.monaco), 12000);
    });
  }
  const monacoLang = l => ({ python: 'python', javascript: 'javascript', java: 'java', cpp: 'cpp', c: 'c' }[l] || 'python');
  const getCode = () => (S.editor ? S.editor.getValue() : $('codeEd').value);
  const setCode = v => { if (S.editor) S.editor.setValue(v || ''); else $('codeEd').value = v || ''; };

  async function mountEditor(initial) {
    const mon = await loadMonaco();
    if (mon && !S.editor) {
      $('codeEd').hidden = true; $('monacoHost').hidden = false;
      S.editor = mon.editor.create($('monacoHost'), { value: initial || '', language: monacoLang(S.lang), theme: 'vs-dark', automaticLayout: true, fontSize: 14, minimap: { enabled: false }, scrollBeyondLastLine: false, tabSize: 4 });
      S.editor.onDidPaste(ev => { try { const len = S.editor.getModel().getValueInRange(ev.range).length; if (len > 40) { $('codeAlert').textContent = '⚠ Large paste (' + len + ' chars) — logged'; setTimeout(() => ($('codeAlert').textContent = ''), 4000); proctor('paste_large_block', 'Large block pasted into the editor (' + len + ' chars)'); } } catch (_) {} });
      S.editor.onKeyDown(() => h.touch());
    } else if (S.editor) { S.editor.setValue(initial || ''); }
    else setCode(initial);
  }

  function showCode(m, bodyText) {
    const cd = m.coding_challenge_data || {};
    const key = (cd.title || '') + '|' + (bodyText || '').slice(0, 80);
    document.body.classList.add('coding'); $('codeWs').hidden = false;
    if (key === S.challengeKey) return;                                   // follow-up on the same problem: keep what was typed
    S.challengeKey = key; S.lang = m.coding_language || S.lang || 'python';
    $('codeTitle').textContent = cd.title || 'Coding challenge';
    $('codeLangSel').value = S.lang;
    const parts = [cd.description || bodyText || ''];
    if (Array.isArray(cd.constraints) && cd.constraints.length) parts.push('\nConstraints:\n• ' + cd.constraints.join('\n• '));
    const samples = cd.sample_tests || m.coding_sample_tests || [];
    if (Array.isArray(samples) && samples.length) { parts.push('\nExamples:'); samples.slice(0, 3).forEach((s, i) => parts.push((i + 1) + ') input: ' + fmt(s.input ?? s.args ?? s.stdin) + '  →  expected: ' + fmt(s.expected ?? s.expected_output ?? s.output))); }
    $('codeDesc').textContent = parts.join('\n');
    $('codeOut').textContent = '';
    mountEditor(m.coding_starter_code || cd.starter_code || '').then(() => { if (S.editor && S.monaco) S.monaco.editor.setModelLanguage(S.editor.getModel(), monacoLang(S.lang)); });
    S.codeEndsAt = Date.now() + 15 * 60 * 1000; clearInterval(S.codeT);
    S.codeT = setInterval(() => { const left = Math.round((S.codeEndsAt - Date.now()) / 1000); $('codeClock').textContent = '⏳ ' + mmss(left); $('codeClock').classList.toggle('warn', left < 120); }, 1000);
  }
  function hideCode() { document.body.classList.remove('coding'); $('codeWs').hidden = true; S.challengeKey = ''; clearInterval(S.codeT); }

  function showCodeResult(m) {
    const lines = [];
    lines.push((m.total_count ? ((m.is_test_run ? 'Test run: ' : 'Submission: ') + m.passed_count + '/' + m.total_count + ' tests passed' + (m.passed ? ' ✔' : '')) : (m.status || 'Finished')) + (m.time ? '  (' + m.time + 's)' : ''));
    (m.test_results || []).slice(0, 8).forEach((t, i) => {
      const ok = t.passed === true || t.status === 'passed';
      lines.push((ok ? '✔ ' : '✘ ') + 'test ' + (i + 1) + (ok ? '' : '  expected ' + fmt(t.expected ?? t.expected_output) + '  got ' + fmt(t.actual ?? t.output ?? t.stdout)));
    });
    if (m.stdout) lines.push('\n' + String(m.stdout).trim());
    if (m.stderr) lines.push('\n' + String(m.stderr).trim());
    $('codeOut').textContent = lines.join('\n');
  }

  function codeAction(type) {
    if (!S.active || S.waiting) return;
    const code = getCode();
    if (!code.trim() && type !== 'request_hint') { $('codeOut').textContent = 'Write some code first.'; return; }
    h.touch(); S.waiting = true;
    $('codeOut').textContent = type === 'code_run' ? 'Running your tests…' : type === 'code_submission' ? 'Submitting…' : 'Asking Ava for a hint…';
    send(type === 'request_hint' ? { type, code } : { type, code, language: S.lang });
  }

  /* =============================== wiring =============================== */
  $('liveBtn').onclick = () => { $('livePanel').hidden = !$('livePanel').hidden; };
  $('liveCancel').onclick = () => { $('livePanel').hidden = true; };
  $('liveStart').onclick = start;
  $('liveEnd').onclick = () => { if (!S.active) return; S.ending = true; S.waiting = true; h.setStatus('Ending the interview and compiling your report…', 'wait'); if (!send({ type: 'end_requested' })) stop(); };
  $('liveSkip').onclick = () => { if (S.active && !S.waiting) { S.waiting = true; send({ type: 'skip_slot' }); } };
  $('codeRun').onclick = () => codeAction('code_run');
  $('codeSubmit').onclick = () => codeAction('code_submission');
  $('codeHint').onclick = () => codeAction('request_hint');
  $('codeLangSel').onchange = e => { S.lang = e.target.value; if (S.editor && S.monaco) S.monaco.editor.setModelLanguage(S.editor.getModel(), monacoLang(S.lang)); };
  $('camBtn').onclick = () => (S.camStream ? camOff() : camOn());
  $('brainToggle').onclick = () => { $('brainBody').hidden = !$('brainBody').hidden; };
  $('codeEd').addEventListener('paste', e => { try { const t = (e.clipboardData || window.clipboardData).getData('text') || ''; if (t.length > 40) proctor('paste_large_block', 'Large block pasted into the editor (' + t.length + ' chars)'); } catch (_) {} });
  $('codeEd').addEventListener('keydown', e => {
    if (e.key === 'Tab') { e.preventDefault(); const t = e.target, s = t.selectionStart; t.value = t.value.slice(0, s) + '    ' + t.value.slice(t.selectionEnd); t.selectionStart = t.selectionEnd = s + 4; }
    h.touch();
  });
  addEventListener('beforeunload', () => { try { S.ws && S.ws.close(); } catch (_) {} });

  return {
    isActive: () => S.active,
    /** True if the answer was accepted. While the brain is still thinking, extra speech is ignored. */
    answer(text) {
      if (!S.active || S.waiting) return false;
      if (!send({ answer_text: text })) { h.sys('Not connected to the interview engine yet…'); return false; }
      S.waiting = true; h.setStatus('Ava is thinking about your answer…', 'wait');
      return true;
    },
    stop,
    available(on) { $('liveBtn').hidden = !on; },
    checkHandoff: showBegin,
  };
}
