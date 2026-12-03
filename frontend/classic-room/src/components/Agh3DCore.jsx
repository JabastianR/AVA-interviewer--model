import { useRef, useEffect, useState, useMemo } from 'react';

/**
 * Agh3DCore — Luxury Horological & Cybernetic 3D Core for "AGH" AI Interviewer
 * 
 * Styled in the Lumina AI Luxury Warm Palette:
 * - Warm Cream × Soft Beige × Deep Espresso × Brushed Caramel Gold
 * - Dynamic State Colors:
 *     - SPEAKING: Rich Warm Terracotta / Crimson (#C85A48, #D94E34) with high-energy soundwaves
 *     - LISTENING: Luminous Warm Caramel Gold / Honey Amber (#D4973B, #C88A2E) with voice acoustic ripples
 *     - EVALUATING: Warm Amber Topaz (#C88A2E, #E0A96D) with cognitive rotations
 *     - IDLE: Refined Horological Gold & Deep Espresso (#D4973B, #5A4032, #241610)
 * - Gyro 3D parallax on mouse hover with layered perspective depth
 */
export default function Agh3DCore({
  agentState = 'idle',
  audioLevel = 0,
  size = 460,
  onCoreClick = null,
}) {
  const containerRef = useRef(null);
  const [tilt, setTilt] = useState({ x: 0, y: 0 });

  const isSpeaking = agentState === 'speaking' || agentState === 'responding';
  const isListening = agentState === 'listening' || agentState === 'input';
  const isEvaluating = agentState === 'evaluating' || agentState === 'thinking' || agentState === 'processing';

  // Determine active luxury theme colors based on agent speech & listening state
  const theme = useMemo(() => {
    if (isSpeaking) {
      return {
        mode: 'speaking',
        primary: '#C85A48',       // Rich Warm Terracotta
        secondary: '#E57361',
        tertiary: '#E0A96D',
        glow: 'rgba(200, 90, 72, 0.45)',
        glowSoft: 'rgba(200, 90, 72, 0.18)',
        bgGlow: 'radial-gradient(circle, rgba(200, 90, 72, 0.25) 0%, rgba(200, 90, 72, 0.05) 55%, transparent 75%)',
        coreBg: 'radial-gradient(circle at 40% 40%, #342019 0%, #1A0F0A 100%)',
        coreText: '#FFFFFF',
        statusLabel: 'AGH VOCALIZING',
        pulseDuration: '1.2s',
      };
    }
    if (isListening) {
      return {
        mode: 'listening',
        primary: '#D4973B',       // Warm Caramel Gold
        secondary: '#C88A2E',
        tertiary: '#4A7C59',
        glow: 'rgba(212, 151, 59, 0.50)',
        glowSoft: 'rgba(212, 151, 59, 0.20)',
        bgGlow: 'radial-gradient(circle, rgba(212, 151, 59, 0.25) 0%, rgba(212, 151, 59, 0.05) 55%, transparent 75%)',
        coreBg: 'radial-gradient(circle at 40% 40%, #2E1B13 0%, #170E0A 100%)',
        coreText: '#FFFFFF',
        statusLabel: 'AGH LISTENING',
        pulseDuration: '1.8s',
      };
    }
    if (isEvaluating) {
      return {
        mode: 'evaluating',
        primary: '#C88A2E',       // Warm Amber Topaz
        secondary: '#D4973B',
        tertiary: '#DCCBB8',
        glow: 'rgba(200, 138, 46, 0.45)',
        glowSoft: 'rgba(200, 138, 46, 0.15)',
        bgGlow: 'radial-gradient(circle, rgba(200, 138, 46, 0.22) 0%, rgba(200, 138, 46, 0.04) 55%, transparent 75%)',
        coreBg: 'radial-gradient(circle at 40% 40%, #2A1811 0%, #150D09 100%)',
        coreText: '#FFFFFF',
        statusLabel: 'AGH REASONING',
        pulseDuration: '1.5s',
      };
    }
    // Idle state: Refined Horological Gold & Espresso
    return {
      mode: 'idle',
      primary: '#C88A2E',         // Brushed Warm Gold
      secondary: '#795548',       // Mocha Brown
      tertiary: '#DCCBB8',        // Warm Beige
      glow: 'rgba(200, 138, 46, 0.35)',
      glowSoft: 'rgba(200, 138, 46, 0.12)',
      bgGlow: 'radial-gradient(circle, rgba(200, 138, 46, 0.18) 0%, rgba(220, 203, 184, 0.06) 55%, transparent 75%)',
      coreBg: 'radial-gradient(circle at 40% 40%, #2A1811 0%, #150D09 100%)',
      coreText: '#FFFFFF',
      statusLabel: 'AGH ONLINE',
      pulseDuration: '2.8s',
    };
  }, [isSpeaking, isListening, isEvaluating]);

  // Subtle interactive 3D parallax on mouse hover
  const handleMouseMove = (e) => {
    if (!containerRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    setTilt({ x: x * 16, y: -y * 16 });
  };

  const handleMouseLeave = () => {
    setTilt({ x: 0, y: 0 });
  };

  return (
    <div
      ref={containerRef}
      onMouseMove={handleMouseMove}
      onMouseLeave={handleMouseLeave}
      onClick={onCoreClick}
      className={`agh-core-wrapper mode-${theme.mode}`}
      style={{
        position: 'relative',
        width: `${size}px`,
        height: `${size}px`,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        perspective: '1200px',
        transformStyle: 'preserve-3d',
        cursor: onCoreClick ? 'pointer' : 'default',
        userSelect: 'none',
      }}
    >
      {/* Dynamic Ambient Background Warm Glow */}
      <div
        style={{
          position: 'absolute',
          width: '135%',
          height: '135%',
          borderRadius: '50%',
          background: theme.bgGlow,
          filter: 'blur(35px)',
          transition: 'background 0.8s ease, filter 0.8s ease',
          pointerEvents: 'none',
          zIndex: 1,
        }}
      />

      {/* 3D Tilting Stage */}
      <div
        style={{
          position: 'relative',
          width: '100%',
          height: '100%',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          transform: `rotateY(${tilt.x}deg) rotateX(${tilt.y}deg)`,
          transformStyle: 'preserve-3d',
          transition: 'transform 0.15s ease-out',
        }}
      >
        {/* Layer 1: Outermost Horological Degree Tick Marks (Z: -20px) */}
        <div
          className="agh-ring agh-ring-ticks"
          style={{
            position: 'absolute',
            width: '100%',
            height: '100%',
            borderRadius: '50%',
            border: `1px dashed ${theme.primary}`,
            opacity: 0.45,
            transform: 'translateZ(-20px)',
            animation: 'agh-spin-slow 75s linear infinite',
            transition: 'border-color 0.8s ease',
          }}
        />

        {/* Layer 2: Outer Segmented Arc Ring (Z: 0px) */}
        <svg
          viewBox="0 0 460 460"
          style={{
            position: 'absolute',
            width: '94%',
            height: '94%',
            transform: 'translateZ(0px)',
            animation: 'agh-spin-cw 30s linear infinite',
            filter: `drop-shadow(0 0 8px ${theme.glowSoft})`,
            transition: 'filter 0.8s ease',
          }}
        >
          {/* 4 Large Outer Brackets */}
          <circle
            cx="230"
            cy="230"
            r="205"
            fill="none"
            stroke={theme.primary}
            strokeWidth="3"
            strokeDasharray="160 50 120 40 80 50"
            strokeLinecap="round"
            opacity="0.85"
            style={{ transition: 'stroke 0.8s ease' }}
          />
          {/* Outer Tick Accents */}
          <circle
            cx="230"
            cy="230"
            r="195"
            fill="none"
            stroke={theme.secondary}
            strokeWidth="1.5"
            strokeDasharray="4 16"
            opacity="0.6"
            style={{ transition: 'stroke 0.8s ease' }}
          />
        </svg>

        {/* Layer 3: Counter-rotating Digital Track Ring (Z: 25px) */}
        <svg
          viewBox="0 0 400 400"
          style={{
            position: 'absolute',
            width: '82%',
            height: '82%',
            transform: 'translateZ(25px)',
            animation: isSpeaking ? 'agh-spin-ccw 10s linear infinite' : 'agh-spin-ccw 22s linear infinite',
            filter: `drop-shadow(0 0 10px ${theme.glow})`,
            transition: 'filter 0.8s ease',
          }}
        >
          {/* High-tech Cog/Notch Segment Ring */}
          <circle
            cx="200"
            cy="200"
            r="170"
            fill="none"
            stroke={theme.primary}
            strokeWidth="7"
            strokeDasharray="18 10 35 15 50 20 5 10"
            opacity="0.8"
            style={{ transition: 'stroke 0.8s ease' }}
          />
          <circle
            cx="200"
            cy="200"
            r="156"
            fill="none"
            stroke={theme.secondary}
            strokeWidth="2"
            strokeDasharray="90 30 140 40"
            opacity="0.75"
            style={{ transition: 'stroke 0.8s ease' }}
          />
        </svg>

        {/* Layer 4: 3D Gyroscopic Gimbal Orbit Ring (Z: 45px, Tilted 3D) */}
        <div
          className="agh-gimbal-ring"
          style={{
            position: 'absolute',
            width: '68%',
            height: '68%',
            borderRadius: '50%',
            border: `2px solid ${theme.primary}`,
            boxShadow: `0 0 16px ${theme.glow}`,
            transform: 'rotateX(55deg) rotateZ(0deg) translateZ(45px)',
            animation: 'agh-gimbal-spin 14s ease-in-out infinite alternate',
            transition: 'border-color 0.8s ease, box-shadow 0.8s ease',
          }}
        />

        {/* Layer 5: Inner Segmented Arc Reactor Teeth (Z: 60px) */}
        <svg
          viewBox="0 0 300 300"
          style={{
            position: 'absolute',
            width: '62%',
            height: '62%',
            transform: 'translateZ(60px)',
            animation: isSpeaking ? 'agh-spin-cw 8s linear infinite' : 'agh-spin-cw 18s linear infinite',
            filter: `drop-shadow(0 0 12px ${theme.glow})`,
          }}
        >
          {/* Heavy reactor quadrant blocks */}
          <circle
            cx="150"
            cy="150"
            r="115"
            fill="none"
            stroke={theme.primary}
            strokeWidth="11"
            strokeDasharray="60 30 60 30 60 30 60 30"
            opacity="0.9"
            style={{ transition: 'stroke 0.8s ease' }}
          />
          <circle
            cx="150"
            cy="150"
            r="98"
            fill="none"
            stroke={theme.secondary}
            strokeWidth="2.5"
            strokeDasharray="4 8"
            opacity="0.75"
            style={{ transition: 'stroke 0.8s ease' }}
          />
        </svg>

        {/* Layer 6: Dynamic Soundwave Pulse Ripple (Expands while speaking/listening) */}
        <div
          style={{
            position: 'absolute',
            width: '45%',
            height: '45%',
            borderRadius: '50%',
            border: `2px solid ${theme.primary}`,
            opacity: isSpeaking || isListening ? 0.75 : 0.25,
            transform: `translateZ(75px) scale(${1 + (audioLevel || 0) * 0.25})`,
            animation: (isSpeaking || isListening) ? 'agh-pulse-wave 1.4s ease-out infinite' : 'none',
            boxShadow: `0 0 20px ${theme.glow}`,
            transition: 'all 0.4s ease',
          }}
        />

        {/* Layer 7: Central Holographic Core with "AGH" Emblem (Z: 90px) */}
        <div
          className="agh-central-core"
          style={{
            position: 'absolute',
            width: '36%',
            height: '36%',
            borderRadius: '50%',
            background: theme.coreBg,
            border: `3px solid ${theme.primary}`,
            boxShadow: `0 10px 30px rgba(36, 22, 16, 0.4), 0 0 25px ${theme.glow}, inset 0 0 20px ${theme.glowSoft}`,
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            transform: 'translateZ(90px)',
            transition: 'all 0.8s ease',
            zIndex: 10,
          }}
        >
          {/* Subtle Rotating Core Reticle */}
          <div
            style={{
              position: 'absolute',
              width: '92%',
              height: '92%',
              borderRadius: '50%',
              border: `1px dashed ${theme.secondary}`,
              opacity: 0.5,
              animation: 'agh-spin-cw 12s linear infinite',
            }}
          />

          {/* AI Core Emblem: "AGH" */}
          <div
            style={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              position: 'relative',
              zIndex: 12,
            }}
          >
            <span
              style={{
                fontFamily: 'var(--font-mono, "JetBrains Mono", monospace)',
                fontSize: '32px',
                fontWeight: 900,
                letterSpacing: '0.12em',
                color: '#FBF8F3',
                textShadow: `0 0 10px ${theme.primary}, 0 0 20px ${theme.glow}`,
                lineHeight: 1,
                transition: 'text-shadow 0.8s ease',
              }}
            >
              AGH
            </span>

            {/* Subtitle / Status Text */}
            <span
              style={{
                marginTop: '4px',
                fontSize: '8.5px',
                fontWeight: 800,
                letterSpacing: '0.18em',
                textTransform: 'uppercase',
                color: theme.primary,
                fontFamily: 'var(--font-mono, monospace)',
                transition: 'color 0.8s ease',
                display: 'flex',
                alignItems: 'center',
                gap: '4px',
              }}
            >
              <span
                style={{
                  width: '5px',
                  height: '5px',
                  borderRadius: '50%',
                  background: theme.primary,
                  boxShadow: `0 0 6px ${theme.primary}`,
                  display: 'inline-block',
                  animation: 'agh-blink 1s ease-in-out infinite',
                }}
              />
              {theme.statusLabel}
            </span>

            {/* Dynamic Equalizer Bar Strip */}
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '3px',
                marginTop: '6px',
                height: '14px',
              }}
            >
              {[12, 18, 24, 16, 22, 14, 20].map((h, i) => (
                <div
                  key={i}
                  style={{
                    width: '3px',
                    height: isSpeaking
                      ? `${Math.max(4, Math.sin((i + Date.now() / 200) * 1.5) * 12 + 10)}px`
                      : isListening
                      ? `${Math.max(4, (i % 2 === 0 ? 10 : 6) + (audioLevel || 0) * 12)}px`
                      : '4px',
                    backgroundColor: theme.primary,
                    borderRadius: '2px',
                    boxShadow: `0 0 4px ${theme.primary}`,
                    transition: 'height 0.1s ease, background-color 0.8s ease',
                  }}
                />
              ))}
            </div>
          </div>
        </div>

        {/* Decorative Compass & Coordinates */}
        <div
          style={{
            position: 'absolute',
            top: '8px',
            fontFamily: 'var(--font-mono, monospace)',
            fontSize: '9px',
            color: '#DCCBB8',
            letterSpacing: '0.15em',
            opacity: 0.75,
            transform: 'translateZ(10px)',
          }}
        >
          ARC // CORE 01
        </div>
        <div
          style={{
            position: 'absolute',
            bottom: '8px',
            fontFamily: 'var(--font-mono, monospace)',
            fontSize: '9px',
            color: '#DCCBB8',
            letterSpacing: '0.15em',
            opacity: 0.75,
            transform: 'translateZ(10px)',
          }}
        >
          24kHz // NEURAL-SYNC
        </div>
      </div>
    </div>
  );
}
