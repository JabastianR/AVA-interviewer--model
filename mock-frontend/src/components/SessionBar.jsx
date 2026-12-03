import { useMemo } from 'react';
import { Clock, Activity, CheckCircle2, Circle, LayoutGrid, Monitor } from 'lucide-react';

export default function SessionBar({
  phases,
  phaseIndex,
  elapsed,
  role,
  department = 'CSE',
  departmentLabel = '',
  pacingMode = 'normal',
  slotIndex = 1,
  viewMode = 'jarvis',
  onToggleViewMode = null,
}) {
  const timer = useMemo(() => {
    const m = String(Math.floor(elapsed / 60)).padStart(2, '0');
    const s = String(elapsed % 60).padStart(2, '0');
    return `${m}:${s}`;
  }, [elapsed]);

  const pacingBadge = useMemo(() => {
    if (pacingMode === 'trim') {
      return { label: 'Pace: Express', color: '#C88A2E', bg: 'rgba(200, 138, 46, 0.15)', border: 'rgba(200, 138, 46, 0.4)' };
    } else if (pacingMode === 'expand') {
      return { label: 'Pace: Deep Dive', color: '#795548', bg: 'rgba(121, 85, 72, 0.15)', border: 'rgba(121, 85, 72, 0.4)' };
    }
    return { label: 'Pace: On Track', color: '#4A7C59', bg: 'rgba(74, 124, 89, 0.15)', border: 'rgba(74, 124, 89, 0.4)' };
  }, [pacingMode]);

  return (
    <header
      className="session-bar agh-session-bar"
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        gap: '16px',
        padding: '10px 24px',
        borderBottom: '1px solid rgba(90, 64, 50, 0.4)',
        background: 'rgba(36, 22, 16, 0.94)',
        backdropFilter: 'blur(20px)',
        WebkitBackdropFilter: 'blur(20px)',
        color: '#FBF8F3',
        flexShrink: 0,
        zIndex: 50,
      }}
    >
      {/* Left: Role Tag, Department Badge & Session Meta Indicators */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
        {/* Core Identity Badge */}
        <div
          style={{
            padding: '5px 12px',
            borderRadius: '8px',
            background: 'rgba(200, 138, 46, 0.18)',
            border: '1px solid rgba(200, 138, 46, 0.5)',
            color: '#E0A96D',
            fontSize: '11px',
            fontWeight: 800,
            fontFamily: 'var(--font-mono, monospace)',
            letterSpacing: '0.06em',
          }}
        >
          AGH // AI CORE
        </div>

        <div
          className="role-tag"
          style={{
            padding: '5px 12px',
            borderRadius: '8px',
            background: 'rgba(52, 32, 25, 0.8)',
            border: '1px solid rgba(90, 64, 50, 0.4)',
            color: '#DCCBB8',
            fontSize: '11.5px',
            fontWeight: 700,
            fontFamily: 'var(--font-mono)',
            textTransform: 'uppercase',
            letterSpacing: '0.04em',
          }}
        >
          {role || 'Software Engineer'}
        </div>

        <div
          style={{
            padding: '5px 12px',
            borderRadius: '8px',
            background: 'rgba(52, 32, 25, 0.8)',
            border: '1px solid rgba(200, 138, 46, 0.45)',
            color: '#E0A96D',
            fontSize: '11.5px',
            fontWeight: 700,
            fontFamily: 'var(--font-mono)',
            textTransform: 'uppercase',
            letterSpacing: '0.04em',
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
          }}
          title={departmentLabel ? `Engineering Discipline: ${departmentLabel}` : `Department: ${department}`}
        >
          <span style={{ width: '6px', height: '6px', borderRadius: '50%', background: '#E0A96D' }} />
          <span>{department || 'CSE'}</span>
        </div>

        <div
          style={{
            padding: '5px 12px',
            borderRadius: '8px',
            fontSize: '11.5px',
            fontWeight: 600,
            color: '#F5EEE5',
            background: 'rgba(52, 32, 25, 0.8)',
            border: '1px solid rgba(90, 64, 50, 0.4)',
            fontFamily: 'var(--font-mono)',
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
          }}
          title="Current interview slot"
        >
          <Activity size={13} style={{ color: '#DCCBB8' }} />
          <span>Slot {Math.min(slotIndex, 16)} / 16</span>
        </div>

        <div
          style={{
            padding: '5px 12px',
            borderRadius: '8px',
            fontSize: '11.5px',
            fontWeight: 600,
            color: pacingBadge.color,
            background: pacingBadge.bg,
            border: `1px solid ${pacingBadge.border}`,
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            fontFamily: 'var(--font-mono)',
          }}
          title="Ambient interview pacing guide"
        >
          <span style={{ width: '6px', height: '6px', borderRadius: '50%', background: pacingBadge.color }} />
          <span>{pacingBadge.label}</span>
        </div>
      </div>

      {/* Center: Phase Stepper Progress */}
      <nav className="stepper" aria-label="Interview progress" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
        {phases.map((ph, i) => {
          const isCurrent = i === phaseIndex;
          const isDone = i < phaseIndex;

          return (
            <div key={ph.id} style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '5px 12px',
                  borderRadius: '16px',
                  fontSize: '11.5px',
                  fontWeight: isCurrent ? 800 : 500,
                  color: isCurrent ? '#241610' : isDone ? '#4A7C59' : '#927E70',
                  background: isCurrent ? '#DCCBB8' : isDone ? 'rgba(74, 124, 89, 0.18)' : 'transparent',
                  border: isCurrent ? '1px solid rgba(255, 255, 255, 0.7)' : isDone ? '1px solid #4A7C59' : '1px solid transparent',
                  boxShadow: isCurrent ? '0 4px 12px rgba(36, 22, 16, 0.15)' : 'none',
                  transition: 'all 0.3s ease',
                }}
              >
                {isDone ? (
                  <CheckCircle2 size={13} style={{ color: '#4A7C59' }} />
                ) : isCurrent ? (
                  <span style={{ width: '6px', height: '6px', borderRadius: '50%', background: '#241610' }} />
                ) : (
                  <Circle size={10} style={{ color: '#927E70' }} />
                )}
                <span>{ph.label}</span>
              </div>

              {i < phases.length - 1 && (
                <div style={{ width: '14px', height: '1px', background: isDone ? '#4A7C59' : 'rgba(90, 64, 50, 0.4)' }} />
              )}
            </div>
          );
        })}
      </nav>

      {/* Right: View Mode Toggle & Live Session Timer */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
        {onToggleViewMode && (
          <button
            onClick={onToggleViewMode}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '6px 14px',
              borderRadius: '8px',
              background: viewMode === 'jarvis' ? 'rgba(200, 138, 46, 0.2)' : 'rgba(52, 32, 25, 0.8)',
              border: viewMode === 'jarvis' ? '1px solid #C88A2E' : '1px solid rgba(90, 64, 50, 0.5)',
              color: viewMode === 'jarvis' ? '#E0A96D' : '#DCCBB8',
              fontSize: '11px',
              fontWeight: 800,
              fontFamily: 'var(--font-mono, monospace)',
              cursor: 'pointer',
              transition: 'all 0.25s ease',
            }}
            title="Toggle between AGH Holographic HUD and Studio Mode"
          >
            {viewMode === 'jarvis' ? <LayoutGrid size={13} /> : <Monitor size={13} />}
            <span>{viewMode === 'jarvis' ? 'AGH HUD ACTIVE' : 'SWITCH TO HUD'}</span>
          </button>
        )}

        <div
          className="timer"
          aria-label={`Elapsed time: ${timer}`}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '6px 14px',
            borderRadius: '8px',
            background: 'rgba(52, 32, 25, 0.8)',
            border: '1px solid rgba(90, 64, 50, 0.4)',
            color: '#FBF8F3',
            fontSize: '13px',
            fontWeight: 800,
            fontFamily: 'var(--font-mono)',
          }}
        >
          <Clock size={14} style={{ color: '#DCCBB8' }} />
          <span>{timer}</span>
        </div>
      </div>
    </header>
  );
}
