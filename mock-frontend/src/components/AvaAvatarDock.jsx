import { useEffect, useRef, useState } from 'react';
import { LiveAvatarSession, SessionEvent, AgentEventsEnum } from '@heygen/liveavatar-web-sdk';
import { createAvaAvatar } from '../ava/avaAvatar.js';

/**
 * Ava's face docked into the interview room. Floating window (bottom-right):
 *   ⤢ bigger/smaller   – minimise   ⏻ use Ava / use the original AGH voice
 * It listens for two browser events fired by useInterview.js:
 *   'ava:say'  {text}   a question is being asked
 *   'ava:stop'          the candidate interrupted
 */
const get = (k, d) => { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch { return d; } };
const put = (k, v) => { try { localStorage.setItem(k, v); } catch { /* ignore */ } };

export default function AvaAvatarDock({ completed = false }) {
  const videoRef = useRef(null);
  const ctlRef = useRef(null);
  const [state, setState] = useState('off');
  const [note, setNote] = useState('');
  const [on, setOn] = useState(get('ava_dock_on', '1') === '1');
  const [big, setBig] = useState(get('ava_dock_big', '0') === '1');
  const [mini, setMini] = useState(false);

  useEffect(() => {
    const ctl = createAvaAvatar({
      Session: LiveAvatarSession, SessionEvent, AgentEvents: AgentEventsEnum,
      onState: (s, n) => { setState(s); setNote(n); },
    });
    ctlRef.current = ctl;
    const onSay = e => ctl.say(e.detail && e.detail.text);
    const onStop = () => ctl.interrupt();
    window.addEventListener('ava:say', onSay);
    window.addEventListener('ava:stop', onStop);
    return () => { window.removeEventListener('ava:say', onSay); window.removeEventListener('ava:stop', onStop); ctl.stop(); };
  }, []);

  useEffect(() => { const c = ctlRef.current; if (!c) return; if (on) { c.attach(videoRef.current); c.start(); } else c.stop(); }, [on]);
  useEffect(() => { if (completed) { const t = setTimeout(() => setMini(true), 25000); return () => clearTimeout(t); } }, [completed]);

  const w = big ? 460 : 300, h = Math.round(w * 9 / 16);
  const dot = state === 'live' ? '#3fa66b' : state === 'failed' ? '#b84a39' : '#c88a2e';
  const btn = { border: '1px solid rgba(220,203,184,.9)', background: 'rgba(251,248,243,.95)', color: '#5a4032', borderRadius: 8, padding: '2px 8px', fontSize: 12, cursor: 'pointer', fontWeight: 700 };

  return (
    <div style={{ position: 'fixed', right: 18, bottom: 92, zIndex: 80, width: mini ? 'auto' : w, borderRadius: 16, overflow: 'hidden', background: '#241812', border: '1.5px solid rgba(220,203,184,.9)', boxShadow: '0 12px 35px rgba(36,22,16,.28)', fontFamily: 'var(--font-mono, monospace)' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 6, padding: '5px 8px', background: 'rgba(245,238,229,.97)' }}>
        <span style={{ width: 8, height: 8, borderRadius: '50%', background: dot }} />
        <b style={{ fontSize: 12, color: '#241812', flex: 1 }} title={note}>Ava{on ? (state === 'live' ? ' · live' : state === 'failed' ? ' · offline' : ' · connecting…') : ' · off'}</b>
        {!mini && <button style={btn} title={big ? 'Smaller' : 'Bigger'} onClick={() => { const v = !big; setBig(v); put('ava_dock_big', v ? '1' : '0'); }}>⤢</button>}
        <button style={btn} title={on ? 'Turn Ava off (use the original AGH voice)' : 'Turn Ava on'} onClick={() => { const v = !on; setOn(v); put('ava_dock_on', v ? '1' : '0'); }}>⏻</button>
        <button style={btn} title={mini ? 'Show' : 'Minimise'} onClick={() => setMini(m => !m)}>{mini ? '▢' : '–'}</button>
      </div>
      {/* the video element stays mounted (hidden when minimised) so the session never drops */}
      <div style={{ display: mini ? 'none' : 'block', width: w, height: h, background: 'radial-gradient(circle at 50% 30%,#3a2a20,#120c08 80%)', position: 'relative' }}>
        <video ref={videoRef} autoPlay playsInline style={{ width: '100%', height: '100%', objectFit: 'cover', display: state === 'live' ? 'block' : 'none' }} />
        {state !== 'live' && (
          <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', textAlign: 'center', padding: 14, color: '#e9ded0', fontSize: 12, lineHeight: 1.4 }}>
            {!on ? 'Ava is off — the original AGH voice is speaking.' : (note || 'Connecting Ava…')}
          </div>
        )}
      </div>
    </div>
  );
}
