import Agh3DCore from './Agh3DCore.jsx';
import { Bot, Sparkles } from 'lucide-react';
import './agh-jarvis.css';

export default function LiveAvatarPane({ agentState = 'idle', caption = '', audioElement = null }) {
  const isSpeaking = agentState === 'speaking' || agentState === 'responding';
  const isListening = agentState === 'listening' || agentState === 'input';
  const isEvaluating = agentState === 'evaluating' || agentState === 'thinking';

  const themeColor = isSpeaking ? '#C85A48' : isListening ? '#D4973B' : isEvaluating ? '#C88A2E' : '#C88A2E';

  return (
    <section
      className="pane pane-ai executive-studio-pane agh-avatar-pane"
      aria-label="AGH AI Interviewer Suite"
      style={{
        position: 'relative',
        width: '100%',
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        background: 'radial-gradient(circle at 50% 30%, #FBF8F3 0%, #F5EEE5 60%, #E9DED0 100%)',
        borderRadius: '20px',
        overflow: 'hidden',
        border: `1.5px solid rgba(220, 203, 184, 0.8)`,
        boxShadow: `0 12px 35px rgba(36, 22, 16, 0.08), inset 0 1px 1px rgba(255, 255, 255, 0.8)`,
        transition: 'border-color 0.8s ease, box-shadow 0.8s ease',
      }}
    >
      {/* HUD Subtle Corner Accents in Muted Brown */}
      <span style={{ position: 'absolute', top: 12, left: 16, fontFamily: 'var(--font-mono)', fontSize: '10px', color: '#5A4032', opacity: 0.75, fontWeight: 700 }}>
        AGH // 3D NEURAL CORE v2.5
      </span>
      <span style={{ position: 'absolute', top: 12, right: 16, fontFamily: 'var(--font-mono)', fontSize: '10px', color: themeColor, opacity: 0.85, fontWeight: 700 }}>
        {isSpeaking ? 'STATUS: VOCALIZING' : isListening ? 'STATUS: LISTENING' : 'STATUS: ONLINE'}
      </span>

      {/* 3D Spinning AGH Arc Reactor Core */}
      <div style={{ transform: 'scale(0.92)' }}>
        <Agh3DCore agentState={agentState} size={390} />
      </div>

      {/* Floating Caption Glass Box in Warm Cream Glass */}
      {caption && (
        <div
          className="agh-caption-bubble"
          aria-live="polite"
          style={{
            position: 'absolute',
            bottom: '20px',
            left: '20px',
            right: '20px',
            zIndex: 20,
            background: 'rgba(245, 238, 229, 0.94)',
            backdropFilter: 'blur(20px)',
            WebkitBackdropFilter: 'blur(20px)',
            border: `1.5px solid ${themeColor}`,
            borderRadius: '16px',
            padding: '14px 20px',
            boxShadow: `0 10px 30px rgba(36, 22, 16, 0.12), inset 0 1px 1px rgba(255, 255, 255, 0.75)`,
            transition: 'all 0.5s ease',
          }}
        >
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              fontSize: '11px',
              fontWeight: 800,
              letterSpacing: '0.06em',
              textTransform: 'uppercase',
              color: themeColor,
              marginBottom: '4px',
              fontFamily: 'var(--font-mono, monospace)',
            }}
          >
            <Bot size={13} />
            <span>AGH AI</span>
            <span
              style={{
                fontSize: '9px',
                padding: '1px 6px',
                borderRadius: '8px',
                background: isSpeaking ? 'rgba(200, 90, 72, 0.15)' : 'rgba(200, 138, 46, 0.12)',
                color: themeColor,
                border: `1px solid ${themeColor}`,
              }}
            >
              {isSpeaking ? 'SPEAKING' : isListening ? 'LISTENING' : 'ACTIVE'}
            </span>
          </div>
          <p
            style={{
              margin: 0,
              fontSize: '13.5px',
              fontWeight: 500,
              lineHeight: 1.45,
              color: '#241812',
            }}
          >
            {caption}
          </p>
        </div>
      )}
    </section>
  );
}
