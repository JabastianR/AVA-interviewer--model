import { useMemo, useState, useEffect } from 'react';
import CandidatePane from './CandidatePane.jsx';
import { Code2, Lightbulb, Clock, CheckCircle, AlertCircle, HelpCircle } from 'lucide-react';

export default function CodingQuestionPane({
  challenge,
  challengeData,
  sampleTests = [],
  onRequestHint,
  isRequestingHint = false,
  isMuted,
  userTranscript = '',
  captionsEnabled = true,
  codingEnabled = true,
  timeRemainingSec = 900, // 15 min default
}) {
  const [timeLeft, setTimeLeft] = useState(timeRemainingSec);
  const [hintRequestedCount, setHintRequestedCount] = useState(0);

  // 15-minute coding countdown timer
  useEffect(() => {
    const timer = setInterval(() => {
      setTimeLeft((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  const formatTimer = (seconds) => {
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    return `${m}:${s < 10 ? '0' : ''}${s}`;
  };

  if (codingEnabled === false) {
    return null;
  }

  // Parse structured data or fallback to parsing string
  const problemDetails = useMemo(() => {
    if (challengeData && challengeData.title) {
      return {
        title: challengeData.title,
        description: challengeData.description || '',
        constraints: challengeData.constraints || [],
        samples: challengeData.sample_tests || sampleTests || [],
      };
    }

    if (!challenge) {
      return {
        title: 'Live Coding Assessment',
        description: 'Generating your coding problem based on department alignment…',
        constraints: [],
        samples: sampleTests || [],
      };
    }

    let rawText = challenge;
    let title = 'Coding Challenge';
    let body = rawText;

    if (rawText.includes('---')) {
      const segments = rawText.split(/---+/);
      for (const seg of segments) {
        const trimmed = seg.trim();
        if (trimmed.toUpperCase().includes('TITLE:')) {
          title = trimmed.replace(/TITLE:/i, '').replace(/[*#]/g, '').trim();
        } else if (trimmed.toUpperCase().includes('PROBLEM:')) {
          body = trimmed.replace(/PROBLEM:/i, '').trim();
        } else if (segments.length >= 2 && !trimmed.toUpperCase().includes('TITLE:') && trimmed.length > 40) {
          body = trimmed;
        }
      }
    } else if (rawText.toUpperCase().includes('TITLE:')) {
      const match = rawText.match(/TITLE:\s*(.+)/i);
      if (match) title = match[1].replace(/[*#]/g, '').trim();
      if (rawText.toUpperCase().includes('PROBLEM:')) {
        body = rawText.split(/PROBLEM:/i)[1].trim();
      }
    }

    const cleanedTitle = title.replace(/[*#]/g, '').trim() || 'Coding Challenge';
    const cleanedBody = body.replace(/^#+\s*/gm, '').replace(/\*{2,3}/g, '').trim();

    return {
      title: cleanedTitle,
      description: cleanedBody,
      constraints: [],
      samples: sampleTests || [],
    };
  }, [challenge, challengeData, sampleTests]);

  const handleAskHint = () => {
    if (onRequestHint && !isRequestingHint) {
      setHintRequestedCount((c) => c + 1);
      onRequestHint();
    }
  };

  return (
    <section
      className="pane pane-coding-question"
      style={{
        background: 'rgba(251, 248, 243, 0.94)',
        backdropFilter: 'blur(16px)',
        WebkitBackdropFilter: 'blur(16px)',
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        overflow: 'hidden',
        borderRight: '1px solid rgba(220, 203, 184, 0.6)',
        borderRadius: '20px',
      }}
    >
      {/* ── Header Badge & Round Timer ──────────────────────── */}
      <div
        style={{
          padding: '12px 20px',
          background: 'rgba(36, 22, 16, 0.95)',
          backdropFilter: 'blur(12px)',
          borderBottom: '1px solid rgba(90, 64, 50, 0.4)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Code2 size={18} style={{ color: '#DCCBB8' }} />
          <span
            style={{
              fontSize: '13px',
              fontWeight: 700,
              letterSpacing: '0.05em',
              textTransform: 'uppercase',
              color: '#FBF8F3',
              fontFamily: 'var(--font-mono)',
            }}
          >
            Technical Problem
          </span>
        </div>

        {/* Live Coding Countdown Clock */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: timeLeft < 180 ? 'rgba(184, 74, 57, 0.3)' : 'rgba(52, 32, 25, 0.8)',
              color: timeLeft < 180 ? '#F08080' : '#DCCBB8',
              border: '1px solid rgba(90, 64, 50, 0.4)',
              padding: '4px 10px',
              borderRadius: '12px',
              fontSize: '11px',
              fontWeight: 700,
              fontFamily: 'var(--font-mono)',
            }}
          >
            <Clock size={12} />
            <span>{formatTimer(timeLeft)}</span>
          </div>

          <span
            style={{
              fontSize: '11px',
              background: 'rgba(74, 124, 89, 0.3)',
              color: '#8FD9A8',
              border: '1px solid rgba(74, 124, 89, 0.5)',
              padding: '3px 8px',
              borderRadius: '10px',
              fontWeight: 600,
              fontFamily: 'var(--font-mono)',
            }}
          >
            Live Slot 9
          </span>
        </div>
      </div>

      {/* ── Problem Statement Content ────────────────────────── */}
      <div
        style={{
          flex: 1,
          padding: '20px',
          overflowY: 'auto',
          color: '#241812',
          fontSize: '13px',
          lineHeight: 1.6,
          fontFamily: 'var(--font-body)',
          display: 'flex',
          flexDirection: 'column',
          gap: '14px',
        }}
      >
        {/* Title */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
          <h2
            style={{
              fontSize: '18px',
              fontWeight: 800,
              color: '#241610',
              margin: 0,
              fontFamily: 'var(--font-display)',
              letterSpacing: '-0.01em',
            }}
          >
            {problemDetails.title}
          </h2>
        </div>

        {/* Problem Description Card */}
        <div
          style={{
            background: 'rgba(245, 238, 229, 0.85)',
            backdropFilter: 'blur(12px)',
            padding: '16px',
            borderRadius: '14px',
            border: '1px solid rgba(220, 203, 184, 0.8)',
            whiteSpace: 'pre-wrap',
            fontFamily: 'var(--font-body)',
            color: '#241812',
            boxShadow: '0 2px 10px rgba(36, 22, 16, 0.04)',
          }}
        >
          {problemDetails.description}
        </div>

        {/* Constraints */}
        {problemDetails.constraints && problemDetails.constraints.length > 0 && (
          <div
            style={{
              background: 'rgba(238, 230, 220, 0.7)',
              padding: '12px 16px',
              borderRadius: '12px',
              border: '1px solid rgba(220, 203, 184, 0.7)',
            }}
          >
            <div style={{ fontSize: '11px', fontWeight: 700, color: '#5A4032', textTransform: 'uppercase', marginBottom: '6px', fontFamily: 'var(--font-mono)' }}>
              Constraints:
            </div>
            <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '12px', color: '#3A271D' }}>
              {problemDetails.constraints.map((c, i) => (
                <li key={i}>{c}</li>
              ))}
            </ul>
          </div>
        )}

        {/* Sample Test Cases List */}
        {problemDetails.samples && problemDetails.samples.length > 0 && (
          <div>
            <div
              style={{
                fontSize: '11px',
                fontWeight: 700,
                color: '#5A4032',
                textTransform: 'uppercase',
                marginBottom: '8px',
                fontFamily: 'var(--font-mono)',
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
              }}
            >
              <CheckCircle size={13} style={{ color: '#4A7C59' }} />
              <span>Sample Test Cases:</span>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {problemDetails.samples.map((test, index) => (
                <div
                  key={index}
                  style={{
                    background: 'rgba(245, 238, 229, 0.9)',
                    border: '1px solid rgba(220, 203, 184, 0.8)',
                    borderRadius: '10px',
                    padding: '10px 14px',
                    fontSize: '11px',
                    fontFamily: 'var(--font-mono)',
                  }}
                >
                  <div style={{ color: '#5A4032', fontWeight: 700, marginBottom: '4px' }}>
                    Example {index + 1}:
                  </div>
                  {test.input !== undefined && (
                    <div style={{ color: '#241812', marginBottom: '2px' }}>
                      <span style={{ color: '#8A7263' }}>Input: </span>
                      <code style={{ background: 'rgba(36, 22, 16, 0.08)', padding: '2px 5px', borderRadius: '4px' }}>
                        {test.input}
                      </code>
                    </div>
                  )}
                  {test.output !== undefined && (
                    <div style={{ color: '#241812', marginBottom: test.explanation ? '4px' : '0' }}>
                      <span style={{ color: '#8A7263' }}>Output: </span>
                      <code style={{ background: 'rgba(74, 124, 89, 0.15)', color: '#245C33', padding: '2px 5px', borderRadius: '4px', fontWeight: 700 }}>
                        {test.output}
                      </code>
                    </div>
                  )}
                  {test.explanation && (
                    <div style={{ color: '#5A4032', fontSize: '11px', fontStyle: 'italic', marginTop: '4px' }}>
                      Explanation: {test.explanation}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* ── On-Demand Hint Button ── */}
        <div
          style={{
            marginTop: 'auto',
            padding: '12px 14px',
            background: 'rgba(200, 138, 46, 0.08)',
            border: '1px dashed rgba(200, 138, 46, 0.4)',
            borderRadius: '12px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '12px',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Lightbulb size={18} style={{ color: '#C88A2E', flexShrink: 0 }} />
            <div style={{ fontSize: '11px', color: '#5A4032' }}>
              <strong>Stuck on edge cases or logic?</strong>
              <div style={{ color: '#8A7263' }}>Ask AGH for a hint without score penalty.</div>
            </div>
          </div>

          <button
            onClick={handleAskHint}
            disabled={isRequestingHint}
            style={{
              padding: '6px 14px',
              background: isRequestingHint ? '#DCCBB8' : '#C88A2E',
              color: '#FBF8F3',
              border: 'none',
              borderRadius: '8px',
              fontSize: '11px',
              fontWeight: 700,
              cursor: isRequestingHint ? 'not-allowed' : 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              whiteSpace: 'nowrap',
              boxShadow: '0 2px 8px rgba(200, 138, 46, 0.25)',
            }}
          >
            <HelpCircle size={13} />
            <span>{isRequestingHint ? 'AGH Thinking…' : `Ask AGH Hint ${hintRequestedCount > 0 ? `(${hintRequestedCount})` : ''}`}</span>
          </button>
        </div>
      </div>

      {/* ── Candidate Webcam Stream Mini-Pane ───────────────── */}
      <div style={{ height: '145px', borderTop: '1px solid rgba(220, 203, 184, 0.6)', position: 'relative' }}>
        <CandidatePane isMuted={isMuted} userTranscript={userTranscript} captionsEnabled={captionsEnabled} />
      </div>
    </section>
  );
}
