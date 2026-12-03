/*
 * avaAvatar.js — Ava's face, docked into the Mock-Live interview room ("Jarvis into the Vision body").
 *
 * The interview brain and every Mock-Live feature stay exactly as they were. This controller only does one thing:
 * it opens Ava's HeyGen LiveAvatar session (through Ava's own server: POST /api/session) and, whenever the interview
 * room asks a question, makes Ava SAY it (session.repeat). While Ava is live the Kokoro audio is muted so you never
 * hear two voices; if Ava is not live (no key, no credits, reconnecting) Kokoro speaks exactly like before.
 *
 * window.__avaActive  = true only while Ava's video is really connected (read by useInterview.js)
 */
export function createAvaAvatar(deps) {
  const { Session, SessionEvent, AgentEvents, fetchImpl = (u, o) => fetch(u, o), onState = () => {}, setActiveFlag = v => { window.__avaActive = v; } } = deps;
  let state = 'off';           // off | connecting | live | failed
  let session = null, video = null, gen = 0, fails = 0, wanted = false, reconT = null, note = '';
  const pending = [];          // things to say once the video is live (max 2, max 20 s old)

  const set = (s, n = '') => { state = s; note = n; setActiveFlag(s === 'live'); onState(s, n); };
  const sleep = ms => new Promise(r => setTimeout(r, ms));

  async function boot() {
    if (!wanted || state === 'connecting') return;
    const my = ++gen;
    set('connecting', 'Connecting Ava…');
    try {
      const r = await fetchImpl('/api/session', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ language: 'en', language_name: 'English' }) });
      let j = {}; try { j = await r.json(); } catch (_) {}
      if (!r.ok || !j.session_token) throw Object.assign(new Error((j.error && j.error.message) || ('Ava server answered ' + r.status)), { fatal: r.status === 400 || r.status === 429 || r.status === 401 });
      if (my !== gen || !wanted) return;
      const s = new Session(j.session_token, { autoKeepAlive: true });
      const ready = new Promise(res => s.on(SessionEvent.SESSION_STREAM_READY, () => { if (video) { s.attach(video); try { video.muted = false; video.play && video.play().catch(() => {}); } catch (_) {} } res(); }));
      s.on(SessionEvent.SESSION_DISCONNECTED, () => { if (s !== session) return; session = null; set('off', 'Ava reconnecting…'); scheduleReconnect(j.sandbox ? 600 : 1500); });
      session = s;
      await s.start();
      await Promise.race([ready, sleep(8000)]);
      if (my !== gen || !wanted) { try { await s.stop(); } catch (_) {} return; }
      fails = 0;
      set('live', j.sandbox ? 'Ava (free sandbox video, reconnects about every minute)' : 'Ava live');
      flush();
    } catch (e) {
      const dropped = session; session = null; try { dropped && await dropped.stop(); } catch (_) {}
      fails++;
      const msg = String((e && e.message) || e);
      if ((e && e.fatal) || fails >= 4) { set('failed', 'Ava unavailable: ' + msg + ' — the interviewer voice is used instead.'); wanted = false; return; }
      set('off', 'Ava retrying…'); scheduleReconnect(2000 * fails);
    }
  }
  function scheduleReconnect(ms) { clearTimeout(reconT); if (wanted) reconT = setTimeout(() => { if (state !== 'connecting' && state !== 'live') boot(); }, ms); }
  function flush() { const p = pending.splice(0); const now = Date.now(); p.filter(x => now - x.t < 20000).forEach(x => say(x.text)); }

  function say(text) {
    text = (text || '').replace(/\s+/g, ' ').trim();
    if (!text) return false;
    if (state === 'live' && session) { try { session.repeat(text); return true; } catch (_) { return false; } }
    pending.push({ text, t: Date.now() }); while (pending.length > 2) pending.shift();
    return false;
  }
  function interrupt() { pending.length = 0; try { session && session.interrupt(); } catch (_) {} }

  return {
    attach(v) { video = v; if (session && state === 'live') { try { session.attach(v); } catch (_) {} } },
    start() { wanted = true; fails = 0; if (state !== 'live') boot(); },
    async stop() { wanted = false; gen++; clearTimeout(reconT); pending.length = 0; const s = session; session = null; set('off', ''); try { if (s) { try { s.interrupt(); } catch (_) {} await s.stop(); } } catch (_) {} },
    say, interrupt,
    get state() { return state; }, get note() { return note; },
  };
}
