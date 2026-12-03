import { useMemo } from 'react';

/**
 * AghNodeCard — Luxury Cream & Espresso Glassmorphism Widget for the 10 Modules
 * 
 * Styled in the Lumina AI Design System:
 * - Warm Cream Glass (#F5EEE5 / #FBF8F3)
 * - Deep Espresso Obsidian (#241812)
 * - Warm Caramel Gold (#C88A2E, #D4973B)
 * - Warm Sage (#4A7C59) & Terracotta (#C85A48) Status Badges
 */
export default function AghNodeCard({
  number = '01',
  title = '',
  subtitle = '',
  status = 'idle',
  side = 'left',
  icon: Icon = null,
  children = null,
  isActive = false,
  onClick = null,
  themeColor = '#C88A2E',
  style = {},
}) {
  const isLeft = side === 'left';

  const statusMeta = useMemo(() => {
    switch (status) {
      case 'active':
        return { color: '#4A7C59', label: 'ACTIVE', bg: 'rgba(74, 124, 89, 0.14)', border: 'rgba(74, 124, 89, 0.4)' };
      case 'speaking':
        return { color: '#C85A48', label: 'VOCALIZING', bg: 'rgba(200, 90, 72, 0.15)', border: 'rgba(200, 90, 72, 0.4)' };
      case 'success':
        return { color: '#4A7C59', label: 'PASS', bg: 'rgba(74, 124, 89, 0.14)', border: 'rgba(74, 124, 89, 0.4)' };
      case 'warning':
        return { color: '#C88A2E', label: 'ATTN', bg: 'rgba(200, 138, 46, 0.15)', border: 'rgba(200, 138, 46, 0.4)' };
      default:
        return { color: '#5A4032', label: 'STANDBY', bg: 'rgba(90, 64, 50, 0.08)', border: 'rgba(90, 64, 50, 0.25)' };
    }
  }, [status]);

  return (
    <div
      onClick={onClick}
      id={`agh-node-${number}`}
      className={`agh-node-card luxury-cream-card side-${side} ${isActive ? 'is-active' : ''}`}
      style={{
        position: 'relative',
        display: 'flex',
        flexDirection: 'column',
        gap: '4px',
        padding: '6px 10px',
        background: 'rgba(245, 238, 229, 0.90)',
        backdropFilter: 'blur(20px)',
        WebkitBackdropFilter: 'blur(20px)',
        border: isActive ? `1.5px solid ${themeColor}` : '1px solid rgba(220, 203, 184, 0.75)',
        borderRadius: '10px',
        boxShadow: isActive
          ? `0 10px 24px rgba(200, 138, 46, 0.16), inset 0 1px 1px rgba(255, 255, 255, 0.8)`
          : '0 6px 18px rgba(36, 22, 16, 0.05), inset 0 1px 1px rgba(255, 255, 255, 0.75)',
        cursor: onClick ? 'pointer' : 'default',
        transition: 'all 0.25s cubic-bezier(0.16, 1, 0.3, 1)',
        zIndex: 5,
        width: '100%',
        maxWidth: '100%',
        boxSizing: 'border-box',
        ...style,
      }}
    >
      {/* Horological Corner Brackets */}
      <span
        style={{
          position: 'absolute',
          top: '-1px',
          [isLeft ? 'right' : 'left']: '-1px',
          width: '6px',
          height: '6px',
          borderTop: `1.5px solid ${themeColor}`,
          [isLeft ? 'borderRight' : 'borderLeft']: `1.5px solid ${themeColor}`,
          pointerEvents: 'none',
        }}
      />
      <span
        style={{
          position: 'absolute',
          bottom: '-1px',
          [isLeft ? 'left' : 'right']: '-1px',
          width: '6px',
          height: '6px',
          borderBottom: `1.5px solid ${themeColor}`,
          [isLeft ? 'borderLeft' : 'borderRight']: `1.5px solid ${themeColor}`,
          pointerEvents: 'none',
        }}
      />

      {/* Wire Connection Socket Nub */}
      <div
        className="agh-connector-socket"
        style={{
          position: 'absolute',
          top: '50%',
          [isLeft ? 'right' : 'left']: '-5px',
          transform: 'translateY(-50%)',
          width: '6px',
          height: '6px',
          borderRadius: '50%',
          background: themeColor,
          boxShadow: `0 0 6px ${themeColor}`,
          border: '1px solid #FBF8F3',
          zIndex: 8,
        }}
      />

      {/* Top Header Bar: Number Badge + Title + Status */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '6px',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          {/* Caramel Gold Number Badge */}
          <div
            style={{
              padding: '1.5px 5px',
              borderRadius: '5px',
              background: 'rgba(200, 138, 46, 0.12)',
              border: `1px solid ${themeColor}`,
              color: '#241610',
              fontFamily: 'var(--font-mono, monospace)',
              fontSize: '9.5px',
              fontWeight: 900,
              letterSpacing: '0.04em',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              lineHeight: 1,
            }}
          >
            {number}
          </div>

          {/* Title & Subtitle */}
          <div style={{ display: 'flex', flexDirection: 'column' }}>
            <span
              style={{
                fontFamily: 'var(--font-display, "Plus Jakarta Sans", sans-serif)',
                fontSize: '10.5px',
                fontWeight: 800,
                color: '#241812',
                letterSpacing: '0.01em',
                lineHeight: 1.15,
                textTransform: 'uppercase',
              }}
            >
              {title}
            </span>
            {subtitle && (
              <span
                style={{
                  fontFamily: 'var(--font-mono, monospace)',
                  fontSize: '8px',
                  color: '#6F5B4F',
                  letterSpacing: '0.03em',
                  lineHeight: 1.1,
                }}
              >
                {subtitle}
              </span>
            )}
          </div>
        </div>

        {/* Status Pill or Icon */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
          {Icon && <Icon size={11} style={{ color: statusMeta.color }} />}
          <span
            style={{
              fontSize: '8px',
              fontFamily: 'var(--font-mono, monospace)',
              fontWeight: 800,
              padding: '1px 5px',
              borderRadius: '4px',
              background: statusMeta.bg,
              color: statusMeta.color,
              border: `1px solid ${statusMeta.border}`,
              letterSpacing: '0.04em',
              lineHeight: 1.1,
            }}
          >
            {statusMeta.label}
          </span>
        </div>
      </div>

      {/* Main Content Payload / Telemetry Widget */}
      {children && (
        <div
          style={{
            marginTop: '2px',
            fontSize: '11px',
            color: '#241812',
            fontFamily: 'var(--font-mono, monospace)',
          }}
        >
          {children}
        </div>
      )}
    </div>
  );
}
