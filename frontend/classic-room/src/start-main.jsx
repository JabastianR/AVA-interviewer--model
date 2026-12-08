/**
 * Entry point of the first two Mock-Live pages: the landing page and the details-filling page (both are <StartOverlay/>).
 * After "Start", the interview session is created on the engine and the browser moves to Ava's interview room
 * (/interview/), where Ava takes over as the interviewer. The pages themselves are the original Mock-Live components.
 */
import React, { useState } from 'react';
import ReactDOM from 'react-dom/client';
import StartOverlay from './components/StartOverlay.jsx';
import { API_BASE_URL } from './config.js';
import './index.css';

// same role -> domain mapping the original Mock-Live room used
function resolveDomain(role = '') {
  const r = (role || '').toLowerCase();
  if (r.includes('data') || r.includes('analytics')) return 'DataScience';
  if (r.includes('machine learning') || r.includes('ai') || r.includes('ml')) return 'AI/ML';
  if (r.includes('ux') || r.includes('design') || r.includes('product manager')) return 'UX';
  if (r.includes('cyber') || r.includes('security')) return 'Cyber';
  if (r.includes('mech') || r.includes('hardware')) return 'MechEng';
  return 'SWE';
}

function StartPage() {
  const [error, setError] = useState('');

  async function onStart(cfg) {
    try {
      const role = cfg.role || 'Software Engineer';
      const fd = new FormData();
      fd.append('username', cfg.name || 'Candidate');
      fd.append('role', role);
      fd.append('domain', cfg.domain || resolveDomain(role));
      if (cfg.department) fd.append('department', cfg.department);
      fd.append('self_intro_text', cfg.self_intro_text || '');
      if (cfg.file) fd.append('file', cfg.file);

      const res = await fetch(`${API_BASE_URL}/api/interview/start`, { method: 'POST', body: fd });
      if (!res.ok) {
        let detail = '';
        try { detail = (await res.json()).detail || ''; } catch { /* ignore */ }
        throw new Error(detail || `The server answered ${res.status}`);
      }
      const data = await res.json();
      try {
        sessionStorage.setItem('ava_handoff', JSON.stringify({
          sessionId: data.sessionId, name: cfg.name || 'Candidate', role,
          department: data.department, departmentLabel: data.department_label,
          codingEnabled: data.coding_enabled, totalTopics: data.total_topics_queued,
          camera: !!cfg.withCamera,
        }));
      } catch { /* private mode: the URL parameters below are enough */ }
      window.location.assign(`/interview/?session=${encodeURIComponent(data.sessionId)}&camera=${cfg.withCamera ? 1 : 0}`);
    } catch (e) {
      setError(e.message || 'Could not start the interview.');
    }
  }

  return (
    <>
      <StartOverlay onStart={onStart} />
      {error && (
        <div role="alert" style={{ position: 'fixed', inset: 'auto 0 24px 0', display: 'flex', justifyContent: 'center', zIndex: 9999 }}>
          <div style={{ background: '#fff4ee', border: '1.5px solid #b84a39', color: '#5a2a20', borderRadius: 14, padding: '14px 18px', maxWidth: 560, boxShadow: '0 10px 30px rgba(36,22,16,.25)', fontFamily: 'Inter, sans-serif' }}>
            <b>We could not start your interview.</b>
            <div style={{ marginTop: 4 }}>{error}</div>
            <button onClick={() => window.location.reload()} style={{ marginTop: 10, padding: '8px 16px', borderRadius: 10, border: 0, background: '#5a4032', color: '#fff', cursor: 'pointer', fontWeight: 700 }}>
              Try again
            </button>
          </div>
        </div>
      )}
    </>
  );
}

ReactDOM.createRoot(document.getElementById('root')).render(<React.StrictMode><StartPage /></React.StrictMode>);
