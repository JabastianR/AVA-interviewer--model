import { useState, useCallback } from 'react';
import StartOverlay from './components/StartOverlay.jsx';
import InterviewRoom from './components/InterviewRoom.jsx';
import EndOverlay from './components/EndOverlay.jsx';

// App-level state machine phases
// 'start'     → user fills in form, not yet joined
// 'interview' → active interview session
// 'end'       → interview finished, showing report overlay

export default function App() {
  const [appPhase, setAppPhase] = useState('start');

  // Session data collected from StartOverlay
  const [sessionConfig, setSessionConfig] = useState({
    name: '',
    role: '',
    avatarModelUrl: '',
    sessionId: null,
  });

  const handleStart = useCallback((config) => {
    setSessionConfig(config);
    setAppPhase('interview');
  }, []);

  const handleEnd = useCallback(() => {
    setAppPhase('end');
  }, []);

  const handleRestart = useCallback(() => {
    setSessionConfig({ name: '', role: '', avatarModelUrl: '', sessionId: null });
    setAppPhase('start');
  }, []);

  return (
    <>
      {appPhase === 'start' && (
        <StartOverlay onStart={handleStart} />
      )}

      {appPhase === 'interview' && (
        <InterviewRoom
          sessionConfig={sessionConfig}
          onEnd={handleEnd}
        />
      )}

      {appPhase === 'end' && (
        <EndOverlay
          sessionConfig={sessionConfig}
          onRestart={handleRestart}
        />
      )}
    </>
  );
}
