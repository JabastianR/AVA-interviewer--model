import { LiveAvatarSession, SessionEvent, AgentEventsEnum } from '@heygen/liveavatar-web-sdk';
import { createInterview } from './interview.js';

const $ = id => document.getElementById(id);
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
const SS = window.speechSynthesis || null;
const sleep = ms => new Promise(r => setTimeout(r, ms));
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch (_) { return d; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch (_) {} }
};

// [speech tag, label, LiveAvatar code, language name, greeting (null = role greeting)]
const LANGS = [
  ['en-US', 'English (US)', 'en', 'English', null],
  ['en-IN', 'English (India)', 'en', 'English', null],
  ['hi-IN', 'Hindi · हिन्दी', 'hi', 'Hindi', 'नमस्ते, मैं आवा हूँ। आज मैं आपकी कैसे मदद कर सकती हूँ?'],
  ['ta-IN', 'Tamil · தமிழ்', 'ta', 'Tamil', 'வணக்கம், நான் ஆவா. இன்று உங்களுக்கு எப்படி உதவலாம்?'],
  ['te-IN', 'Telugu · తెలుగు', 'te', 'Telugu', 'నమస్కారం, నేను ఆవా. ఈ రోజు మీకు ఎలా సహాయం చేయగలను?'],
  ['kn-IN', 'Kannada · ಕನ್ನಡ', 'kn', 'Kannada', 'ನಮಸ್ಕಾರ, ನಾನು ಆವಾ. ಇಂದು ನಾನು ನಿಮಗೆ ಹೇಗೆ ಸಹಾಯ ಮಾಡಲಿ?'],
  ['ml-IN', 'Malayalam · മലയാളം', 'ml', 'Malayalam', 'നമസ്കാരം, ഞാൻ ആവ. ഇന്ന് എനിക്ക് നിങ്ങളെ എങ്ങനെ സഹായിക്കാം?'],
  ['bn-IN', 'Bengali · বাংলা', 'bn', 'Bengali', 'নমস্কার, আমি আভা। আজ আমি আপনাকে কীভাবে সাহায্য করতে পারি?'],
  ['mr-IN', 'Marathi · मराठी', 'mr', 'Marathi', 'नमस्कार, मी आवा आहे. आज मी तुमची कशी मदत करू शकते?'],
  ['gu-IN', 'Gujarati · ગુજરાતી', 'gu', 'Gujarati', 'નમસ્તે, હું આવા છું. આજે હું તમારી કેવી રીતે મદદ કરી શકું?'],
  ['es-ES', 'Spanish · Español', 'es', 'Spanish', 'Hola, soy Ava. ¿En qué puedo ayudarte hoy?'],
  ['fr-FR', 'French · Français', 'fr', 'French', "Bonjour, je suis Ava. Comment puis-je vous aider aujourd'hui ?"],
  ['de-DE', 'German · Deutsch', 'de', 'German', 'Hallo, ich bin Ava. Wie kann ich Ihnen heute helfen?'],
  ['it-IT', 'Italian · Italiano', 'it', 'Italian', 'Ciao, sono Ava. Come posso aiutarti oggi?'],
  ['pt-BR', 'Portuguese · Português', 'pt', 'Portuguese', 'Olá, eu sou a Ava. Como posso ajudar você hoje?'],
  ['ar-SA', 'Arabic · العربية', 'ar', 'Arabic', 'مرحبًا، أنا آفا. كيف يمكنني مساعدتك اليوم؟'],
  ['ja-JP', 'Japanese · 日本語', 'ja', 'Japanese', 'こんにちは、アヴァです。今日はどのようなご用件でしょうか？'],
  ['ko-KR', 'Korean · 한국어', 'ko', 'Korean', '안녕하세요, 저는 에이바입니다. 오늘 무엇을 도와드릴까요?'],
  ['zh-CN', 'Chinese · 中文', 'zh', 'Chinese', '你好，我是艾娃。今天有什么可以帮您的吗？']
];

/* ---------------- state ---------------- */
let role = { id: 'mock-interviewer', name: 'Mock Interviewer', greeting: 'Welcome. Tell me your name and the role you are interviewing for.', prompt: 'You are Ava, a strict interviewer.', suggest: [] };
const hist = [], transcript = [];
let session = null, booting = false, gen = 0, attempts = 0, lastStop = '';
let mode = 'video'; // 'video' (LiveAvatar) | 'voice' (built-in Web Speech fallback)
let activeSandbox = false;
let speaking = false, speakPending = 0, speakEndT = null, speakGuardT = null, gotStart = false;
let busy = false, muted = false, fatal = false, listening = false, rec = null, asleep = false;
let needGreet = true, pendingSay = [], sandbox = false, warnedSandbox = false, warnedAvatar = false, warnedCredits = false;
let idleMs = 15 * 60000, idleT = null, reconT = null, unlockHandler = null;
let capSec = 0, usedSec = 0, creditsPerMin = 2, capped = false, whisperOK = false;
let sttMode = 'browser', bargeOn = false, ccOn = true, currentAbort = null, capText = [];
let vad = null;
const VAD_TH = 0.02;
const BROWSER_ANSWER_IDLE_MS = 3000;
let browserAnswerParts = [];
let browserAnswerTimer = null;
const ttsUtterances = new Set();

const lang = () => LANGS.find(l => l[0] === $('lang').value) || LANGS[0];
const clean = s => s.replace(/^\s*#{1,6}\s+/gm, '').replace(/^\s*>\s?/gm, '').replace(/[*`_]/g, '').replace(/\p{Extended_Pictographic}/gu, '').replace(/\s+/g, ' ').trim();
const isConnected = () => (mode === 'video' && !!session) || mode === 'voice';
const isInterviewRole = () => role.id === 'mock-interviewer' || role.id === 'interview-coach';

/* ---------------- chat log ---------------- */
function log(cls, text) {
  const L = $('log'), near = L.scrollHeight - L.scrollTop - L.clientHeight < 90;
  const d = document.createElement('div');
  d.className = 'm ' + cls; d.dir = 'auto'; d.textContent = text;
  L.appendChild(d);
  if (near || cls === 'me') L.scrollTop = L.scrollHeight;
  return d;
}
function newAi() {
  const L = $('log'), d = document.createElement('div');
  d.className = 'm ai'; d.dir = 'auto';
  const t = document.createElement('span'); d.appendChild(t);
  const meta = document.createElement('div'); meta.className = 'meta'; d.appendChild(meta);
  L.appendChild(d); L.scrollTop = L.scrollHeight;
  return { el: d, t, meta };
}
function addCard(c) {
  const d = document.createElement('div'); d.className = 'm card-msg'; d.dir = 'auto';
  const b = document.createElement('b'); b.textContent = (c.icon || '') + ' ' + (c.title || '');
  d.appendChild(b); d.appendChild(document.createTextNode(c.body || ''));
  $('log').appendChild(d); $('log').scrollTop = 1e9;
  transcript.push({ role: 'Tool', text: (c.title || '') + ': ' + (c.body || '') });
}
function addSources(ai, names) {
  names.forEach(n => { const c = document.createElement('span'); c.className = 'chip'; c.textContent = '📄 ' + n; ai.meta.appendChild(c); });
}
function addFeedback(ai, question, answer) {
  ['up', 'down'].forEach(r => {
    const b = document.createElement('button'); b.className = 'fb'; b.textContent = r === 'up' ? '👍' : '👎';
    b.title = r === 'up' ? 'Good answer' : 'Bad answer';
    b.onclick = () => {
      ai.meta.querySelectorAll('.fb').forEach(x => { x.disabled = true; });
      b.classList.add('sel');
      fetch('/api/feedback', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ rating: r, question, answer, role: role.id }) }).catch(() => {});
    };
    ai.meta.appendChild(b);
  });
}
function setStatus(t, s) { $('st').textContent = t; $('dot').className = s || ''; }
function banner(t) { $('banner').hidden = !t; $('banner').textContent = t || ''; }
function onlineStatusText() { return mode === 'voice' ? 'Online (Voice)' : 'Online'; }

/* ---------------- captions ---------------- */
function renderCaps() {
  const el = $('caps'); const txt = capText.slice(-2).join(' ');
  el.hidden = !(ccOn && txt); el.firstChild.textContent = txt;
}
function showStop() { $('stopTalk').hidden = !(speaking || busy); }

/* ---------------- roles ---------------- */
function parsePersona(id, text) {
  const r = { id, name: id, greeting: '', suggest: [], prompt: '' }, rest = [];
  text.split('\n').forEach(l => {
    if (/^NAME:/i.test(l)) r.name = l.replace(/^NAME:\s*/i, '').trim();
    else if (/^GREETING:/i.test(l)) r.greeting = l.replace(/^GREETING:\s*/i, '').trim();
    else if (/^SUGGEST:/i.test(l)) r.suggest.push(l.replace(/^SUGGEST:\s*/i, '').trim());
    else rest.push(l);
  });
  r.prompt = rest.join('\n').trim();
  return r;
}
function renderSuggestions() {
  const s = $('sug'); s.innerHTML = '';
  role.suggest.forEach(q => { const b = document.createElement('button'); b.textContent = q; b.onclick = () => ask(q); s.appendChild(b); });
}
const greetingText = () => lang()[4] || role.greeting;
async function applyRole(id, announce) {
  try {
    const r = await fetch('/api/persona?id=' + encodeURIComponent(id), { cache: 'no-store' });
    if (r.ok) role = parsePersona(id, await r.text());
  } catch (_) {}
  store.set('ava_role_v2', id);
  renderSuggestions();
  if (announce) {
    interruptAvatar(); hist.length = 0; transcript.length = 0;
    log('sys', 'Role: ' + role.name);
    speakOrQueue([greetingText()], true);
  }
}

/* ---------------- speaking (LiveAvatar + Web Speech fallback) ---------------- */
function pickVoice() {
  if (!SS) return null;
  const voices = SS.getVoices ? SS.getVoices() : [];
  if (!voices.length) return null;
  const tag = lang()[0].toLowerCase(), code = lang()[2].toLowerCase();
  const exact = voices.filter(v => (v.lang || '').toLowerCase() === tag);
  const byCode = voices.filter(v => (v.lang || '').toLowerCase().startsWith(code));
  const pool = exact.length ? exact : byCode.length ? byCode : voices;
  const pref = pool.find(v => /aria|jenny|zira|samantha|victoria|ava|natural|google.*female|female/i.test(v.name));
  return pref || pool[0];
}

function speakVoice(text) {
  if (!SS) return false;
  try {
    const u = new SpeechSynthesisUtterance(text);
    const v = pickVoice();
    if (v) u.voice = v;
    u.lang = lang()[0];
    u.rate = 1.02;
    ttsUtterances.add(u);
    speakPending++; speaking = true; gotStart = false;
    $('voiceStage').classList.add('talking');
    clearTimeout(speakEndT); clearTimeout(speakGuardT);
    const done = () => {
      ttsUtterances.delete(u);
      if (mode === 'voice') onSpeakEnded();
    };
    u.onstart = () => { if (mode === 'voice') onSpeakStarted(); };
    u.onend = done;
    u.onerror = e => {
      done();
      if (e && (e.error === 'not-allowed' || e.error === 'audio-busy') && mode === 'voice') {
        banner("Click anywhere to turn on Ava's voice");
        const retry = () => {
          removeEventListener('pointerdown', retry); removeEventListener('keydown', retry);
          banner('');
          if (mode === 'voice') speakVoice(text);
        };
        addEventListener('pointerdown', retry); addEventListener('keydown', retry);
      }
    };
    speakGuardT = setTimeout(() => {
      if (!gotStart && mode === 'voice') {
        ttsUtterances.delete(u);
        speaking = false; speakPending = 0; $('voiceStage').classList.remove('talking');
        showStop(); applyEngine();
      }
    }, 20000);
    capText.push(text); renderCaps(); showStop();
    if (!bargeOn) stopRec();
    SS.speak(u);
    return true;
  } catch (e) {
    log('sys', 'Voice playback error: ' + e.message);
    return false;
  }
}

function speakNow(text) {
  if (!text) return false;
  if (mode === 'voice') return speakVoice(text);
  if (!session) return false;
  try { session.repeat(text); } catch (e) { log('sys', 'Speak failed: ' + e.message); return false; }
  speakPending++; speaking = true; gotStart = false;
  clearTimeout(speakEndT); clearTimeout(speakGuardT);
  speakGuardT = setTimeout(() => { if (!gotStart) { speaking = false; speakPending = 0; showStop(); applyEngine(); } }, 6000);
  capText.push(text); renderCaps(); showStop();
  if (!bargeOn) stopRec();
  return true;
}
function speakOrQueue(list, logIt) {
  list.forEach(s => { if (logIt) log('ai', s); if (!speakNow(s)) pendingSay.push(s); });
}
function flushPending() { const p = pendingSay; pendingSay = []; p.forEach(speakNow); }
function onSpeakStarted() {
  gotStart = true; clearTimeout(speakEndT); clearTimeout(speakGuardT); speaking = true;
  if (mode === 'voice') $('voiceStage').classList.add('talking');
  if (!bargeOn) stopRec();
  showStop();
}
function onSpeakEnded() {
  speakPending = Math.max(0, speakPending - 1);
  clearTimeout(speakEndT);
  speakEndT = setTimeout(() => {
    speaking = false; speakPending = 0; capText = []; renderCaps(); showStop();
    $('voiceStage').classList.remove('talking');
    if (isConnected()) { setStatus(onlineStatusText(), 'ok'); applyEngine(); }
  }, mode === 'voice' ? 250 : 800);
}
function stopSpeech() {
  if (SS) { try { SS.cancel(); } catch (_) {} }
  ttsUtterances.clear();
  $('voiceStage').classList.remove('talking');
}
function interruptAvatar() {
  if (currentAbort) { try { currentAbort.abort(); } catch (_) {} currentAbort = null; }
  try { session && session.interrupt(); } catch (_) {}
  stopSpeech();
  pendingSay = []; speakPending = 0; speaking = false; capText = [];
  clearTimeout(speakEndT); clearTimeout(speakGuardT);
  renderCaps(); showStop();
  if (isConnected()) setStatus(onlineStatusText(), 'ok');
}

/* ---------------- speech in: browser ---------------- */
function clearBrowserAnswer() {
  if (browserAnswerTimer) {
    clearTimeout(browserAnswerTimer);
    browserAnswerTimer = null;
  }
  browserAnswerParts = [];
}

function scheduleBrowserAnswer() {
  if (browserAnswerTimer) clearTimeout(browserAnswerTimer);
  browserAnswerTimer = setTimeout(() => {
    browserAnswerTimer = null;
    const text = browserAnswerParts.join(' ').replace(/\s+/g, ' ').trim();
    browserAnswerParts = [];
    if (text) ask(text);
  }, BROWSER_ANSWER_IDLE_MS);
}

function maybeListen() {
  if (sttMode !== 'browser') return;
  if (isConnected() && !muted && !listening && !fatal && !busy && (!speaking || bargeOn)) listen();
}
function listen() {
  if (!SR) { fatal = true; log('sys', 'Voice input needs Chrome or Edge. You can type instead.'); return; }
  rec = new SR(); rec.lang = lang()[0]; rec.interimResults = true;
  const finalResults = [];
  rec.onstart = () => { listening = true; if (!speaking) setStatus('Listening…', 'ok'); };
  rec.onresult = e => {
    const r = e.results[e.results.length - 1], lastText = r[0].transcript;
    let interim = '';
    const firstChangedResult = typeof e.resultIndex === 'number' ? e.resultIndex : 0;
    for (let i = firstChangedResult; i < e.results.length; i++) {
      const item = e.results[i];
      if (item.isFinal) finalResults[i] = item[0].transcript.trim();
      else interim += item[0].transcript;
    }
    const finalText = finalResults.filter(Boolean).join(' ');
    const text = [finalText, interim.trim()].filter(Boolean).join(' ').trim();

    if (speaking && bargeOn && lastText.trim().length >= 8) interruptAvatar();
    if (speaking) return;
    $('txt').value = text;
    if (liveOn) {
      if (text && browserAnswerTimer) {
        clearTimeout(browserAnswerTimer);
        browserAnswerTimer = null;
      }
      return;
    }
    if (r.isFinal) { $('txt').value = ''; ask(text); }
  };
  rec.onend = () => {
    listening = false;
    if (liveOn) {
      const segment = finalResults.filter(Boolean).join(' ').replace(/\s+/g, ' ').trim();
      if (segment) {
        browserAnswerParts.push(segment);
        $('txt').value = '';
      }
      if (browserAnswerParts.length) scheduleBrowserAnswer();
    }
    if (isConnected() && !speaking && !busy) setStatus(onlineStatusText(), 'ok');
    setTimeout(maybeListen, 300);
  };
  rec.onerror = e => {
    if (e.error === 'not-allowed' || e.error === 'service-not-allowed') {
      fatal = true; log('sys', 'Microphone blocked. Allow mic access for this site, then press the mic button.');
    } else if (e.error === 'audio-capture') {
      fatal = true; log('sys', 'No microphone detected. Check your mic or type your answers.');
    }
  };
  try { rec.start(); } catch (_) {}
}
function stopRec() { if (rec && listening) { rec.onend = () => { listening = false; }; try { rec.abort(); } catch (_) {} } }

/* ---------------- speech in: Whisper (voice-activity detection + Groq) ---------------- */
async function startVad() {
  if (vad) { if (vad.ac && vad.ac.state === 'suspended') vad.ac.resume().catch(() => {}); return; }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    const AC = window.AudioContext || window.webkitAudioContext, ac = new AC();
    if (ac.state === 'suspended') ac.resume().catch(() => {});
    const an = ac.createAnalyser(); an.fftSize = 1024; ac.createMediaStreamSource(stream).connect(an);
    vad = { stream, ac, an, buf: new Float32Array(an.fftSize), mr: null, chunks: [], rec: false, pending: false, voiced: 0, silent: 0, mime: '' };
    vad.timer = setInterval(vadTick, 50);
    if (!speaking) setStatus('Listening…', 'ok');
  } catch (e) {
    sttMode = 'browser'; $('stt').value = 'browser'; store.set('ava_stt', 'browser');
    log('sys', 'Could not open the microphone (' + (e.message || e) + '). Using browser voice instead.');
    fatal = false; applyEngine();
  }
}
function stopVad() {
  if (!vad) return;
  const v = vad; vad = null; clearInterval(v.timer);
  try { if (v.mr && v.mr.state !== 'inactive') v.mr.stop(); } catch (_) {}
  try { v.stream.getTracks().forEach(t => t.stop()); } catch (_) {}
  try { v.ac.close(); } catch (_) {}
}
function vadTick() {
  const v = vad; if (!v) return;
  if (v.pending) return;
  if (v.ac.state === 'suspended') { v.ac.resume().catch(() => {}); return; }
  v.an.getFloatTimeDomainData(v.buf);
  let s = 0; for (let i = 0; i < v.buf.length; i++) s += v.buf[i] * v.buf[i];
  const loud = Math.sqrt(s / v.buf.length) > VAD_TH;
  if (!v.rec) {
    if (loud && !muted && isConnected() && (bargeOn || !speaking)) startUtterance(v);
    return;
  }
  if (loud) { v.voiced += 50; v.silent = 0; } else v.silent += 50;
  if (bargeOn && speaking && v.voiced >= 300) interruptAvatar();
  if (v.silent >= 3000) endUtterance(v);
}
function startUtterance(v) {
  const chunks = []; v.chunks = chunks; v.voiced = 50; v.silent = 0;
  try {
    const types = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4', 'audio/ogg;codecs=opus'];
    v.mime = types.find(t => window.MediaRecorder && MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(t)) || '';
    v.mr = new MediaRecorder(v.stream, v.mime ? { mimeType: v.mime } : undefined);
    v.mr.ondataavailable = e => { if (e.data && e.data.size) chunks.push(e.data); };
    v.mr.start(); v.rec = true;
    if (!speaking) setStatus('Listening…', 'ok');
  } catch (e) { v.rec = false; v.pending = false; log('sys', 'Recording is not available in this browser: ' + e.message); }
}
function endUtterance(v) {
  v.rec = false;
  const mr = v.mr, chunks = v.chunks, voiced = v.voiced, mime = (mr && mr.mimeType) || v.mime || 'audio/webm';
  if (!mr) { v.pending = false; return; }
  v.pending = true;
  mr.onstop = async () => {
    if (voiced < 250) { v.pending = false; return; }
    setStatus('Thinking…', 'wait');
    try {
      const r = await fetch('/api/stt?lang=' + lang()[2], { method: 'POST', headers: { 'Content-Type': mime.split(';')[0] }, body: new Blob(chunks, { type: mime }) });
      const j = await r.json();
      if (!r.ok) throw new Error((j.error && j.error.message) || r.status);
      const text = (j.text || '').trim();
      if (text.length > 1 && !/^(thank you\.?|thanks for watching\.?|you|bye\.?)$/i.test(text)) ask(text);
      else if (isConnected() && !speaking) setStatus(onlineStatusText(), 'ok');
    } catch (e) { log('sys', 'Voice error: ' + e.message); if (isConnected()) setStatus(onlineStatusText(), 'ok'); }
    finally { v.pending = false; }
  };
  try { mr.stop(); }
  catch (e) {
    v.pending = false;
    log('sys', 'Could not finish recording: ' + e.message);
  }
}
function applyEngine() {
  if (!isConnected() || muted) { stopVad(); return; }
  if (sttMode === 'whisper') { stopRec(); startVad(); } else { stopVad(); maybeListen(); }
}

/* ---------------- brain #2: the Live Mock Interview engine (Docker "brain" container) ---------------- */
let liveOn = false;
const interview = createInterview({
  $,
  setStatus,
  touch: () => armIdle(),
  sys: t => log('sys', t),
  onActive: on => {
    liveOn = on;
    if (on) $('sug').innerHTML = '';
    else clearBrowserAnswer();
  },
  say: text => { const c = clean(text); if (!c) return; transcript.push({ role: 'Ava', text: c }); speakOrQueue([c], true); }
});

/* ---------------- brain: streaming Groq (tools + documents on the server) ---------------- */
function takeSentences(buf, final, min) {
  const out = []; let start = 0;
  for (let i = 0; i < buf.length; i++) {
    const ch = buf[i];
    if ('.!?।。！？\n'.includes(ch)) {
      let j = i + 1; while (j < buf.length && '"\')]”’'.includes(buf[j])) j++;
      const atEnd = j >= buf.length;
      if (atEnd && !final) break;
      const ws = atEnd || /\s/.test(buf[j]) || '。！？'.includes(ch);
      if (ws && (j - start >= (min || 14) || (ch === '\n' && j - start >= 3) || (final && atEnd))) { out.push(buf.slice(start, j).trim()); start = j; i = j - 1; }
    }
  }
  let rest = buf.slice(start);
  if (final && rest.trim()) { out.push(rest.trim()); rest = ''; }
  return [out.filter(Boolean), rest];
}

function buildContextHistory() {
  if (hist.length <= 24) return hist.slice();
  return [...hist.slice(0, 2), ...hist.slice(-22)];
}

async function ask(text) {
  text = (text || '').trim();
  if (!text) return;
  armIdle();
  if (asleep && mode === 'video' && !booting && !capped) { asleep = false; attempts = 0; boot(); }
  if (liveOn) {                       // a live interview is running: this answer belongs to Ava's interview brain
    if (speaking || busy) interruptAvatar();
    clearBrowserAnswer();
    if (interview.answer(text)) {
      log('me', text); transcript.push({ role: 'You', text });
      stopRec();
      stopVad();
    }
    return;
  }
  if (speaking || busy) interruptAvatar();
  $('sug').innerHTML = '';
  log('me', text); hist.push({ role: 'user', content: text }); transcript.push({ role: 'You', text });
  busy = true; stopRec(); setStatus('Thinking…', 'wait'); showStop();
  const ctl = new AbortController(); currentAbort = ctl;
  const typing = log('sys', '…');
  let ai = null, acc = '', buf = '', aborted = false, nSent = 0;
  const sendOut = list => list.forEach(s => { s = clean(s); if (s) { nSent++; if (!speakNow(s)) pendingSay.push(s); } });
  const handle = chunk => {
    if (!chunk.startsWith('data: ')) return;
    let ev; try { ev = JSON.parse(chunk.slice(6)); } catch (_) { return; }
    if (ev.t === 'delta') {
      if (!ai) { typing.remove(); ai = newAi(); }
      acc += ev.v; buf += ev.v; ai.t.textContent = clean(acc);
      $('log').scrollTop = $('log').scrollHeight;
      const [s, rest] = takeSentences(buf, false, nSent === 0 ? 8 : 14); buf = rest; sendOut(s);
    } else if (ev.t === 'card') { typing.remove(); addCard(ev.v); }
    else if (ev.t === 'sources') { if (!ai) { typing.remove(); ai = newAi(); } addSources(ai, ev.v); }
    else if (ev.t === 'error') throw new Error(ev.v);
  };
  const styleRule = isInterviewRole()
    ? ' Always reply in ' + lang()[3] + '. Keep spoken turns concise (2 to 4 short sentences), or up to 6 short spoken sentences only for a final interview evaluation. Plain text only: no markdown, bullet lists, or emojis.'
    : ' Always reply in ' + lang()[3] + '. Use at most 3 short spoken sentences. No markdown, lists or emojis.';
  try {
    const r = await fetch('/api/chat', {
      method: 'POST', signal: ctl.signal, headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        stream: true, temperature: 0.6, max_tokens: 900, reasoning_effort: 'low',
        interview_mode: isInterviewRole(),
        messages: [{ role: 'system', content: role.prompt + styleRule }, ...buildContextHistory()]
      })
    });
    if (!r.ok) { let j = {}; try { j = await r.json(); } catch (_) {} throw new Error((j.error && j.error.message) || r.status); }
    const reader = r.body.getReader(), dec = new TextDecoder(); let sse = '';
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      sse += dec.decode(value, { stream: true });
      let k; while ((k = sse.indexOf('\n\n')) >= 0) { const c = sse.slice(0, k); sse = sse.slice(k + 2); handle(c); }
    }
    if (sse.trim()) handle(sse.trim());
    const [rest] = takeSentences(buf, true); sendOut(rest);
  } catch (e) {
    if (e.name === 'AbortError') aborted = true;
    else { typing.remove(); log('sys', 'Error: ' + e.message); }
  } finally {
    typing.remove(); if (currentAbort === ctl) currentAbort = null; busy = false; showStop();
  }
  const reply = clean(acc);
  if (reply) {
    hist.push({ role: 'assistant', content: reply }); transcript.push({ role: 'Ava', text: reply });
    if (ai && !aborted) addFeedback(ai, text, reply);
  } else {
    hist.pop();
    if (!aborted && ai) ai.el.remove();
  }
  if (!speaking && isConnected()) { setStatus(onlineStatusText(), 'ok'); applyEngine(); }
  else if (!isConnected()) setStatus('Reconnecting…', 'wait');
}

/* ---------------- credit meter ---------------- */
function renderMeter() {
  if (mode === 'voice') {
    $('meter').textContent = '🎙 Voice Mode · 0 credits';
    return;
  }
  if (activeSandbox || sandbox) {
    $('meter').textContent = '🧪 Free Sandbox · 0 credits';
    return;
  }
  const m = usedSec / 60;
  $('meter').textContent = '⏱ ' + m.toFixed(1) + (capSec ? ' / ' + (capSec / 60) : '') + ' min · ~' + Math.round(m * creditsPerMin) + ' credits today';
}
async function usageTick() {
  if (mode !== 'video' || !session || activeSandbox) return;
  const tick = (window.__USAGE_TICK || 15000) / 1000;
  usedSec += tick; renderMeter();
  try {
    const r = await fetch('/api/usage', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ seconds: tick }) });
    const j = await r.json(); if (j.used_seconds >= 0) { usedSec = j.used_seconds; renderMeter(); }
  } catch (_) {}
  if (capSec && usedSec >= capSec) goCapped();
}
async function goCapped() {
  capped = true; await teardown(true);
  setStatus('Limit reached', ''); banner('Daily paid limit reached. Raise DAILY_MINUTES in .env or switch to Voice Mode.');
  log('sys', 'Daily limit of ' + (capSec / 60) + ' minutes reached, so video paused to protect your credits.');
}

/* ---------------- session lifecycle & Voice Avatar fallback ---------------- */
function armIdle() { clearTimeout(idleT); if (idleMs > 0 && mode === 'video' && session) idleT = setTimeout(goToSleep, idleMs); }
async function goToSleep() {
  asleep = true; await teardown(true);
  setStatus('Resting', ''); banner('Ava is resting to save credits. Click anywhere to wake her.');
  log('sys', 'Ava went to rest after a quiet period. Click anywhere to wake her.');
}
async function unlockAudio() { const v = $('video'); v.muted = false; try { await v.play(); return true; } catch (_) { return false; } }
async function safeStop(s) { try { if (s) { try { s.interrupt(); } catch (_) {} await s.stop(); } } catch (_) {} }
function drop(abortChat = false) {
  const s = session; session = null; speaking = false; busy = false; speakPending = 0; capText = [];
  clearTimeout(speakEndT); clearTimeout(speakGuardT);
  if (abortChat && currentAbort) { try { currentAbort.abort(); } catch (_) {} currentAbort = null; }
  stopRec(); stopVad(); renderCaps(); showStop();
  $('video').srcObject = null; $('video').classList.remove('live');
  return safeStop(s);
}
async function teardown(abortChat = false) { gen++; clearTimeout(reconT); clearTimeout(idleT); await drop(abortChat); }

function updateModeUI() {
  const isVoice = mode === 'voice';
  $('voiceStage').hidden = !isVoice;
  $('ph').hidden = isVoice;
  $('modeBtn').textContent = isVoice ? '📹 Video Avatar' : '🎙 Voice Mode';
  $('modeBtn').classList.toggle('on', isVoice);
  $('fit').hidden = isVoice;
  renderMeter();
}

async function activateVoiceMode(reasonMsg) {
  await teardown(false);
  mode = 'voice';
  asleep = false; fatal = false; capped = false; attempts = 0;
  stopSpeech();
  banner('');
  updateModeUI();
  setStatus(onlineStatusText(), 'ok');
  if (reasonMsg) log('sys', reasonMsg);
  if (needGreet) { needGreet = false; log('ai', greetingText()); speakNow(greetingText()); }
  flushPending();
  applyEngine();
}

function scheduleReconnect(fast) {
  if (mode === 'voice') return;
  attempts++;
  if (attempts > 3) {
    activateVoiceMode('LiveAvatar video could not connect — switched to Voice Interviewer mode so your mock interview can continue.');
    return;
  }
  setStatus(activeSandbox ? 'Refreshing video…' : 'Reconnecting…', 'wait');
  clearTimeout(reconT); reconT = setTimeout(() => boot(activeSandbox), fast && attempts === 1 ? 500 : Math.min(2500 * attempts, 10000));
}

async function boot(forceSandbox = false) {
  while (booting) await sleep(40);
  if (mode !== 'video' || session || capped) return;
  booting = true; asleep = false; fatal = false; lastStop = ''; banner('');
  const my = ++gen;
  setStatus('Connecting…', 'wait');
  updateModeUI();
  let startDone = false, retrySandbox = false, fallbackVoiceMsg = '';
  try {
    const lg = lang();
    const r = await fetch('/api/session', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ language: lg[2], language_name: lg[3], sandbox: forceSandbox ? true : undefined })
    });
    const j = await r.json();
    if (r.status === 429) {
      capped = true; setStatus('Limit reached', ''); banner((j.error && j.error.message) || 'Limit reached.');
      log('sys', (j.error && j.error.message) || 'Limit reached.'); return;
    }
    if (!r.ok || !j.session_token) throw new Error((j.error && j.error.message) || 'Could not create a session');
    if (my !== gen || mode !== 'video') return;
    activeSandbox = !!j.sandbox;
    renderMeter();
    const s = new LiveAvatarSession(j.session_token, { autoKeepAlive: true });
    let ready; const readyP = new Promise(res => { ready = res; });
    s.on(SessionEvent.SESSION_STREAM_READY, () => {
      if (my !== gen || mode !== 'video') return;
      s.attach($('video')); $('video').classList.add('live'); ready();
      unlockAudio();
    });
    s.on(AgentEventsEnum.AVATAR_SPEAK_STARTED, () => { if (s === session) onSpeakStarted(); });
    s.on(AgentEventsEnum.AVATAR_SPEAK_ENDED, () => { if (s === session) onSpeakEnded(); });
    s.on(AgentEventsEnum.SESSION_STOPPED, ev => { lastStop = String((ev && (ev.stop_reason || ev.end_reason)) || ''); });
    s.on(SessionEvent.SESSION_DISCONNECTED, reason => {
      if (!startDone || s !== session || mode !== 'video') return;
      drop(false);
      if (lastStop === 'NO_CREDITS') {
        if (!activeSandbox) {
          if (!warnedCredits) { warnedCredits = true; log('sys', 'Paid LiveAvatar credits are empty — switching to free Sandbox video mode.'); }
          boot(true);
        } else {
          activateVoiceMode('LiveAvatar credits are empty — switched to Voice Interviewer mode.');
        }
        return;
      }
      if (lastStop === 'MAX_DURATION_REACHED' || activeSandbox) {
        scheduleReconnect(true);
        return;
      }
      const why = lastStop === 'IDLE_TIMEOUT' ? 'Session timed out.' : 'Connection lost' + (reason ? ' (' + reason + ')' : '') + '.';
      log('sys', why + ' Reconnecting…');
      scheduleReconnect(true);
    });
    session = s;
    await s.start();
    startDone = true;
    await Promise.race([readyP, sleep(8000)]);
    if (my !== gen || mode !== 'video') { await safeStop(s); return; }
    attempts = 0; setStatus('Online', 'ok'); armIdle();
    if (j.voice_note) log('sys', j.voice_note);
    if (j.avatar_name && !warnedAvatar) { warnedAvatar = true; log('sys', 'Ava is using the "' + j.avatar_name + '" avatar.'); }
    if (activeSandbox && !warnedSandbox) { warnedSandbox = true; log('sys', 'Free Sandbox video active (auto-refreshes every ~1 min, 0 credits used).'); }
    const greet = () => {
      if (needGreet) { needGreet = false; log('ai', greetingText()); speakNow(greetingText()); }
      flushPending();
    };
    if (await unlockAudio()) greet();
    else {
      banner("Click anywhere to turn on Ava's voice");
      if (unlockHandler) { removeEventListener('pointerdown', unlockHandler); removeEventListener('keydown', unlockHandler); }
      unlockHandler = async () => {
        if (await unlockAudio()) {
          removeEventListener('pointerdown', unlockHandler); removeEventListener('keydown', unlockHandler);
          unlockHandler = null; banner(''); greet();
        }
      };
      addEventListener('pointerdown', unlockHandler); addEventListener('keydown', unlockHandler);
    }
    if (sttMode === 'whisper') applyEngine();
    setTimeout(() => { if (session === s && !speaking) applyEngine(); }, 4000);
  } catch (e) {
    startDone = true;
    const msg = String((e && e.message) || e || 'Connection failed');
    const noCredits = (e && e.errorCode === 4033) || /credit/i.test(msg);
    await drop(false);
    if (noCredits) {
      if (!forceSandbox && !activeSandbox) {
        if (!warnedCredits) { warnedCredits = true; log('sys', 'Paid LiveAvatar credits are finished — switching to free Sandbox video mode.'); }
        retrySandbox = true;
      } else {
        fallbackVoiceMsg = 'LiveAvatar credits are empty — switched to Voice Interviewer mode.';
      }
    } else {
      log('sys', 'LiveAvatar connection notice: ' + msg);
      scheduleReconnect();
    }
  } finally { booting = false; }
  if (retrySandbox) boot(true);
  else if (fallbackVoiceMsg) activateVoiceMode(fallbackVoiceMsg);
}
async function restart(msg) {
  needGreet = true;
  if (mode === 'voice') {
    stopSpeech(); hist.length = 0;
    if (msg) log('sys', msg);
    log('ai', greetingText()); speakNow(greetingText());
    return;
  }
  await teardown(true); attempts = 0; if (msg) log('sys', msg); boot(activeSandbox);
}

/* ---------------- knowledge panel ---------------- */
async function loadKb() {
  try {
    const j = await (await fetch('/api/kb')).json(); renderKb(j.docs || []);
  } catch (_) {}
}
function renderKb(docs) {
  const box = $('kbList'); box.innerHTML = '';
  if (!docs.length) box.textContent = 'No documents yet.';
  docs.forEach(d => {
    const row = document.createElement('div'); row.className = 'doc';
    const n = document.createElement('span'); n.textContent = '📄 ' + d.name; row.appendChild(n);
    const x = document.createElement('button'); x.textContent = '✕'; x.title = 'Remove';
    x.onclick = async () => {
      const r = await fetch('/api/kb/delete', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: d.name }) });
      renderKb((await r.json()).docs || []);
    };
    row.appendChild(x); box.appendChild(row);
  });
}
function readFile(file, asB64) {
  return new Promise((res, rej) => {
    const fr = new FileReader(); fr.onerror = () => rej(new Error('Could not read the file'));
    fr.onload = () => res(asB64 ? String(fr.result).split(',')[1] || '' : String(fr.result));
    asB64 ? fr.readAsDataURL(file) : fr.readAsText(file);
  });
}
async function uploadDoc(file) {
  if (!file) return;
  try {
    const pdf = /\.pdf$/i.test(file.name);
    const body = pdf ? { name: file.name, b64: await readFile(file, true) } : { name: file.name, text: await readFile(file, false) };
    const r = await fetch('/api/kb/upload', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    const j = await r.json();
    if (!r.ok) throw new Error((j.error && j.error.message) || r.status);
    renderKb(j.docs || []); log('sys', 'Added "' + file.name + '". Ava will use it in the interview.');
  } catch (e) { log('sys', 'Could not add the document: ' + e.message); }
}

/* ---------------- UI wiring ---------------- */
LANGS.forEach(l => { const o = document.createElement('option'); o.value = l[0]; o.textContent = l[1]; $('lang').appendChild(o); });
{ const v = store.get('ava_lang', ''); if (LANGS.some(l => l[0] === v)) $('lang').value = v; }
$('lang').onchange = () => { store.set('ava_lang', $('lang').value); restart('Switching to ' + lang()[3] + '…'); };
$('role').onchange = () => applyRole($('role').value, true);
$('modeBtn').onclick = async () => {
  if (mode === 'video') {
    await activateVoiceMode('Switched to Voice Interviewer mode.');
  } else {
    mode = 'video';
    attempts = 0; capped = false;
    updateModeUI();
    boot(activeSandbox);
  }
};
$('mic').onclick = () => {
  muted = !muted;
  $('mic').textContent = muted ? '🔇 Mic off' : '🎤 Mic on';
  $('mic').classList.toggle('off', muted); $('mic').setAttribute('aria-pressed', String(muted));
  if (muted) { stopRec(); stopVad(); } else { fatal = false; applyEngine(); }
};
$('stt').onchange = () => { sttMode = $('stt').value; store.set('ava_stt', sttMode); stopRec(); stopVad(); fatal = false; applyEngine(); };
$('barge').onchange = () => { bargeOn = $('barge').checked; store.set('ava_barge', bargeOn ? '1' : '0'); if (bargeOn && speaking) applyEngine(); };
$('stopTalk').onclick = () => { interruptAvatar(); busy = false; showStop(); applyEngine(); };
$('cc').onclick = () => { ccOn = !ccOn; store.set('ava_cc', ccOn ? '1' : '0'); $('cc').classList.toggle('on', ccOn); $('cc').setAttribute('aria-pressed', String(ccOn)); renderCaps(); };
$('fit').onclick = () => { const on = $('video').style.objectFit !== 'contain'; $('video').style.objectFit = on ? 'contain' : 'cover'; $('fit').classList.toggle('on', on); $('fit').setAttribute('aria-pressed', String(on)); };
$('full').onclick = () => {
  const el = $('stage');
  if (document.fullscreenElement) document.exitFullscreen(); else (el.requestFullscreen || el.webkitRequestFullscreen || (() => {})).call(el);
};
$('kbBtn').onclick = () => { $('kb').hidden = !$('kb').hidden; if (!$('kb').hidden) loadKb(); };
$('kbAdd').onclick = () => $('kbFile').click();
$('kbFile').onchange = () => { uploadDoc($('kbFile').files[0]); $('kbFile').value = ''; };
$('clear').onclick = () => {
  if (liveOn) interview.stop(true);
  interruptAvatar();
  $('log').innerHTML = ''; hist.length = 0; transcript.length = 0;
  renderSuggestions();
  log('ai', greetingText());
  speakNow(greetingText());
};
$('dl').onclick = () => {
  const lines = ['Ava interview transcript - ' + new Date().toLocaleString(), 'Role: ' + role.name, 'Language: ' + lang()[1], ''];
  transcript.forEach(t => lines.push(t.role + ': ' + t.text, ''));
  const url = URL.createObjectURL(new Blob([lines.join('\n')], { type: 'text/plain;charset=utf-8' }));
  const a = document.createElement('a'); a.href = url; a.download = 'ava-interview.txt';
  document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000);
};
$('go').onclick = () => { const v = $('txt').value; $('txt').value = ''; ask(v); };
$('txt').addEventListener('keydown', e => { if (e.key === 'Enter') $('go').click(); });
['pointerdown', 'keydown'].forEach(ev => addEventListener(ev, () => {
  if (vad && vad.ac && vad.ac.state === 'suspended') vad.ac.resume().catch(() => {});
  if (mode === 'video' && asleep && !booting && !capped) { attempts = 0; boot(activeSandbox); }
  else if (mode === 'video' && session) armIdle();
}));
addEventListener('beforeunload', () => { try { session && session.stop(); } catch (_) {} stopSpeech(); stopVad(); });

async function init() {
  if (SS && SS.getVoices) SS.getVoices();
  let cfg = {};
  try { cfg = await (await fetch('/api/config')).json(); } catch (_) {}
  idleMs = (+cfg.idle_minutes || 0) * 60000; sandbox = !!cfg.sandbox; activeSandbox = sandbox;
  capSec = +cfg.cap_seconds || 0; usedSec = +cfg.used_seconds || 0; creditsPerMin = +cfg.credits_per_min || 2; whisperOK = !!cfg.whisper;
  renderMeter();
  interview.available(!!cfg.live_interview);
  if (cfg.live_interview) interview.checkHandoff();
  const roles = cfg.roles && cfg.roles.length ? cfg.roles : [{ id: 'mock-interviewer', name: 'Mock Interviewer' }];
  roles.forEach(r => { const o = document.createElement('option'); o.value = r.id; o.textContent = r.name; $('role').appendChild(o); });
  const savedRole = store.get('ava_role_v2', 'mock-interviewer');
  $('role').value = roles.some(r => r.id === savedRole) ? savedRole : roles[0].id;
  ccOn = store.get('ava_cc', '1') === '1'; $('cc').classList.toggle('on', ccOn); $('cc').setAttribute('aria-pressed', String(ccOn));
  bargeOn = store.get('ava_barge', '0') === '1'; $('barge').checked = bargeOn;
  if (whisperOK) { $('stt').hidden = false; sttMode = store.get('ava_stt', 'browser') === 'whisper' ? 'whisper' : 'browser'; $('stt').value = sttMode; }
  await applyRole($('role').value, false);
  setInterval(usageTick, window.__USAGE_TICK || 15000);
  boot(false);
}
init();
