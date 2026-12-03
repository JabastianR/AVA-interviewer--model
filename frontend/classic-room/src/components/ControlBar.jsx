import { Mic, MicOff, MessageSquare, SkipForward, CheckCircle, LogOut } from 'lucide-react';

/* ControlBar — executive footer with live caption strip + media control buttons (Premium Coffee Glass Edition) */
export default function ControlBar({
  micEnabled,
  onToggleMic,
  captionsEnabled,
  onToggleCaptions,
  canAdvance,
  onAdvance,
  onSkipSlot,
  onEnd,
  liveCaption,
}) {
  return (
    <footer
      className="caption-bar"
      style={{
        display: 'flex',
        flexDirection: 'column',
        gap: '8px',
        padding: '8px 20px 10px',
        background: 'rgba(36, 22, 16, 0.94)',
        backdropFilter: 'blur(20px)',
        WebkitBackdropFilter: 'blur(20px)',
        borderTop: '1px solid rgba(90, 64, 50, 0.4)',
        flexShrink: 0,
        zIndex: 50,
      }}
    >
      {/* Live caption strip */}
      <div
        className={`live-caption ${!captionsEnabled ? 'hidden-captions' : ''}`}
        aria-live="polite"
        style={{
          display: captionsEnabled ? 'flex' : 'none',
          alignItems: 'center',
          gap: '8px',
          padding: '6px 14px',
          background: 'rgba(52, 32, 25, 0.85)',
          backdropFilter: 'blur(12px)',
          borderRadius: '10px',
          border: '1px solid rgba(90, 64, 50, 0.4)',
          fontSize: '12px',
          color: '#FBF8F3',
          lineHeight: 1.35,
        }}
      >
        <MessageSquare size={14} style={{ color: '#DCCBB8', flexShrink: 0 }} />
        <div style={{ flex: 1 }}>
          {liveCaption.startsWith('AGH:') || liveCaption.startsWith('Gwen:') || liveCaption.startsWith('AI:') ? (
            <>
              <strong style={{ color: '#E0A96D', fontFamily: 'var(--font-mono)' }}>AGH: </strong>
              <span style={{ color: '#FBF8F3' }}>{liveCaption.replace(/^(AGH:|Gwen:|AI:)\s*/, '')}</span>
            </>
          ) : liveCaption.startsWith('You:') ? (
            <>
              <strong style={{ color: '#00FFAA', fontFamily: 'var(--font-mono)' }}>You: </strong>
              <span style={{ color: '#FFFFFF', fontStyle: 'italic' }}>{liveCaption.replace(/^You:\s*/, '')}</span>
            </>
          ) : liveCaption.startsWith('Listening') ? (
            <span style={{ color: '#00FFAA', fontWeight: 600, fontFamily: 'var(--font-mono)' }}>
              {liveCaption}
            </span>
          ) : (
            <span style={{ color: '#BAE6FD' }}>{liveCaption}</span>
          )}
        </div>
      </div>

      {/* Control Buttons Bar */}
      <div
        className="controls"
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          gap: '10px',
          flexWrap: 'wrap',
        }}
      >
        {/* Mic Toggle Button */}
        <button
          id="micBtn"
          className={`ctrl-btn ${!micEnabled ? 'off' : ''}`}
          onClick={onToggleMic}
          aria-pressed={!micEnabled}
          title={micEnabled ? 'Mute microphone' : 'Unmute microphone'}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '7px 14px',
            borderRadius: '10px',
            background: micEnabled ? 'rgba(52, 32, 25, 0.8)' : 'rgba(184, 74, 57, 0.25)',
            border: micEnabled ? '1px solid rgba(90, 64, 50, 0.4)' : '1px solid #B84A39',
            color: micEnabled ? '#FBF8F3' : '#FCA5A5',
            fontSize: '12px',
            fontWeight: 600,
            cursor: 'pointer',
            transition: 'all 0.2s ease',
          }}
        >
          {micEnabled ? <Mic size={14} /> : <MicOff size={14} />}
          <span>{micEnabled ? 'Mute Mic' : 'Unmute Mic'}</span>
        </button>

        {/* Captions Toggle Button */}
        <button
          id="ccBtn"
          className={`ctrl-btn ${!captionsEnabled ? 'off' : ''}`}
          onClick={onToggleCaptions}
          aria-pressed={captionsEnabled}
          title="Toggle captions"
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '7px 14px',
            borderRadius: '10px',
            background: captionsEnabled ? 'rgba(52, 32, 25, 0.8)' : 'rgba(255, 255, 255, 0.05)',
            border: captionsEnabled ? '1px solid rgba(90, 64, 50, 0.4)' : '1px solid rgba(255, 255, 255, 0.1)',
            color: captionsEnabled ? '#DCCBB8' : '#927E70',
            fontSize: '12px',
            fontWeight: 600,
            cursor: 'pointer',
            transition: 'all 0.2s ease',
          }}
        >
          <MessageSquare size={14} />
          <span>Captions</span>
        </button>

        {/* Skip Question Button */}
        <button
          id="skipBtn"
          className="ctrl-btn"
          disabled={!canAdvance}
          onClick={onSkipSlot}
          title="Skip this question"
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '7px 14px',
            borderRadius: '10px',
            background: canAdvance ? 'rgba(52, 32, 25, 0.8)' : 'rgba(255, 255, 255, 0.03)',
            border: '1px solid rgba(90, 64, 50, 0.4)',
            color: canAdvance ? '#FBF8F3' : '#927E70',
            fontSize: '12px',
            fontWeight: 600,
            cursor: canAdvance ? 'pointer' : 'not-allowed',
            transition: 'all 0.2s ease',
          }}
        >
          <SkipForward size={14} />
          <span>Skip Question</span>
        </button>

        {/* Advance / Done Answering Button */}
        <button
          id="advanceBtn"
          className="advance-btn"
          disabled={!canAdvance}
          onClick={onAdvance}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '7px',
            padding: '8px 18px',
            borderRadius: '10px',
            background: canAdvance ? '#4A7C59' : 'rgba(52, 32, 25, 0.8)',
            border: 'none',
            color: canAdvance ? '#FBF8F3' : '#927E70',
            fontSize: '12.5px',
            fontWeight: 700,
            cursor: canAdvance ? 'pointer' : 'not-allowed',
            boxShadow: canAdvance ? '0 4px 16px rgba(74, 124, 89, 0.35)' : 'none',
            transition: 'all 0.2s ease',
          }}
        >
          <CheckCircle size={15} />
          <span>I'm done answering</span>
        </button>

        {/* End Interview Button */}
        <button
          id="endBtn"
          className="ctrl-btn end"
          onClick={onEnd}
          title="End interview"
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '7px 14px',
            borderRadius: '10px',
            background: 'rgba(184, 74, 57, 0.2)',
            border: '1px solid #B84A39',
            color: '#FCA5A5',
            fontSize: '12px',
            fontWeight: 600,
            cursor: 'pointer',
            transition: 'all 0.2s ease',
            marginLeft: 'auto',
          }}
        >
          <LogOut size={14} />
          <span>End Interview</span>
        </button>
      </div>
    </footer>
  );
}
