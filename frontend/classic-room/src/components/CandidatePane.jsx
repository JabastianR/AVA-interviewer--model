import { useRef, useEffect, useState, useCallback } from 'react';
import { User, Radio } from 'lucide-react';

const BAR_COUNT = 16;

export default function CandidatePane({
  isMuted = false,
  isRecording = false,
  userTranscript = '',
  captionsEnabled = true,
}) {
  const videoRef = useRef(null);
  const analyserRef = useRef(null);
  const dataArrayRef = useRef(null);
  const rafRef = useRef(null);

  const [camEnabled, setCamEnabled] = useState(true);
  const [streamReady, setStreamReady] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const streamRef = useRef(null);

  const [bars, setBars] = useState(Array(BAR_COUNT).fill(12));

  /* ---- Setup media ---- */
  const startMedia = useCallback(async (withVideo) => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: withVideo,
        audio: true,
      });
      streamRef.current = stream;

      if (withVideo && videoRef.current) {
        videoRef.current.srcObject = stream;
      }

      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      const ctx = new AudioCtx();
      const source = ctx.createMediaStreamSource(stream);
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 64;
      source.connect(analyser);
      analyserRef.current = analyser;
      dataArrayRef.current = new Uint8Array(analyser.frequencyBinCount);

      setStreamReady(true);
    } catch {
      setStreamReady(false);
    }
  }, []);

  useEffect(() => {
    startMedia(true);
    return () => {
      streamRef.current?.getTracks().forEach(t => t.stop());
      cancelAnimationFrame(rafRef.current);
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  /* ---- Animate level meter ---- */
  useEffect(() => {
    if (!analyserRef.current) return;

    const step = Math.floor(dataArrayRef.current.length / BAR_COUNT);

    function draw() {
      rafRef.current = requestAnimationFrame(draw);
      analyserRef.current.getByteFrequencyData(dataArrayRef.current);

      const next = Array.from({ length: BAR_COUNT }, (_, i) => {
        const v = dataArrayRef.current[i * step] || 0;
        return Math.max(12, Math.min(100, (v / 255) * 110));
      });
      setBars(next);

      const avg = dataArrayRef.current.reduce((a, b) => a + b, 0) / dataArrayRef.current.length;
      setIsSpeaking(avg > 12 && !isMuted);
    }

    draw();
    return () => cancelAnimationFrame(rafRef.current);
  }, [streamReady, isMuted]);

  useEffect(() => {
    streamRef.current?.getAudioTracks().forEach(t => { t.enabled = !isMuted; });
  }, [isMuted]);

  // Real-time live transcript passed from speech engine
  const displayedCaption = (userTranscript || '').trim();

  return (
    <section
      className="pane pane-candidate executive-candidate-pane"
      aria-label="Your video stream"
      style={{
        position: 'relative',
        height: '100%',
        width: '100%',
        background: 'rgba(36, 22, 16, 0.9)',
        backdropFilter: 'blur(16px)',
        WebkitBackdropFilter: 'blur(16px)',
        borderRadius: '20px',
        overflow: 'hidden',
        border: '1px solid rgba(90, 64, 50, 0.4)',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
      }}
    >
      <video
        ref={videoRef}
        autoPlay
        muted
        playsInline
        className="candidate-video-feed"
        style={{
          width: '100%',
          height: '100%',
          objectFit: 'cover',
          display: streamReady && camEnabled ? 'block' : 'none',
        }}
      />

      {(!streamReady || !camEnabled) && (
        <div
          className="executive-camera-off"
          style={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '12px',
          }}
        >
          <div
            className="candidate-avatar-circle"
            style={{
              width: '80px',
              height: '80px',
              borderRadius: '50%',
              background: '#241610',
              border: '2px solid rgba(90, 64, 50, 0.5)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              boxShadow: '0 8px 24px rgba(0, 0, 0, 0.3)',
            }}
          >
            <User size={36} style={{ color: '#DCCBB8' }} />
          </div>
          <span className="camera-off-status" style={{ fontSize: '13px', color: '#DCCBB8', fontWeight: 600, fontFamily: 'var(--font-mono)' }}>
            Camera Offline / Paused
          </span>
        </div>
      )}

      {/* Floating Candidate Glass Badge (Top Left) */}
      <div
        className="candidate-floating-label"
        style={{
          position: 'absolute',
          top: '16px',
          left: '16px',
          zIndex: 10,
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          background: 'rgba(251, 248, 243, 0.92)',
          backdropFilter: 'blur(12px)',
          WebkitBackdropFilter: 'blur(12px)',
          padding: '6px 14px',
          borderRadius: '16px',
          border: '1px solid rgba(220, 203, 184, 0.6)',
          boxShadow: '0 4px 12px rgba(36, 22, 16, 0.1)',
        }}
      >
        <span
          className={`tally ${isSpeaking ? 'on' : ''}`}
          aria-hidden="true"
          style={{
            width: '8px',
            height: '8px',
            borderRadius: '50%',
            background: isSpeaking ? '#4A7C59' : '#6F5B4F',
            transition: 'background 0.2s ease',
          }}
        />
        <span className="candidate-name-title" style={{ fontSize: '12px', fontWeight: 700, color: '#241610' }}>
          Candidate Stream
        </span>
        {isSpeaking && (
          <span
            className="mic-active-pill"
            style={{
              fontSize: '10px',
              fontWeight: 700,
              color: '#4A7C59',
              background: 'rgba(74, 124, 89, 0.15)',
              padding: '2px 8px',
              borderRadius: '10px',
              border: '1px solid rgba(74, 124, 89, 0.3)',
              fontFamily: 'var(--font-mono)',
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
            }}
          >
            <Radio size={11} className="animate-pulse" />
            LIVE (en-IN)
          </span>
        )}
      </div>

      {/* Pipeline A: Real-Time Live Caption Bar (Word-by-word streaming) */}
      {captionsEnabled && (displayedCaption || isSpeaking) && (
        <div
          className="candidate-live-caption-bubble live-caption"
          aria-live="polite"
          style={{
            position: 'absolute',
            bottom: '56px',
            left: '16px',
            right: '16px',
            zIndex: 20,
            background: 'rgba(28, 17, 12, 0.94)',
            backdropFilter: 'blur(20px)',
            WebkitBackdropFilter: 'blur(20px)',
            border: '1.5px solid #4ADE80',
            borderRadius: '14px',
            padding: '10px 16px',
            boxShadow: '0 10px 30px rgba(0, 0, 0, 0.5), 0 0 20px rgba(74, 222, 128, 0.2)',
            animation: 'fadeIn 0.2s ease-out',
            transition: 'all 0.15s ease',
          }}
        >
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              marginBottom: '4px',
            }}
          >
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                fontSize: '11px',
                fontWeight: 700,
                letterSpacing: '0.06em',
                textTransform: 'uppercase',
                color: '#4ADE80',
                fontFamily: 'var(--font-mono)',
              }}
            >
              <span
                className="caption-indicator"
                style={{
                  display: 'inline-block',
                  width: '7px',
                  height: '7px',
                  borderRadius: '50%',
                  background: '#4ADE80',
                  boxShadow: '0 0 10px #4ADE80',
                  animation: 'pulse 1.2s infinite',
                }}
              />
              <span>Live Speech Stream</span>
            </div>
            <span
              style={{
                fontSize: '10px',
                color: '#A8927F',
                fontFamily: 'var(--font-mono)',
              }}
            >
              ~100ms Browser Native
            </span>
          </div>

          <p
            className="caption-text"
            style={{
              margin: 0,
              fontSize: '14px',
              fontWeight: 500,
              lineHeight: 1.45,
              color: '#FBF8F3',
              wordBreak: 'break-word',
            }}
          >
            {displayedCaption ? `"${displayedCaption}"` : 'Listening in real-time as you speak...'}
          </p>
        </div>
      )}

      {/* Audio Spectrum Bars (Bottom) */}
      <div
        className="refined-audio-bar"
        aria-hidden="true"
        style={{
          position: 'absolute',
          bottom: '16px',
          left: '50%',
          transform: 'translateX(-50%)',
          display: 'flex',
          alignItems: 'flex-end',
          gap: '4px',
          height: '28px',
          padding: '4px 12px',
          background: 'rgba(36, 22, 16, 0.85)',
          backdropFilter: 'blur(10px)',
          borderRadius: '14px',
          border: '1px solid rgba(90, 64, 50, 0.4)',
          zIndex: 10,
        }}
      >
        {bars.map((h, i) => (
          <div
            key={i}
            className="refined-bar-item"
            style={{
              width: '4px',
              height: `${h}%`,
              background: isSpeaking ? '#4A7C59' : '#C88A2E',
              borderRadius: '2px',
              opacity: isMuted ? 0.3 : 0.85,
              transition: 'height 0.05s ease',
            }}
          />
        ))}
      </div>
    </section>
  );
}

