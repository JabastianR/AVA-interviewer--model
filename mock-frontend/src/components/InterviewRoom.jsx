import { useState, useEffect } from 'react';
import { useInterview } from '../hooks/useInterview.js';
import SessionBar from './SessionBar.jsx';
import CandidatePane from './CandidatePane.jsx';
import LiveAvatarPane from './LiveAvatarPane.jsx';
import CodeEditorPane from './CodeEditorPane.jsx';
import CodingQuestionPane from './CodingQuestionPane.jsx';
import AghJarvisHud from './AghJarvisHud.jsx';
import EndOverlay from './EndOverlay.jsx';
import ControlBar from './ControlBar.jsx';
import AvaAvatarDock from './AvaAvatarDock.jsx';
import './agh-jarvis.css';

export default function InterviewRoom({ sessionConfig, onEnd }) {
  const { name, role } = sessionConfig;

  const [micEnabled, setMicEnabled] = useState(true);
  const [captionsEnabled, setCaptionsEnabled] = useState(true);
  const [viewMode, setViewMode] = useState('jarvis'); // 'jarvis' | 'studio' | 'code'

  const {
    sessionId,
    phase,
    phaseIndex,
    agentState,
    caption,
    userTranscript,
    currentQuestion,
    codeChallenge,
    liveCaption,
    canAdvance,
    elapsed,
    phases,
    department,
    departmentLabel,
    codingEnabled,
    codingLanguage,
    codingStarterCode,
    codingSampleTests,
    codingChallengeData,
    start,
    advance,
    runCode,
    submitCode,
    requestHint,
    sendProctorEvent,
    isCodeRunning,
    isTestRunning,
    isSubmitting,
    codeResult,
    proctorViolations,
    proctorWarningMessage,
    pacingMode,
    slotIndex,
    skipSlot,
    endInterview,
    audioElement,
    graphArchetype,
    graphNode,
    graphDepthLevel,
    candidateProfile,
  } = useInterview({ sessionConfig, onEnd });

  // Kick off initial request when component mounts
  useEffect(() => {
    start();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // Auto-switch to code mode when entering CODING phase if desired
  useEffect(() => {
    if (phase === 'CODING' && codingEnabled !== false) {
      setViewMode('code');
    }
  }, [phase, codingEnabled]);

  // If completed, render the EndOverlay with placement audit report
  if (phase === 'COMPLETED') {
    return (
      <>
        <EndOverlay
          sessionConfig={{ ...sessionConfig, sessionId, department, departmentLabel, codingEnabled }}
          onRestart={onEnd}
        />
        {/* same position + key as below, so Ava's video session survives the switch and can finish the closing line */}
        <AvaAvatarDock key="ava-dock" completed />
      </>
    );
  }

  const isCoding = (phase === 'CODING' || viewMode === 'code') && codingEnabled !== false;

  // Question text to show in the persistent question card
  const questionForCard = isCoding
    ? (currentQuestion?.split('\n---\n')[0] || currentQuestion)
    : currentQuestion;

  return (
    <>
    <div
      className="app-shell agh-interview-app"
      style={{
        background: 'radial-gradient(circle at 50% 25%, #FBF8F3 0%, #F5EEE5 60%, #E9DED0 100%)',
        color: '#241812',
        display: 'flex',
        flexDirection: 'column',
        height: '100vh',
        overflow: 'hidden',
      }}
    >
      {/* ── Top Sci-Fi HUD Session Bar ──────────────────────────── */}
      <SessionBar
        phases={phases}
        phaseIndex={phaseIndex}
        elapsed={elapsed}
        role={role}
        department={department}
        departmentLabel={departmentLabel}
        pacingMode={pacingMode}
        slotIndex={slotIndex}
        viewMode={viewMode}
        onToggleViewMode={() => setViewMode((v) => (v === 'jarvis' ? 'studio' : 'jarvis'))}
      />

      {/* ── Proctor Warning Banner ───────────────────────────────── */}
      {proctorWarningMessage && (
        <div
          style={{
            margin: '8px 24px 0',
            padding: '8px 16px',
            background: 'rgba(184, 74, 57, 0.92)',
            color: '#FBF8F3',
            borderRadius: '10px',
            fontSize: '12px',
            fontFamily: 'var(--font-mono)',
            fontWeight: 600,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            boxShadow: '0 4px 14px rgba(184, 74, 57, 0.3)',
          }}
        >
          <span>⚠️ {proctorWarningMessage} (Violation count: {proctorViolations})</span>
          <span style={{ fontSize: '10px', opacity: 0.85 }}>Integrity Telemetry Active</span>
        </div>
      )}

      {/* ── Persistent Question Prompt Card (Only in Studio or Code view) ── */}
      {viewMode !== 'jarvis' && questionForCard && (
        <div
          className="question-card"
          style={{
            margin: '10px 24px 0',
            padding: '12px 20px',
            background: 'rgba(245, 238, 229, 0.90)',
            backdropFilter: 'blur(20px)',
            WebkitBackdropFilter: 'blur(20px)',
            border: '1px solid rgba(220, 203, 184, 0.75)',
            borderRadius: '14px',
            color: '#241812',
            boxShadow: '0 10px 30px rgba(36, 22, 16, 0.08), inset 0 1px 1px rgba(255, 255, 255, 0.75)',
            display: 'flex',
            flexDirection: 'column',
            gap: '4px',
          }}
          aria-live="polite"
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '12px' }}>
            <span
              style={{
                fontSize: '11px',
                fontWeight: 800,
                letterSpacing: '0.08em',
                textTransform: 'uppercase',
                color: '#5A4032',
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                fontFamily: 'var(--font-mono)',
              }}
            >
              <span style={{ width: '6px', height: '6px', borderRadius: '50%', background: '#C88A2E' }} />
              {isCoding ? '🧩 Coding Challenge Prompt' : `💬 AGH asks — Slot ${Math.min(slotIndex, 16)} / 16`}
            </span>
          </div>
          <div style={{ fontSize: '14px', fontWeight: 600, lineHeight: 1.45, color: '#241812' }}>
            {questionForCard}
          </div>
        </div>
      )}

      {/* ── Main Stage ─────────────────────────────────────────── */}
      <main className="stage" style={{ flex: 1, padding: viewMode === 'jarvis' ? '0' : '14px 24px', overflow: 'hidden' }}>
        {viewMode === 'jarvis' ? (
          /* ── Flagship AGH JARVIS 3D Holographic HUD ─────────── */
          <AghJarvisHud
            sessionConfig={sessionConfig}
            agentState={agentState}
            caption={caption}
            currentQuestion={currentQuestion}
            userTranscript={userTranscript}
            liveCaption={liveCaption}
            slotIndex={slotIndex}
            phase={phase}
            elapsed={elapsed}
            pacingMode={pacingMode}
            onOpenCodeEditor={() => setViewMode('code')}
            onSkipSlot={() => skipSlot()}
            onEnd={endInterview}
            codingEnabled={codingEnabled}
            codeResult={codeResult}
            graphArchetype={graphArchetype}
            graphNode={graphNode}
            graphDepthLevel={graphDepthLevel}
            candidateProfile={candidateProfile}
          />
        ) : isCoding ? (
          /* ── Code Compiler / Coding Challenge Stage ──────────── */
          <div style={{ display: 'flex', width: '100%', height: '100%', gap: '16px' }}>
            <div style={{ flex: '0 0 42%' }}>
              <CodingQuestionPane
                challenge={codeChallenge}
                challengeData={codingChallengeData}
                sampleTests={codingSampleTests}
                onRequestHint={() => requestHint()}
                isRequestingHint={agentState === 'evaluating'}
                isMuted={!micEnabled}
                userTranscript={userTranscript}
                captionsEnabled={captionsEnabled}
                codingEnabled={codingEnabled}
              />
            </div>
            <div style={{ flex: 1 }}>
              <CodeEditorPane
                onRun={runCode}
                onSubmit={submitCode}
                onProctorEvent={sendProctorEvent}
                isRunning={isCodeRunning}
                isTestRunning={isTestRunning}
                isSubmitting={isSubmitting}
                codeResult={codeResult}
                initialStarterCode={codingStarterCode}
                defaultLanguage={codingLanguage}
              />
            </div>
          </div>
        ) : (
          /* ── Studio Split View (Candidate + AGH 3D Arc Reactor) ─ */
          <div style={{ display: 'flex', width: '100%', height: '100%', gap: '16px' }}>
            <div style={{ flex: 1 }}>
              <CandidatePane
                isMuted={!micEnabled}
                userTranscript={userTranscript}
                captionsEnabled={captionsEnabled}
              />
            </div>
            <div style={{ flex: 1 }}>
              <LiveAvatarPane
                agentState={agentState}
                caption={caption}
                audioElement={audioElement}
              />
            </div>
          </div>
        )}
      </main>

      {/* ── Bottom HUD Control Bar ──────────────────────────────── */}
      <ControlBar
        micEnabled={micEnabled}
        onToggleMic={() => setMicEnabled((v) => !v)}
        captionsEnabled={captionsEnabled}
        onToggleCaptions={() => setCaptionsEnabled((v) => !v)}
        canAdvance={canAdvance}
        onAdvance={() => advance()}
        onSkipSlot={() => skipSlot()}
        onEnd={endInterview}
        liveCaption={liveCaption}
      />
    </div>
    <AvaAvatarDock key="ava-dock" />
    </>
  );
}
