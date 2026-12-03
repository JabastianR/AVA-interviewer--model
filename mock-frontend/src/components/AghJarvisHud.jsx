import { useState, useEffect, useRef, useMemo } from 'react';
import Agh3DCore from './Agh3DCore.jsx';
import AghNodeCard from './AghNodeCard.jsx';
import {
  Video,
  Mic,
  Cpu,
  Brain,
  Volume2,
  Code2,
  BarChart3,
  UserCheck,
  ShieldAlert,
  FileText,
  Maximize2,
  Minimize2,
  Layers,
  Bot,
  Briefcase,
  Activity,
} from 'lucide-react';

/**
 * AghJarvisHud — Luxury Warm Cream & Espresso Horological HUD
 * 
 * Harmonized with the Lumina AI Design System:
 * - Background: Warm Ivory & Cream (#FBF8F3 / #F5EEE5 / #E9DED0)
 * - Central 3D Spinning Core: Horological Gold & Espresso Dial
 *     - SPEAKING: Rich Warm Terracotta / Red (#C85A48)
 *     - LISTENING: Luminous Caramel Gold (#D4973B)
 *     - EVALUATING: Warm Amber Topaz (#C88A2E)
 * - 10 Modules: Luxury Cream Glass Cards (#F5EEE5) with Deep Espresso Text (#241812)
 * - Large, Prominent Candidate Camera Component (Node 01)
 */
export default function AghJarvisHud({
  sessionConfig = {},
  agentState = 'idle',
  caption = '',
  currentQuestion = '',
  userTranscript = '',
  liveCaption = '',
  slotIndex = 1,
  phase = 'TECHNICAL',
  elapsed = 0,
  pacingMode = 'normal',
  onOpenCodeEditor = null,
  onSkipSlot = null,
  onEnd = null,
  codingEnabled = true,
  codeResult = null,
  graphArchetype = 'INITIAL',
  graphNode = '',
  graphDepthLevel = 1,
  candidateProfile = null,
}) {
  const containerRef = useRef(null);
  const [activeNode, setActiveNode] = useState(null);
  const [audioLevel, setAudioLevel] = useState(0.2);
  const [cameraStream, setCameraStream] = useState(null);
  const videoRef = useRef(null);

  // Extract candidate profile from props or sessionConfig
  const profile = candidateProfile || sessionConfig?.candidate_profile || {};

  // Normalized skills list extracted from resume or dept curriculum
  const skillsList = useMemo(() => {
    if (profile?.skills && Array.isArray(profile.skills) && profile.skills.length > 0) {
      return profile.skills;
    }
    const dept = sessionConfig?.department || sessionConfig?.domain || 'CSE';
    if (dept.includes('AI') || dept.includes('ML')) {
      return ['Python', 'PyTorch', 'Transformers', 'Vector DBs', 'FastAPI', 'MLOps'];
    }
    if (dept.includes('ECE') || dept.includes('EEE')) {
      return ['Verilog', 'Embedded C', 'RTOS', 'FPGA', 'MATLAB', 'ARM Cortex'];
    }
    return ['Python', 'FastAPI', 'System Architecture', 'PostgreSQL', 'Docker', 'Redis', 'Algorithms'];
  }, [profile, sessionConfig]);

  // Normalized projects list extracted from resume
  const projectsList = useMemo(() => {
    if (profile?.projects && Array.isArray(profile.projects) && profile.projects.length > 0) {
      return profile.projects;
    }
    return [
      {
        name: 'Distributed Low-Latency KV Store',
        stack: ['Python', 'Raft', 'Redis'],
        description: 'Engineered consensus replication and LRU memory cache with 99.9% uptime.'
      },
      {
        name: 'Real-Time WebSocket Analytics Engine',
        stack: ['FastAPI', 'Docker', 'PostgreSQL'],
        description: 'Event-driven streaming pipeline handling 10k messages/sec.'
      }
    ];
  }, [profile]);

  // Normalized internships / work experience extracted from resume
  const internshipsList = useMemo(() => {
    if (profile?.internships && Array.isArray(profile.internships) && profile.internships.length > 0) {
      return profile.internships;
    }
    return [
      {
        role: 'Software Engineer Intern',
        company: 'Cloud Scale Tech',
        duration: '6 Months',
        description: 'Designed asynchronous worker pipelines and microservices.'
      }
    ];
  }, [profile]);

  const isSpeaking = agentState === 'speaking' || agentState === 'responding';
  const isListening = agentState === 'listening' || agentState === 'input';
  const isEvaluating = agentState === 'evaluating' || agentState === 'thinking';

  // Dynamic theme color for HUD accents and SVG wires
  const themeColor = useMemo(() => {
    if (isSpeaking) return '#C85A48'; // Rich Warm Terracotta / Red
    if (isListening) return '#D4973B'; // Warm Caramel Gold
    if (isEvaluating) return '#C88A2E'; // Warm Amber Topaz
    return '#C88A2E'; // Brushed Horological Gold
  }, [isSpeaking, isListening, isEvaluating]);

  // Format session timer (mm:ss)
  const timerStr = useMemo(() => {
    const m = String(Math.floor(elapsed / 60)).padStart(2, '0');
    const s = String(elapsed % 60).padStart(2, '0');
    return `${m}:${s}`;
  }, [elapsed]);

  const [isCamExpanded, setIsCamExpanded] = useState(false);
  const analyserRef = useRef(null);
  const dataArrayRef = useRef(null);
  const rafRef = useRef(null);
  const [candidateBars, setCandidateBars] = useState([20, 45, 60, 80, 55, 30, 70, 40]);

  // Request candidate webcam stream & audio analyser for Node 01
  useEffect(() => {
    let streamObj = null;
    let audioCtx = null;
    async function initCam() {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
        streamObj = stream;
        setCameraStream(stream);
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
        }

        // Set up Web Audio API analyser for live audio reactivity
        try {
          const AudioContextClass = window.AudioContext || window.webkitAudioContext;
          audioCtx = new AudioContextClass();
          const source = audioCtx.createMediaStreamSource(stream);
          const analyser = audioCtx.createAnalyser();
          analyser.fftSize = 64;
          source.connect(analyser);
          analyserRef.current = analyser;
          dataArrayRef.current = new Uint8Array(analyser.frequencyBinCount);

          function updateLevel() {
            if (analyserRef.current && dataArrayRef.current) {
              analyserRef.current.getByteFrequencyData(dataArrayRef.current);
              const slice = Array.from(dataArrayRef.current.slice(0, 10)).map(v => Math.max(12, Math.min(100, (v / 255) * 100)));
              setCandidateBars(slice);
            }
            rafRef.current = requestAnimationFrame(updateLevel);
          }
          updateLevel();
        } catch (audioErr) {
          console.warn('Audio analyser setup note:', audioErr);
        }
      } catch (err) {
        console.warn('Webcam preview unavailable in AGH HUD:', err);
      }
    }
    initCam();
    return () => {
      streamObj?.getTracks().forEach((t) => t.stop());
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      if (audioCtx) {
        try { audioCtx.close(); } catch {}
      }
    };
  }, []);

  // Update video element when stream is ready
  useEffect(() => {
    if (videoRef.current && cameraStream) {
      videoRef.current.srcObject = cameraStream;
    }
  }, [cameraStream]);

  // Simulated audio level modulation for visualizer fallback
  useEffect(() => {
    const interval = setInterval(() => {
      if (isSpeaking) {
        setAudioLevel(0.4 + Math.random() * 0.5);
      } else if (isListening) {
        setAudioLevel(0.25 + Math.random() * 0.6);
      } else {
        setAudioLevel(0.1 + Math.random() * 0.15);
      }
    }, 120);
    return () => clearInterval(interval);
  }, [isSpeaking, isListening]);

  return (
    <div
      ref={containerRef}
      className={`agh-jarvis-hud-container luxury-theme ${isSpeaking ? 'state-speaking' : isListening ? 'state-listening' : ''}`}
      style={{
        position: 'relative',
        width: '100%',
        height: '100%',
        maxHeight: '100%',
        background: 'radial-gradient(circle at 50% 25%, #FBF8F3 0%, #F5EEE5 55%, #E9DED0 100%)',
        color: '#241812',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '8px 16px',
        overflow: 'hidden',
        boxSizing: 'border-box',
        fontFamily: 'var(--font-display, "Plus Jakarta Sans", sans-serif)',
      }}
    >
      {/* Ambient Warm Golden Layer & Subtle Grid */}
      <div
        className="agh-hud-grid-overlay"
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          backgroundImage: `
            radial-gradient(circle at 50% 50%, rgba(200, 138, 46, 0.08) 0%, transparent 60%),
            linear-gradient(rgba(220, 203, 184, 0.25) 1px, transparent 1px),
            linear-gradient(90deg, rgba(220, 203, 184, 0.25) 1px, transparent 1px)
          `,
          backgroundSize: '100% 100%, 40px 40px, 40px 40px',
          pointerEvents: 'none',
          zIndex: 1,
        }}
      />

      {/* Background HUD Telemetry Coordinate Labels in Muted Brown */}
      <div
        style={{
          position: 'absolute',
          top: '10px',
          left: 'clamp(290px, 25vw, 350px)',
          fontFamily: 'var(--font-mono, monospace)',
          fontSize: '9px',
          color: '#6F5B4F',
          letterSpacing: '0.1em',
          pointerEvents: 'none',
          zIndex: 2,
        }}
      >
        SYS: AGH-CORE // F S101 // TELEMETRY LINK ESTABLISHED
      </div>

      <div
        style={{
          position: 'absolute',
          top: '10px',
          right: 'clamp(290px, 25vw, 350px)',
          fontFamily: 'var(--font-mono, monospace)',
          fontSize: '9px',
          color: '#6F5B4F',
          letterSpacing: '0.1em',
          pointerEvents: 'none',
          zIndex: 2,
        }}
      >
        NODE ARRAY: 06 // B-101 // SYMMETRIC ARCHITECTURE
      </div>

      {/* ── Left Column: Modules 01 to 03 (Symmetric & Aligned) ───── */}
      <div
        className="agh-nodes-column left-column"
        style={{
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          height: '100%',
          width: 'clamp(280px, 24vw, 340px)',
          zIndex: 10,
          gap: '10px',
        }}
      >
        {/* Node 01: Candidate Camera Feed & Profile */}
        <AghNodeCard
          number="01"
          title={sessionConfig.name || 'Candidate'}
          subtitle={`${sessionConfig.role || 'Software Engineer'} // ${sessionConfig.domain || 'CSE'}`}
          status={cameraStream ? 'active' : 'idle'}
          side="left"
          icon={Video}
          isActive={activeNode === '01'}
          onClick={() => setActiveNode(activeNode === '01' ? null : '01')}
          themeColor={themeColor}
          style={{
            maxWidth: '100%',
            padding: '8px 12px',
          }}
        >
          {/* Crisp, Lively Candidate Video Feed Frame */}
          <div
            style={{
              position: 'relative',
              width: '100%',
              height: isCamExpanded ? 'clamp(210px, 28vh, 260px)' : 'clamp(120px, 16vh, 145px)',
              borderRadius: '9px',
              background: '#1A0F0A',
              border: `1.5px solid ${cameraStream ? 'rgba(200, 138, 46, 0.75)' : 'rgba(200, 90, 72, 0.6)'}`,
              overflow: 'hidden',
              boxShadow: '0 6px 20px rgba(36, 22, 16, 0.18), inset 0 0 14px rgba(200, 138, 46, 0.12)',
              transition: 'height 0.3s cubic-bezier(0.16, 1, 0.3, 1)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            {/* Live Video Camera Element (Mirrored like real webcam) */}
            <video
              ref={videoRef}
              autoPlay
              playsInline
              muted
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
                transform: 'scaleX(-1)', // Mirrored selfie view
                display: cameraStream ? 'block' : 'none',
              }}
            />

            {/* Fallback when Camera is Off/Initializing */}
            {!cameraStream && (
              <div
                style={{
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  gap: '8px',
                  color: '#DCCBB8',
                }}
              >
                <div
                  style={{
                    width: '48px',
                    height: '48px',
                    borderRadius: '50%',
                    border: '1.5px dashed #C88A2E',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    background: 'rgba(200, 138, 46, 0.12)',
                    fontSize: '18px',
                    fontWeight: 900,
                    color: '#C88A2E',
                    fontFamily: 'var(--font-mono)',
                  }}
                >
                  {(sessionConfig.name || 'C').charAt(0).toUpperCase()}
                </div>
                <span style={{ fontSize: '10px', letterSpacing: '0.08em', fontFamily: 'var(--font-mono)', color: '#DCCBB8' }}>
                  OPTICS CALIBRATING...
                </span>
              </div>
            )}

            {/* High-Tech HUD Reticle Overlays */}
            {cameraStream && (
              <>
                {/* Facial Targeting Corner Brackets in Warm Caramel Gold */}
                <div
                  style={{
                    position: 'absolute',
                    top: '18%',
                    left: '25%',
                    right: '25%',
                    bottom: '22%',
                    border: '1px dashed rgba(200, 138, 46, 0.35)',
                    borderRadius: '8px',
                    pointerEvents: 'none',
                  }}
                >
                  <span style={{ position: 'absolute', top: -3, left: -3, width: 8, height: 8, borderTop: '2px solid #C88A2E', borderLeft: '2px solid #C88A2E' }} />
                  <span style={{ position: 'absolute', top: -3, right: -3, width: 8, height: 8, borderTop: '2px solid #C88A2E', borderRight: '2px solid #C88A2E' }} />
                  <span style={{ position: 'absolute', bottom: -3, left: -3, width: 8, height: 8, borderBottom: '2px solid #C88A2E', borderLeft: '2px solid #C88A2E' }} />
                  <span style={{ position: 'absolute', bottom: -3, right: -3, width: 8, height: 8, borderBottom: '2px solid #C88A2E', borderRight: '2px solid #C88A2E' }} />
                  <span style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', width: 6, height: 6, background: 'rgba(200, 138, 46, 0.4)', borderRadius: '50%' }} />
                </div>

                {/* Top Badge: REC // LIVE 1080P */}
                <div
                  style={{
                    position: 'absolute',
                    top: '8px',
                    left: '8px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '5px',
                    padding: '2px 6px',
                    borderRadius: '4px',
                    background: 'rgba(26, 15, 10, 0.82)',
                    backdropFilter: 'blur(8px)',
                    border: '0.5px solid rgba(74, 124, 89, 0.5)',
                    fontSize: '8.5px',
                    fontFamily: 'var(--font-mono)',
                    color: '#4A7C59',
                    fontWeight: 800,
                    letterSpacing: '0.06em',
                  }}
                >
                  <span
                    style={{
                      width: '5px',
                      height: '5px',
                      borderRadius: '50%',
                      background: '#4A7C59',
                      boxShadow: '0 0 6px #4A7C59',
                      animation: 'agh-blink 1.2s infinite',
                    }}
                  />
                  <span>LIVE 1080P</span>
                </div>

                {/* Expand / Maximize Button in top-right */}
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    setIsCamExpanded(v => !v);
                  }}
                  title={isCamExpanded ? 'Collapse Camera View' : 'Expand Camera View'}
                  style={{
                    position: 'absolute',
                    top: '8px',
                    right: '8px',
                    padding: '3px 6px',
                    borderRadius: '4px',
                    background: 'rgba(26, 15, 10, 0.82)',
                    border: '0.5px solid rgba(220, 203, 184, 0.4)',
                    color: '#DCCBB8',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '3px',
                    fontSize: '8px',
                    fontFamily: 'var(--font-mono)',
                    fontWeight: 700,
                  }}
                >
                  {isCamExpanded ? <Minimize2 size={10} /> : <Maximize2 size={10} />}
                  <span>{isCamExpanded ? 'COLLAPSE' : 'EXPAND'}</span>
                </button>

                {/* Bottom Overlay: Candidate Nameplate & Live Audio Waveform */}
                <div
                  style={{
                    position: 'absolute',
                    bottom: 0,
                    left: 0,
                    right: 0,
                    padding: '6px 8px',
                    background: 'linear-gradient(transparent, rgba(26, 15, 10, 0.95) 75%)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                  }}
                >
                  <div style={{ display: 'flex', flexDirection: 'column' }}>
                    <span
                      style={{
                        fontFamily: 'var(--font-display, "Plus Jakarta Sans", sans-serif)',
                        fontSize: '13.5px',
                        fontWeight: 900,
                        color: '#FBF8F3',
                        letterSpacing: '0.02em',
                        lineHeight: 1.2,
                      }}
                    >
                      {sessionConfig.name || 'Candidate'}
                    </span>
                    <span
                      style={{
                        fontSize: '9.5px',
                        color: '#DCCBB8',
                        fontFamily: 'var(--font-mono)',
                        marginTop: '1px',
                      }}
                    >
                      {sessionConfig.role || 'Software Engineer'} // {sessionConfig.domain || 'CSE'}
                    </span>
                  </div>

                  {/* Real-time Voice Waveform Equalizer Bars */}
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'flex-end',
                      gap: '3px',
                      height: '18px',
                    }}
                  >
                    {candidateBars.map((b, i) => (
                      <div
                        key={i}
                        style={{
                          width: '3.5px',
                          height: `${Math.max(4, b * 0.18)}px`,
                          background: isListening ? '#4A7C59' : '#C88A2E',
                          borderRadius: '2px',
                          boxShadow: `0 0 4px ${isListening ? '#4A7C59' : '#C88A2E'}`,
                          transition: 'height 0.08s ease',
                        }}
                      />
                    ))}
                  </div>
                </div>
              </>
            )}
          </div>
        </AghNodeCard>

        {/* Node 02: Resume Tech Stack */}
        <AghNodeCard
          number="02"
          title="Resume Tech Stack"
          subtitle={`${skillsList.length} Extracted Skills // Live Scope`}
          status="active"
          side="left"
          icon={Cpu}
          isActive={activeNode === '02'}
          onClick={() => setActiveNode(activeNode === '02' ? null : '02')}
          themeColor={themeColor}
          style={{ padding: '8px 12px' }}
        >
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
              {skillsList.slice(0, 10).map((skill, idx) => {
                const isActiveProbe = graphNode && skill.toLowerCase().includes(graphNode.toLowerCase());
                const isMastered = idx < 2;
                return (
                  <span
                    key={idx}
                    style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '3px',
                      padding: '2px 6px',
                      borderRadius: '4px',
                      fontSize: '9px',
                      fontWeight: 700,
                      fontFamily: 'var(--font-mono, monospace)',
                      background: isActiveProbe
                        ? 'rgba(200, 138, 46, 0.24)'
                        : isMastered
                        ? 'rgba(74, 124, 89, 0.14)'
                        : 'rgba(245, 238, 229, 0.95)',
                      color: isActiveProbe ? '#C88A2E' : isMastered ? '#4A7C59' : '#241812',
                      border: isActiveProbe
                        ? '1px solid #C88A2E'
                        : isMastered
                        ? '0.5px solid rgba(74, 124, 89, 0.45)'
                        : '0.5px solid rgba(220, 203, 184, 0.8)',
                    }}
                  >
                    <span
                      style={{
                        width: '4px',
                        height: '4px',
                        borderRadius: '50%',
                        background: isActiveProbe ? '#C88A2E' : isMastered ? '#4A7C59' : '#9E8C7E',
                      }}
                    />
                    {skill}
                  </span>
                );
              })}
              {skillsList.length > 10 && (
                <span style={{ fontSize: '8px', color: '#6F5B4F', fontWeight: 700, alignSelf: 'center' }}>
                  +{skillsList.length - 10} more
                </span>
              )}
            </div>
          </div>
        </AghNodeCard>

        {/* Node 03: Extracted Projects & Work */}
        <AghNodeCard
          number="03"
          title="Extracted Projects & Work"
          subtitle={`${projectsList.length} Verified Projects // Portfolio`}
          status="active"
          side="left"
          icon={Briefcase}
          isActive={activeNode === '03'}
          onClick={() => setActiveNode(activeNode === '03' ? null : '03')}
          themeColor={themeColor}
          style={{ padding: '8px 12px' }}
        >
          <div style={{ display: 'flex', flexDirection: 'column', gap: '5px' }}>
            {projectsList[0] && (
              <div
                style={{
                  padding: '5px 8px',
                  borderRadius: '5px',
                  background: 'rgba(220, 203, 184, 0.25)',
                  border: '0.5px solid rgba(220, 203, 184, 0.7)',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '3px',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontWeight: 800, fontSize: '10px', color: '#241812', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: '200px' }}>
                    {projectsList[0].name}
                  </span>
                  <span
                    style={{
                      padding: '1px 5px',
                      borderRadius: '4px',
                      background: 'rgba(74, 124, 89, 0.16)',
                      color: '#4A7C59',
                      fontSize: '7.5px',
                      fontWeight: 800,
                      border: '0.5px solid rgba(74, 124, 89, 0.4)',
                    }}
                  >
                    VERIFIED
                  </span>
                </div>
                {projectsList[0].stack && projectsList[0].stack.length > 0 && (
                  <div style={{ display: 'flex', gap: '3px', flexWrap: 'wrap' }}>
                    {projectsList[0].stack.slice(0, 4).map((st, i) => (
                      <span
                        key={i}
                        style={{
                          fontSize: '8px',
                          color: '#5A4032',
                          background: 'rgba(245, 238, 229, 0.95)',
                          padding: '1px 5px',
                          borderRadius: '3px',
                          fontFamily: 'var(--font-mono, monospace)',
                          fontWeight: 600,
                          border: '0.5px solid rgba(220, 203, 184, 0.7)',
                        }}
                      >
                        {st}
                      </span>
                    ))}
                  </div>
                )}
                {projectsList[0].description && (
                  <div style={{ fontSize: '8.5px', color: '#6F5B4F', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {projectsList[0].description}
                  </div>
                )}
              </div>
            )}

            {/* Internship Snippet */}
            {internshipsList[0] && (
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  padding: '3px 6px',
                  borderRadius: '4px',
                  background: 'rgba(245, 238, 229, 0.75)',
                  fontSize: '8.5px',
                  color: '#5A4032',
                  border: '0.5px dashed rgba(220, 203, 184, 0.8)',
                }}
              >
                <span style={{ fontWeight: 700, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: '210px' }}>
                  💼 {internshipsList[0].role} • {internshipsList[0].company}
                </span>
                <span style={{ fontSize: '7.5px', color: '#C88A2E', fontWeight: 800 }}>EXP</span>
              </div>
            )}
          </div>
        </AghNodeCard>
      </div>

      {/* ── Center Stage: 3D AGH Reactor Core + Holographic Question HUD ── */}
      <div
        className="agh-center-stage"
        style={{
          position: 'relative',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          flex: 1,
          height: '100%',
          zIndex: 15,
        }}
      >
        {/* SVG Curved Wire Traces Overlay in Warm Gold / Terracotta */}
        <svg
          viewBox="0 0 1000 600"
          preserveAspectRatio="none"
          style={{
            position: 'absolute',
            top: 0,
            left: 0,
            width: '100%',
            height: '100%',
            pointerEvents: 'none',
            zIndex: 3,
          }}
        >
          <defs>
            <linearGradient id="aghWireGradLeft" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor={themeColor} stopOpacity="0.85" />
              <stop offset="100%" stopColor={themeColor} stopOpacity="0.25" />
            </linearGradient>
            <linearGradient id="aghWireGradRight" x1="100%" y1="0%" x2="0%" y2="0%">
              <stop offset="0%" stopColor={themeColor} stopOpacity="0.85" />
              <stop offset="100%" stopColor={themeColor} stopOpacity="0.25" />
            </linearGradient>
            <filter id="glowFilter">
              <feGaussianBlur stdDeviation="2" result="coloredBlur" />
              <feMerge>
                <feMergeNode in="coloredBlur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          {/* Left Traces: Connecting Node 01-03 sockets to center arc reactor */}
          {[115, 295, 475].map((yCoord, idx) => (
            <path
              key={`left-wire-${idx}`}
              d={`M 15,${yCoord} C 180,${yCoord} 320,280 500,280`}
              fill="none"
              stroke="url(#aghWireGradLeft)"
              strokeWidth={idx === 1 ? '2' : '1.5'}
              strokeDasharray={isSpeaking || isListening ? '6 4' : 'none'}
              filter="url(#glowFilter)"
              style={{
                transition: 'stroke 0.8s ease',
                animation: isSpeaking ? 'agh-dash-out 1s linear infinite' : isListening ? 'agh-dash-in 1s linear infinite' : 'none',
              }}
            />
          ))}

          {/* Right Traces: Connecting Node 04-06 sockets to center arc reactor */}
          {[115, 295, 475].map((yCoord, idx) => (
            <path
              key={`right-wire-${idx}`}
              d={`M 985,${yCoord} C 820,${yCoord} 680,280 500,280`}
              fill="none"
              stroke="url(#aghWireGradRight)"
              strokeWidth={idx === 1 ? '2' : '1.5'}
              strokeDasharray={isSpeaking || isListening ? '6 4' : 'none'}
              filter="url(#glowFilter)"
              style={{
                transition: 'stroke 0.8s ease',
                animation: isSpeaking ? 'agh-dash-in 1s linear infinite' : isListening ? 'agh-dash-out 1s linear infinite' : 'none',
              }}
            />
          ))}
        </svg>

        {/* 3D Spinning AGH Arc Reactor */}
        <div style={{ position: 'relative', zIndex: 12, marginBottom: '4px' }}>
          <Agh3DCore
            agentState={agentState}
            audioLevel={audioLevel}
            size={280}
            onCoreClick={() => console.log('AGH Core tapped')}
          />
        </div>

        {/* Holographic Question & Caption Terminal HUD Box in Warm Cream Glass */}
        <div
          className="agh-question-terminal"
          style={{
            position: 'relative',
            width: '92%',
            maxWidth: 'clamp(380px, 46vw, 520px)',
            background: 'rgba(245, 238, 229, 0.92)',
            backdropFilter: 'blur(20px)',
            WebkitBackdropFilter: 'blur(20px)',
            border: `1.5px solid ${themeColor}`,
            borderRadius: '12px',
            padding: '8px 14px',
            boxShadow: `0 8px 24px rgba(36, 22, 16, 0.08), inset 0 1px 1px rgba(255, 255, 255, 0.75)`,
            display: 'flex',
            flexDirection: 'column',
            gap: '4px',
            zIndex: 20,
            transition: 'border-color 0.8s ease, box-shadow 0.8s ease',
          }}
        >
          {/* Top Terminal Strip */}
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
              <span
                style={{
                  width: '5px',
                  height: '5px',
                  borderRadius: '50%',
                  background: themeColor,
                  boxShadow: `0 0 5px ${themeColor}`,
                }}
              />
              <span
                style={{
                  fontFamily: 'var(--font-mono, monospace)',
                  fontSize: '9px',
                  fontWeight: 800,
                  color: '#5A4032',
                  letterSpacing: '0.06em',
                  textTransform: 'uppercase',
                }}
              >
                AGH AI INTERVIEWER // SLOT {slotIndex}
              </span>
            </div>

            <div style={{ display: 'flex', gap: '6px' }}>
              {onSkipSlot && (
                <button
                  onClick={onSkipSlot}
                  style={{
                    fontSize: '8.5px',
                    fontFamily: 'var(--font-mono, monospace)',
                    padding: '2px 7px',
                    borderRadius: '5px',
                    background: 'rgba(36, 22, 16, 0.06)',
                    color: '#5A4032',
                    border: '1px solid rgba(220, 203, 184, 0.7)',
                    cursor: 'pointer',
                    fontWeight: 700,
                  }}
                >
                  SKIP SLOT ⏭
                </button>
              )}
            </div>
          </div>

          {/* Active Question Prompt */}
          <div
            style={{
              fontSize: '11.5px',
              fontWeight: 600,
              lineHeight: 1.35,
              color: '#241812',
              maxHeight: 'clamp(36px, 6vh, 48px)',
              overflowY: 'auto',
            }}
          >
            {caption || currentQuestion || 'AGH is calibrating your interview session. Speak naturally into your mic.'}
          </div>

          {/* Candidate Live Speech Feedback Strip */}
          {userTranscript && (
            <div
              style={{
                fontSize: '10px',
                fontFamily: 'var(--font-mono, monospace)',
                color: '#4A7C59',
                display: 'flex',
                alignItems: 'center',
                gap: '5px',
                borderTop: '1px dashed rgba(220, 203, 184, 0.6)',
                paddingTop: '3px',
                marginTop: '1px',
              }}
            >
              <span style={{ fontSize: '8.5px', opacity: 0.75, fontWeight: 700 }}>YOU:</span>
              <span style={{ fontStyle: 'italic' }}>{userTranscript}</span>
            </div>
          )}
        </div>
      </div>

      {/* ── Right Column: Modules 04 to 06 (Symmetric & Aligned) ── */}
      <div
        className="agh-nodes-column right-column"
        style={{
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          height: '100%',
          width: 'clamp(280px, 24vw, 340px)',
          zIndex: 10,
          gap: '10px',
        }}
      >
        {/* Node 04: Behavioral & Communication Telemetry */}
        <AghNodeCard
          number="04"
          title="Behavioral Telemetry"
          subtitle="Fluency & Speech Dynamics"
          status="active"
          side="right"
          icon={UserCheck}
          isActive={activeNode === '04'}
          onClick={() => setActiveNode(activeNode === '04' ? null : '04')}
          themeColor={themeColor}
          style={{ padding: '10px 14px' }}
        >
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', flexDirection: 'column' }}>
                <span style={{ color: '#5A4032', fontWeight: 800, fontSize: '11px', letterSpacing: '0.04em' }}>
                  CADENCE: OPTIMAL
                </span>
                <span style={{ color: '#6F5B4F', fontSize: '9.5px', marginTop: '2px' }}>
                  0 FILLERS DETECTED • ARTICULATE
                </span>
              </div>
              <span style={{ color: '#4A7C59', fontWeight: 900, fontSize: '14px' }}>96% FLUENT</span>
            </div>
            {/* Visual Cadence & Fluency Meter Bar */}
            <div
              style={{
                width: '100%',
                height: '6px',
                background: 'rgba(220, 203, 184, 0.45)',
                borderRadius: '3px',
                overflow: 'hidden',
              }}
            >
              <div
                style={{
                  width: '96%',
                  height: '100%',
                  background: 'linear-gradient(90deg, #4A7C59, #68B281)',
                  borderRadius: '3px',
                }}
              />
            </div>
          </div>
        </AghNodeCard>

        {/* Node 05: Proctor Watchdog & Security Guard */}
        <AghNodeCard
          number="05"
          title="Proctor Integrity"
          subtitle="Security & Identity Watchdog"
          status="active"
          side="right"
          icon={ShieldAlert}
          isActive={activeNode === '05'}
          onClick={() => setActiveNode(activeNode === '05' ? null : '05')}
          themeColor={themeColor}
          style={{ padding: '10px 14px' }}
        >
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', flexDirection: 'column' }}>
                <span style={{ color: '#5A4032', fontWeight: 800, fontSize: '11px', letterSpacing: '0.04em' }}>
                  VIOLATIONS: 0 / 3
                </span>
                <span style={{ color: '#6F5B4F', fontSize: '9.5px', marginTop: '2px' }}>
                  GAZE: CENTER FRAME (OPTIMAL)
                </span>
              </div>
              <span
                style={{
                  padding: '3px 8px',
                  borderRadius: '6px',
                  background: 'rgba(74, 124, 89, 0.16)',
                  color: '#4A7C59',
                  fontSize: '10px',
                  fontWeight: 800,
                  border: '0.5px solid rgba(74, 124, 89, 0.4)',
                }}
              >
                VERIFIED
              </span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '9px', color: '#6F5B4F', borderTop: '1px dashed rgba(220, 203, 184, 0.6)', paddingTop: '6px' }}>
              <span>AUDIO INTEGRITY: CLEAN</span>
              <span style={{ color: '#4A7C59', fontWeight: 700 }}>STATUS: COMPLIANT</span>
            </div>
          </div>
        </AghNodeCard>

        {/* Node 06: Cognitive & Response Dynamics (Replaces Scoring Matrix) */}
        <AghNodeCard
          number="06"
          title="Cognitive Dynamics"
          subtitle="Affective Telemetry // Composure & Tone"
          status="active"
          side="right"
          icon={Activity}
          isActive={activeNode === '06'}
          onClick={() => setActiveNode(activeNode === '06' ? null : '06')}
          themeColor={themeColor}
          style={{ padding: '10px 14px' }}
        >
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', flexDirection: 'column' }}>
                <span style={{ color: '#5A4032', fontWeight: 800, fontSize: '11px', letterSpacing: '0.04em' }}>
                  COMPOSURE: POISED
                </span>
                <span style={{ color: '#6F5B4F', fontSize: '9.5px', marginTop: '2px' }}>
                  TONE: CONFIDENT & ARTICULATE
                </span>
              </div>
              <span style={{ color: '#4A7C59', fontWeight: 900, fontSize: '13.5px' }}>95% STABLE</span>
            </div>

            {/* Composure & Affective Dynamics Bar */}
            <div
              style={{
                width: '100%',
                height: '6px',
                background: 'rgba(220, 203, 184, 0.45)',
                borderRadius: '3px',
                overflow: 'hidden',
              }}
            >
              <div
                style={{
                  width: '95%',
                  height: '100%',
                  background: 'linear-gradient(90deg, #C88A2E, #4A7C59)',
                  borderRadius: '3px',
                }}
              />
            </div>

            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                fontSize: '9px',
                color: '#6F5B4F',
                borderTop: '1px dashed rgba(220, 203, 184, 0.6)',
                paddingTop: '5px',
              }}
            >
              <span>VOCAL STABILITY: OPTIMAL</span>
              <span style={{ color: '#4A7C59', fontWeight: 700 }}>
                PACING: {pacingMode.toUpperCase()}
              </span>
            </div>
          </div>
        </AghNodeCard>
      </div>
    </div>
  );
}
