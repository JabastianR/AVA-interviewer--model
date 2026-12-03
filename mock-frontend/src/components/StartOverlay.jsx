import { useState, useMemo } from 'react';
import {
  User,
  Briefcase,
  FileText,
  Upload,
  Link,
  Video,
  VideoOff,
  Coffee,
  ShieldCheck,
  Sparkles,
  Brain,
  Zap,
  ChevronRight,
  ArrowLeft,
  ArrowRight,
  Globe,
} from 'lucide-react';
import GradientText from './ui/gradient-text';
import GlobeStudy from './ui/globe-study';

const DEFAULT_AVATAR_URL = '';

const ROLES = [
  'Software Engineer',
  'Frontend Engineer',
  'Backend Engineer',
  'Full Stack Engineer',
  'Data Scientist',
  'Machine Learning Engineer',
  'DevOps Engineer',
  'Product Manager',
  'UX Designer',
  'Other',
];

/* ── Ambient Floating Particles ─────────────────────────────── */
function AmbientParticles() {
  const particles = useMemo(() =>
    Array.from({ length: 6 }, (_, i) => ({
      id: i,
      left: `${12 + Math.random() * 76}%`,
      top: `${20 + Math.random() * 60}%`,
      size: 3 + Math.random() * 3,
      delay: Math.random() * 6,
      duration: 6 + Math.random() * 4,
    })), []);

  return (
    <>
      {particles.map(p => (
        <div
          key={p.id}
          style={{
            position: 'absolute',
            left: p.left,
            top: p.top,
            width: `${p.size}px`,
            height: `${p.size}px`,
            borderRadius: '50%',
            background: 'radial-gradient(circle, rgba(200, 138, 46, 0.5), rgba(200, 138, 46, 0))',
            animation: `particle-float ${p.duration}s ease-in-out ${p.delay}s infinite`,
            pointerEvents: 'none',
          }}
        />
      ))}
    </>
  );
}

/* ── Decorative Orbital Ring ────────────────────────────────── */
function OrbitalRing() {
  return (
    <div
      style={{
        position: 'absolute',
        top: '50%',
        left: '50%',
        width: '680px',
        height: '680px',
        marginTop: '-340px',
        marginLeft: '-340px',
        borderRadius: '50%',
        border: '1px solid rgba(220, 203, 184, 0.18)',
        animation: 'orbit-slow 90s linear infinite',
        pointerEvents: 'none',
        zIndex: 1,
      }}
    >
      {/* Orbital Accent Dot */}
      <div
        style={{
          position: 'absolute',
          top: '-4px',
          left: '50%',
          marginLeft: '-4px',
          width: '8px',
          height: '8px',
          borderRadius: '50%',
          background: 'rgba(200, 138, 46, 0.45)',
          boxShadow: '0 0 12px rgba(200, 138, 46, 0.3)',
        }}
      />
    </div>
  );
}

/* ── Main Component ─────────────────────────────────────────── */
export default function StartOverlay({ onStart }) {
  // Navigation phase state: 'landing' (Hero) or 'form' (Session setup)
  const [phase, setPhase] = useState('landing');

  // Candidate session form state (LOCKED)
  const [name, setName] = useState('');
  const [role, setRole] = useState('Software Engineer');
  const [selfIntro, setSelfIntro] = useState('');
  const [resumeFile, setResumeFile] = useState(null);
  const [avatarModelUrl, setAvatarModelUrl] = useState(DEFAULT_AVATAR_URL);
  const [loading, setLoading] = useState(false);

  function handleFileChange(e) {
    if (e.target.files && e.target.files[0]) {
      setResumeFile(e.target.files[0]);
    }
  }

  async function handleStart(withCamera) {
    setLoading(true);
    onStart({
      name: name.trim() || 'Candidate',
      role: role,
      self_intro_text: selfIntro.trim(),
      file: resumeFile,
      avatarModelUrl: avatarModelUrl.trim(),
      withCamera,
    });
  }

  return (
    <div
      className="landing-overlay overlay"
      id="startOverlay"
      role="dialog"
      aria-modal="true"
      aria-labelledby="startTitle"
    >
      {/* ── Ambient Background Layer (Shared across both phases) ── */}
      <div className="landing-ambient-layer">
        {/* Primary warm aurora */}
        <div
          className="landing-ambient-orb"
          style={{
            width: '600px',
            height: '600px',
            top: '-15%',
            right: '-10%',
            background: 'radial-gradient(circle, rgba(200, 138, 46, 0.18) 0%, rgba(220, 203, 184, 0.1) 50%, transparent 80%)',
            animation: 'aurora-drift 18s ease-in-out infinite',
          }}
        />
        {/* Secondary cool-warm orb */}
        <div
          className="landing-ambient-orb"
          style={{
            width: '500px',
            height: '500px',
            bottom: '-10%',
            left: '-8%',
            background: 'radial-gradient(circle, rgba(121, 85, 72, 0.12) 0%, rgba(220, 203, 184, 0.08) 50%, transparent 80%)',
            animation: 'aurora-drift-alt 22s ease-in-out infinite',
          }}
        />
        {/* Tertiary subtle glow */}
        <div
          className="landing-ambient-orb"
          style={{
            width: '350px',
            height: '350px',
            top: '40%',
            left: '50%',
            marginLeft: '-175px',
            background: 'radial-gradient(circle, rgba(251, 248, 243, 0.5) 0%, transparent 70%)',
            animation: 'aurora-drift 25s ease-in-out 5s infinite',
          }}
        />

        {/* Fine grain texture overlay */}
        <div
          style={{
            position: 'absolute',
            inset: 0,
            opacity: 0.03,
            backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)'/%3E%3C/svg%3E")`,
            backgroundRepeat: 'repeat',
            backgroundSize: '128px 128px',
          }}
        />

        <AmbientParticles />
        <OrbitalRing />
      </div>

      {/* ── PHASE 1: LANDING HERO EXPERIENCE ──────────────────── */}
      <div className={`landing-phase ${phase === 'landing' ? 'landing-phase--visible' : 'landing-phase--hidden'}`}>
        {/* Floating Nav Bar */}
        <nav className="landing-nav" aria-label="Landing navigation">
          <div className="landing-nav-brand">
            <div className="landing-nav-brand-icon">
              <Coffee size={17} color="#DCCBB8" />
            </div>
            <span>Lumina AI</span>
          </div>

          <div className="landing-nav-actions">
            <button
              className="landing-nav-btn landing-nav-btn--ghost"
              onClick={() => handleStart(false)}
              type="button"
            >
              Direct Entry
            </button>
            <button
              className="landing-nav-btn landing-nav-btn--solid"
              onClick={() => setPhase('form')}
              type="button"
            >
              Configure Session
            </button>
          </div>
        </nav>

        {/* Hero Section Content */}
        <div className="landing-content" style={{ maxWidth: '660px', textAlign: 'center', paddingTop: '60px' }}>
          {/* Status Badge */}
          <div className="landing-badge">
            <Coffee size={13} />
            <span>AI Executive Interview Suite</span>
            <span style={{
              width: '5px',
              height: '5px',
              borderRadius: '50%',
              background: '#4A7C59',
              boxShadow: '0 0 6px rgba(74, 124, 89, 0.5)',
              display: 'inline-block',
            }} />
          </div>

          {/* Hero Title with GradientText */}
          <h1 id="startTitle" className="landing-title">
            Your Next Interview,{' '}
            <GradientText as="span">Perfected by AI</GradientText>
          </h1>

          {/* Subtitle */}
          <p className="landing-subtitle">
            Powered by LangGraph specialist agents, Chroma RAG vector retrieval,
            and live adaptive scoring — experience the most intelligent mock interview system ever built.
          </p>

          {/* 3D Globe Visual Centerpiece */}
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', margin: '8px 0' }}>
            <div className="landing-hero-globe-chamber">
              <GlobeStudy mode="idle" scale={1.05} />
            </div>
            <div className="landing-globe-info">
              <div className="landing-globe-chip">
                <Globe size={11} color="#C88A2E" />
                <span>Interactive 3D Visual Intelligence Globe</span>
              </div>
            </div>
          </div>

          {/* CTA Action Row */}
          <div className="landing-cta-row" style={{ justifyContent: 'center' }}>
            <button
              className="landing-cta-primary"
              onClick={() => setPhase('form')}
              type="button"
            >
              <span>Get Started</span>
              <ArrowRight size={17} />
            </button>

            <button
              className="landing-cta-secondary"
              onClick={() => setPhase('form')}
              type="button"
            >
              <Video size={16} />
              <span>Configure & Start</span>
            </button>
          </div>

          {/* Feature Badges */}
          <div className="landing-features" style={{ marginTop: '32px' }}>
            <div className="landing-feature-item">
              <span className="landing-feature-dot" style={{ background: 'linear-gradient(135deg, #5A4032, #795548)' }} />
              <Brain size={13} style={{ opacity: 0.6 }} />
              <span>LangGraph Agents</span>
            </div>
            <div className="landing-feature-item">
              <span className="landing-feature-dot" style={{ background: 'linear-gradient(135deg, #C88A2E, #D4A040)' }} />
              <Zap size={13} style={{ opacity: 0.6 }} />
              <span>Real-time Scoring</span>
            </div>
            <div className="landing-feature-item">
              <span className="landing-feature-dot" style={{ background: 'linear-gradient(135deg, #4A7C59, #5E9B6D)' }} />
              <Sparkles size={13} style={{ opacity: 0.6 }} />
              <span>Chroma RAG Retrieval</span>
            </div>
          </div>
        </div>
      </div>

      {/* ── PHASE 2: SESSION SETUP FORM ───────────────────────── */}
      <div className={`landing-phase ${phase === 'form' ? 'landing-phase--visible' : 'landing-phase--hidden'}`}>
        <div className="landing-content">
          {/* Back Button */}
          <button
            className="landing-back-btn"
            onClick={() => setPhase('landing')}
            type="button"
          >
            <ArrowLeft size={14} />
            <span>Back to Overview</span>
          </button>

          {/* Glass Form Card */}
          <div className="landing-glass-card">
            {/* Card Header */}
            <div style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              marginBottom: '24px',
              paddingBottom: '16px',
              borderBottom: '1px solid rgba(220, 203, 184, 0.35)',
            }}>
              <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: '10px',
              }}>
                <div style={{
                  width: '36px',
                  height: '36px',
                  borderRadius: '12px',
                  background: 'linear-gradient(135deg, #2B1B14, #3B2720)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  boxShadow: '0 4px 12px rgba(36, 22, 16, 0.2)',
                }}>
                  <Sparkles size={16} color="#DCCBB8" />
                </div>
                <div>
                  <div style={{
                    fontSize: '14px',
                    fontWeight: 700,
                    color: '#241812',
                    letterSpacing: '-0.01em',
                  }}>
                    Candidate Assessment
                  </div>
                  <div style={{
                    fontSize: '11px',
                    color: '#927E70',
                    fontWeight: 500,
                  }}>
                    Configure your session
                  </div>
                </div>
              </div>

              <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: '4px',
                fontSize: '10px',
                color: '#4A7C59',
                fontWeight: 600,
                fontFamily: 'var(--font-mono)',
                padding: '4px 10px',
                borderRadius: '20px',
                background: 'rgba(74, 124, 89, 0.08)',
                border: '1px solid rgba(74, 124, 89, 0.15)',
              }}>
                <ShieldCheck size={12} />
                <span>LangGraph</span>
              </div>
            </div>

            {/* ── Form Fields ─────────────────────────────────── */}

            {/* Two-column row: Name + Role */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px', marginBottom: '14px' }}>
              {/* Candidate Name */}
              <div className="form-group">
                <label className="landing-field-label" htmlFor="nameInput">
                  <User size={13} className="label-icon" />
                  <span>Full Name</span>
                </label>
                <input
                  id="nameInput"
                  className="landing-input"
                  type="text"
                  placeholder="Alex Johnson"
                  value={name}
                  onChange={e => setName(e.target.value)}
                />
              </div>

              {/* Role */}
              <div className="form-group">
                <label className="landing-field-label" htmlFor="roleSelect">
                  <Briefcase size={13} className="label-icon" />
                  <span>Target Position</span>
                </label>
                <select
                  id="roleSelect"
                  className="landing-input"
                  value={role}
                  onChange={e => setRole(e.target.value)}
                  style={{ cursor: 'pointer' }}
                >
                  {ROLES.map(r => <option key={r} value={r}>{r}</option>)}
                </select>
              </div>
            </div>

            {/* Self Intro Text */}
            <div className="form-group" style={{ marginBottom: '14px' }}>
              <label className="landing-field-label" htmlFor="introInput">
                <FileText size={13} className="label-icon" />
                <span>Self Introduction</span>
                <span className="label-optional">(optional)</span>
              </label>
              <textarea
                id="introInput"
                className="landing-input"
                rows="2"
                placeholder="Briefly introduce your technical background and career goals..."
                value={selfIntro}
                onChange={e => setSelfIntro(e.target.value)}
                style={{ resize: 'none' }}
              />
            </div>

            {/* Resume Upload */}
            <div className="form-group" style={{ marginBottom: '14px' }}>
              <label className="landing-field-label" htmlFor="resumeInput">
                <Upload size={13} className="label-icon" />
                <span>Resume PDF</span>
                <span className="label-optional">(optional)</span>
              </label>
              <div style={{
                position: 'relative',
                padding: '10px 14px',
                background: 'rgba(245, 238, 229, 0.5)',
                border: '1.5px dashed rgba(220, 203, 184, 0.55)',
                borderRadius: '14px',
                display: 'flex',
                alignItems: 'center',
                gap: '10px',
                cursor: 'pointer',
                transition: 'border-color 0.25s, background 0.25s',
              }}>
                <input
                  id="resumeInput"
                  type="file"
                  accept=".pdf"
                  onChange={handleFileChange}
                  style={{
                    position: 'absolute',
                    inset: 0,
                    opacity: 0,
                    cursor: 'pointer',
                  }}
                />
                <div style={{
                  width: '32px',
                  height: '32px',
                  borderRadius: '10px',
                  background: 'rgba(220, 203, 184, 0.35)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  flexShrink: 0,
                }}>
                  <Upload size={14} style={{ color: '#5A4032' }} />
                </div>
                <div>
                  {resumeFile ? (
                    <div style={{ fontSize: '13px', fontWeight: 600, color: '#4A7C59' }}>
                      📄 {resumeFile.name} <span style={{ fontWeight: 400, color: '#927E70' }}>({(resumeFile.size / 1024).toFixed(1)} KB)</span>
                    </div>
                  ) : (
                    <div>
                      <div style={{ fontSize: '13px', color: '#6F5B4F', fontWeight: 500 }}>
                        Click to upload or drag & drop
                      </div>
                      <div style={{ fontSize: '11px', color: '#927E70' }}>
                        PDF only — max 10MB
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Avatar URL */}
            <div className="form-group" style={{ marginBottom: '24px' }}>
              <label className="landing-field-label" htmlFor="avatarUrlInput">
                <Link size={13} className="label-icon" />
                <span>3D Avatar Model URL</span>
                <span className="label-optional">(optional)</span>
              </label>
              <input
                id="avatarUrlInput"
                className="landing-input landing-input-mono"
                type="url"
                placeholder="https://models.readyplayer.me/…glb?morphTargets=ARKit"
                value={avatarModelUrl}
                onChange={e => setAvatarModelUrl(e.target.value)}
              />
            </div>

            {/* ── Action Buttons ────────────────────────────────── */}
            <button
              id="startBtn"
              className="landing-btn-primary"
              disabled={loading}
              onClick={() => handleStart(true)}
            >
              {loading ? (
                <>
                  <div style={{
                    width: '18px',
                    height: '18px',
                    borderRadius: '50%',
                    border: '2.5px solid rgba(251, 248, 243, 0.3)',
                    borderTopColor: '#FBF8F3',
                    animation: 'spin 0.8s linear infinite',
                  }} />
                  <span>Initializing Interview Room…</span>
                </>
              ) : (
                <>
                  <Video size={18} />
                  <span>Start Live Interview</span>
                  <ChevronRight size={16} style={{ opacity: 0.6, marginLeft: '-2px' }} />
                </>
              )}
            </button>

            <button
              id="skipCamBtn"
              className="landing-btn-secondary"
              disabled={loading}
              onClick={() => handleStart(false)}
              style={{ marginTop: '10px' }}
            >
              <VideoOff size={15} />
              <span>Start without Camera</span>
            </button>
          </div>

          {/* ── Feature Indicators ──────────────────────────────── */}
          <div className="landing-features">
            <div className="landing-feature-item">
              <span className="landing-feature-dot" style={{ background: 'linear-gradient(135deg, #5A4032, #795548)' }} />
              <Brain size={13} style={{ opacity: 0.6 }} />
              <span>LangGraph Agents</span>
            </div>
            <div className="landing-feature-item">
              <span className="landing-feature-dot" style={{ background: 'linear-gradient(135deg, #C88A2E, #D4A040)' }} />
              <Zap size={13} style={{ opacity: 0.6 }} />
              <span>Real-time Scoring</span>
            </div>
            <div className="landing-feature-item">
              <span className="landing-feature-dot" style={{ background: 'linear-gradient(135deg, #4A7C59, #5E9B6D)' }} />
              <Sparkles size={13} style={{ opacity: 0.6 }} />
              <span>Chroma RAG Retrieval</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

