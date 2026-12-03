import { useState, useEffect } from 'react';
import { Award, FileDown, RotateCcw, CheckCircle2, AlertCircle, BarChart3, Target, Sparkles, BookOpen, Calendar, GraduationCap } from 'lucide-react';
import { API_BASE_URL } from '../config.js';

export default function EndOverlay({ sessionConfig, onRestart }) {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const sessionId = sessionConfig?.sessionId;

  useEffect(() => {
    if (!sessionId) {
      setLoading(false);
      return;
    }

    let isMounted = true;
    const fetchReport = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/api/interview/${sessionId}/report`);
        if (!res.ok) {
          throw new Error('Report is currently being processed by Feedback Agent...');
        }
        const data = await res.json();
        if (isMounted) {
          setReport(data);
          setLoading(false);
        }
      } catch (err) {
        if (isMounted) {
          setError(err.message);
          // Retry poll after 3 seconds if processing
          setTimeout(fetchReport, 3000);
        }
      }
    };

    fetchReport();
    return () => { isMounted = false; };
  }, [sessionId]);

  const handleDownloadPDF = () => {
    if (sessionId) {
      window.open(`${API_BASE_URL}/api/interview/${sessionId}/download-pdf`, '_blank');
    }
  };

  const overallVal = typeof report?.overall_percent === 'number' ? report.overall_percent : (typeof report?.overall_score === 'number' ? report.overall_score : 0);
  const fpsScore = typeof report?.fps === 'number' ? report.fps : (overallVal / 10.0);
  const coverage = report?.topic_coverage;
  const deptLabel = report?.department_label || sessionConfig?.departmentLabel || report?.department || sessionConfig?.department || 'Engineering';
  const deptCode = report?.department || sessionConfig?.department || 'ENG';
  const hasCoding = report?.coding_score != null && report.coding_score > 0;
  const isNonCodingDept = ['MECH', 'CIVIL', 'CHEM', 'BIO_TECH', 'BME', 'PROD', 'METALLURGY', 'MINING', 'AGRI', 'MBA'].includes(deptCode);

  const formatScoreStr = (val) => {
    if (typeof val === 'number') return `${val.toFixed(1)}%`;
    if (val === 'not_assessed') return 'Not Assessed';
    return 'N/A';
  };

  const roadmapItems = report?.study_roadmap || report?.career_roadmaps || [];

  return (
    <div
      className="overlay"
      id="endOverlay"
      role="dialog"
      aria-modal="true"
      aria-labelledby="endTitle"
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 100,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        background: 'rgba(36, 22, 16, 0.4)',
        backdropFilter: 'blur(16px)',
        WebkitBackdropFilter: 'blur(16px)',
        padding: '24px',
        overflowY: 'auto',
      }}
    >
      <div
        className="overlay-card"
        style={{
          maxWidth: '740px',
          width: '100%',
          maxHeight: '90vh',
          overflowY: 'auto',
          textAlign: 'left',
          background: 'rgba(251, 248, 243, 0.94)',
          backdropFilter: 'blur(24px)',
          WebkitBackdropFilter: 'blur(24px)',
          border: '1px solid rgba(220, 203, 184, 0.7)',
          borderRadius: '24px',
          padding: '36px',
          boxShadow: '0 20px 50px rgba(36, 22, 16, 0.18), inset 0 1px 1px rgba(255, 255, 255, 0.7)',
        }}
      >
        {loading ? (
          <div style={{ textAlign: 'center', padding: '40px 0' }}>
            <div className="spinner" style={{ margin: '0 auto 20px auto', width: '40px', height: '40px', border: '3px solid rgba(220, 203, 184, 0.5)', borderTopColor: '#241610', borderRadius: '50%', animation: 'spin 1s linear infinite' }} />
            <h2 id="endTitle" style={{ fontSize: '22px', fontWeight: 800, color: '#241812', marginBottom: '8px' }}>
              Compiling Hiring Manager Placement Audit Report…
            </h2>
            <p style={{ color: '#6F5B4F', fontSize: '14px', maxWidth: '480px', margin: '0 auto' }}>
              Feedback Agent is reviewing answer scores and discipline coverage data for <strong>{sessionConfig?.name || 'Candidate'}</strong> ({deptLabel}).
            </p>
            {error && (
              <div style={{ fontSize: '12px', color: '#C88A2E', marginTop: '16px', background: 'rgba(245, 238, 229, 0.8)', border: '1px solid rgba(220, 203, 184, 0.6)', padding: '8px 16px', borderRadius: '12px', display: 'inline-block' }}>
                {error}
              </div>
            )}
          </div>
        ) : (
          <div>
            {/* Header Title, Department & Placement Verdict Badge */}
            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'flex-start',
                marginBottom: '20px',
                borderBottom: '1px solid rgba(220, 203, 184, 0.6)',
                paddingBottom: '16px',
                flexWrap: 'wrap',
                gap: '12px',
              }}
            >
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                  <Award size={22} style={{ color: '#241610' }} />
                  <h1 id="endTitle" style={{ fontSize: '22px', fontWeight: 800, color: '#241812', margin: 0, fontFamily: 'var(--font-display)' }}>
                    Campus Placement Audit Report
                  </h1>
                </div>
                <div style={{ fontSize: '13px', color: '#6F5B4F', display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                  <span>Candidate: <strong style={{ color: '#241812' }}>{report?.candidate_name || report?.username || sessionConfig?.name}</strong></span>
                  <span>•</span>
                  <span>Role: <strong style={{ color: '#5A4032' }}>{report?.role || sessionConfig?.role}</strong></span>
                  <span>•</span>
                  <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', background: 'rgba(52, 32, 25, 0.08)', padding: '2px 8px', borderRadius: '6px', fontWeight: 600, color: '#5A4032' }}>
                    <GraduationCap size={13} />
                    {deptLabel} ({deptCode})
                  </span>
                </div>
              </div>

              <div style={{ textAlign: 'right' }}>
                <div
                  style={{
                    padding: '8px 16px',
                    borderRadius: '20px',
                    fontWeight: 700,
                    fontSize: '12px',
                    background: overallVal >= 75 ? 'rgba(74, 124, 89, 0.15)' : overallVal >= 55 ? 'rgba(200, 138, 46, 0.15)' : 'rgba(184, 74, 57, 0.15)',
                    color: overallVal >= 75 ? '#4A7C59' : overallVal >= 55 ? '#C88A2E' : '#B84A39',
                    border: `1px solid ${overallVal >= 75 ? '#4A7C59' : overallVal >= 55 ? '#C88A2E' : '#B84A39'}`,
                    fontFamily: 'var(--font-mono)',
                    letterSpacing: '0.04em',
                    display: 'inline-block',
                  }}
                >
                  {report?.campus_verdict ? `VERDICT: ${report.campus_verdict.toUpperCase()}` : (report?.readiness_band ? `BAND: ${report.readiness_band.toUpperCase()}` : (overallVal >= 75 ? '🟢 PLACEMENT READY' : overallVal >= 55 ? '🟡 PRACTICE NEEDED' : '🔴 TRAINING REQUIRED'))} (FPS {fpsScore.toFixed(1)}/10)
                </div>
                <div style={{ fontSize: '10px', color: '#927E70', marginTop: '4px', fontFamily: 'var(--font-mono)' }}>
                  {isNonCodingDept ? 'Discipline Curve: 60% Tech + 40% HR' : 'Discipline Curve: 40% Tech + 35% Code + 25% HR'}
                </div>
              </div>
            </div>

            {/* Scores Bar */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))', gap: '12px', marginBottom: '20px' }}>
              <div style={{ background: 'rgba(245, 238, 229, 0.75)', padding: '14px', borderRadius: '16px', border: '1px solid rgba(220, 203, 184, 0.6)', textAlign: 'center' }}>
                <div style={{ fontSize: '11px', color: '#6F5B4F', textTransform: 'uppercase', fontFamily: 'var(--font-mono)' }}>Composite FPS</div>
                <div style={{ fontSize: '22px', fontWeight: 800, color: '#241812', marginTop: '4px' }}>{fpsScore.toFixed(1)} <span style={{ fontSize: '12px', color: '#927E70' }}>/10</span></div>
              </div>
              <div style={{ background: 'rgba(245, 238, 229, 0.75)', padding: '14px', borderRadius: '16px', border: '1px solid rgba(220, 203, 184, 0.6)', textAlign: 'center' }}>
                <div style={{ fontSize: '11px', color: '#6F5B4F', textTransform: 'uppercase', fontFamily: 'var(--font-mono)' }}>Technical Depth</div>
                <div style={{ fontSize: '22px', fontWeight: 800, color: '#5A4032', marginTop: '4px' }}>{formatScoreStr(report?.technical_score)}</div>
              </div>
              <div style={{ background: 'rgba(245, 238, 229, 0.75)', padding: '14px', borderRadius: '16px', border: '1px solid rgba(220, 203, 184, 0.6)', textAlign: 'center' }}>
                <div style={{ fontSize: '11px', color: '#6F5B4F', textTransform: 'uppercase', fontFamily: 'var(--font-mono)' }}>Coding Round</div>
                <div style={{ fontSize: '22px', fontWeight: 800, color: '#4A7C59', marginTop: '4px' }}>
                  {hasCoding ? formatScoreStr(report?.coding_score) : isNonCodingDept ? <span style={{ fontSize: '12px', color: '#795548', fontWeight: 700 }}>Gated (Core)</span> : formatScoreStr(report?.coding_score)}
                </div>
              </div>
              <div style={{ background: 'rgba(245, 238, 229, 0.75)', padding: '14px', borderRadius: '16px', border: '1px solid rgba(220, 203, 184, 0.6)', textAlign: 'center' }}>
                <div style={{ fontSize: '11px', color: '#6F5B4F', textTransform: 'uppercase', fontFamily: 'var(--font-mono)' }}>HR & Behavioral</div>
                <div style={{ fontSize: '22px', fontWeight: 800, color: '#795548', marginTop: '4px' }}>{formatScoreStr(report?.hr_score)}</div>
              </div>
            </div>

            {/* Performance Summary */}
            {report?.performance_summary && (
              <div style={{ marginBottom: '20px', background: 'rgba(245, 238, 229, 0.75)', padding: '16px 20px', borderRadius: '16px', border: '1px solid rgba(220, 203, 184, 0.6)' }}>
                <div style={{ fontWeight: 700, fontSize: '14px', marginBottom: '6px', color: '#241812', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Sparkles size={16} style={{ color: '#5A4032' }} />
                  <span>Audit Executive Summary</span>
                </div>
                <div style={{ fontSize: '13px', color: '#241812', lineHeight: 1.6 }}>
                  {report.performance_summary}
                </div>
              </div>
            )}

            {/* Round-by-Round Performance Review */}
            <div style={{ marginBottom: '20px', background: 'rgba(245, 238, 229, 0.75)', padding: '20px', borderRadius: '18px', border: '1px solid rgba(220, 203, 184, 0.6)' }}>
              <div style={{ fontWeight: 700, fontSize: '14px', marginBottom: '14px', color: '#241610', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <BarChart3 size={17} />
                <span>Discipline-Calibrated Round Breakdown</span>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <div style={{ background: 'rgba(251, 248, 243, 0.8)', padding: '12px 16px', borderRadius: '12px', borderLeft: '4px solid #5A4032', border: '1px solid rgba(220, 203, 184, 0.5)', borderLeftWidth: '4px' }}>
                  <div style={{ fontSize: '11px', fontWeight: 700, color: '#5A4032', textTransform: 'uppercase', marginBottom: '4px', fontFamily: 'var(--font-mono)' }}>👤 Self-Intro & Background Explanation</div>
                  <div style={{ fontSize: '13px', color: '#241812', lineHeight: 1.5 }}>
                    {report?.intro_performance || 'Candidate presented their self-introduction and academic engineering background.'}
                  </div>
                </div>

                <div style={{ background: 'rgba(251, 248, 243, 0.8)', padding: '12px 16px', borderRadius: '12px', borderLeft: '4px solid #795548', border: '1px solid rgba(220, 203, 184, 0.5)', borderLeftWidth: '4px' }}>
                  <div style={{ fontSize: '11px', fontWeight: 700, color: '#795548', textTransform: 'uppercase', marginBottom: '4px', fontFamily: 'var(--font-mono)' }}>⚡ {deptCode} Technical Fundamentals & Project Defense</div>
                  <div style={{ fontSize: '13px', color: '#241812', lineHeight: 1.5 }}>
                    {report?.technical_performance || `Evaluated candidate technical depth across ${deptLabel} project concepts and fundamentals.`}
                  </div>
                </div>

                <div style={{ background: 'rgba(251, 248, 243, 0.8)', padding: '12px 16px', borderRadius: '12px', borderLeft: '4px solid #4A7C59', border: '1px solid rgba(220, 203, 184, 0.5)', borderLeftWidth: '4px' }}>
                  <div style={{ fontSize: '11px', fontWeight: 700, color: '#4A7C59', textTransform: 'uppercase', marginBottom: '4px', fontFamily: 'var(--font-mono)' }}>
                    {isNonCodingDept ? '⚙️ Core Engineering Practical Problem Solving' : '🧩 Coding Challenge — Logic & Implementation'}
                  </div>
                  <div style={{ fontSize: '13px', color: '#241812', lineHeight: 1.5 }}>
                    {report?.coding_performance || (isNonCodingDept ? `Non-coding engineering discipline (${deptCode}). Assessed through core domain reasoning.` : 'Analyzed candidate logical problem-solving approach and code implementation.')}
                  </div>
                </div>

                <div style={{ background: 'rgba(251, 248, 243, 0.8)', padding: '12px 16px', borderRadius: '12px', borderLeft: '4px solid #C88A2E', border: '1px solid rgba(220, 203, 184, 0.5)', borderLeftWidth: '4px' }}>
                  <div style={{ fontSize: '11px', fontWeight: 700, color: '#C88A2E', textTransform: 'uppercase', marginBottom: '4px', fontFamily: 'var(--font-mono)' }}>🤝 HR & Behavioral Round Performance</div>
                  <div style={{ fontSize: '13px', color: '#241812', lineHeight: 1.5 }}>
                    {report?.hr_performance || 'Evaluated candidate behavioral responses, soft skills, learning curiosity, and engineering attitude.'}
                  </div>
                </div>
              </div>
            </div>

            {/* 4-Week Tailored Discipline Study Roadmap */}
            {roadmapItems.length > 0 && (
              <div style={{ marginBottom: '20px', background: 'rgba(245, 238, 229, 0.75)', padding: '20px', borderRadius: '18px', border: '1px solid rgba(220, 203, 184, 0.6)' }}>
                <div style={{ fontWeight: 700, fontSize: '14px', marginBottom: '12px', color: '#241610', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <BookOpen size={17} style={{ color: '#5A4032' }} />
                  <span>Personalized 4-Week {deptLabel} Study Roadmap</span>
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '10px' }}>
                  {roadmapItems.map((item, idx) => (
                    <div
                      key={idx}
                      style={{
                        background: 'rgba(251, 248, 243, 0.85)',
                        padding: '12px 16px',
                        borderRadius: '12px',
                        border: '1px solid rgba(220, 203, 184, 0.5)',
                        display: 'flex',
                        alignItems: 'flex-start',
                        gap: '12px',
                      }}
                    >
                      <div
                        style={{
                          background: '#5A4032',
                          color: '#FBF8F3',
                          fontSize: '11px',
                          fontWeight: 700,
                          padding: '3px 8px',
                          borderRadius: '8px',
                          fontFamily: 'var(--font-mono)',
                          whiteSpace: 'nowrap',
                          marginTop: '2px',
                        }}
                      >
                        {item.startsWith('Week ') ? item.split(':')[0] : `Week ${idx + 1}`}
                      </div>
                      <div style={{ fontSize: '13px', color: '#241812', lineHeight: 1.5 }}>
                        {item.includes(':') && item.startsWith('Week ') ? item.substring(item.indexOf(':') + 1).trim() : item}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Strengths & Improvements */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginBottom: '24px' }}>
              {report?.strengths && report.strengths.length > 0 && (
                <div style={{ background: 'rgba(245, 238, 229, 0.75)', padding: '16px', borderRadius: '16px', border: '1px solid rgba(220, 203, 184, 0.6)' }}>
                  <div style={{ fontWeight: 700, fontSize: '13px', color: '#4A7C59', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <CheckCircle2 size={15} />
                    <span>Demonstrated Strengths</span>
                  </div>
                  <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '12px', color: '#241812', lineHeight: 1.5 }}>
                    {report.strengths.map((s, i) => <li key={i} style={{ marginBottom: '4px' }}>{s}</li>)}
                  </ul>
                </div>
              )}
              {report?.areas_for_improvement && report.areas_for_improvement.length > 0 && (
                <div style={{ background: 'rgba(245, 238, 229, 0.75)', padding: '16px', borderRadius: '16px', border: '1px solid rgba(220, 203, 184, 0.6)' }}>
                  <div style={{ fontWeight: 700, fontSize: '13px', color: '#B84A39', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <AlertCircle size={15} />
                    <span>Areas for Improvement</span>
                  </div>
                  <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '12px', color: '#241812', lineHeight: 1.5 }}>
                    {report.areas_for_improvement.map((imp, i) => <li key={i} style={{ marginBottom: '4px' }}>{imp}</li>)}
                  </ul>
                </div>
              )}
            </div>

            {/* Action Buttons */}
            <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
              <button
                className="primary-btn"
                style={{
                  flex: 1,
                  minWidth: '220px',
                  padding: '12px 20px',
                  background: '#241610',
                  color: '#FBF8F3',
                  border: 'none',
                  borderRadius: '14px',
                  fontSize: '14px',
                  fontWeight: 700,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '8px',
                  cursor: 'pointer',
                  boxShadow: '0 4px 16px rgba(36, 22, 16, 0.2)',
                }}
                onClick={handleDownloadPDF}
              >
                <FileDown size={17} />
                <span>Download Official PDF Audit Report</span>
              </button>
              <button
                className="secondary-btn"
                style={{
                  flex: 1,
                  minWidth: '220px',
                  padding: '12px 20px',
                  background: 'rgba(245, 238, 229, 0.8)',
                  color: '#241610',
                  border: '1px solid rgba(220, 203, 184, 0.7)',
                  borderRadius: '14px',
                  fontSize: '14px',
                  fontWeight: 600,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '8px',
                  cursor: 'pointer',
                }}
                onClick={onRestart}
              >
                <RotateCcw size={17} />
                <span>Start New Interview Session</span>
              </button>
            </div>

          </div>
        )}
      </div>
    </div>
  );
}
