import { useState, useEffect, useRef } from 'react';
import Editor from '@monaco-editor/react';
import {
  Terminal,
  Play,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  Code,
  ShieldAlert,
  Send,
  Cpu,
  Layers
} from 'lucide-react';

export default function CodeEditorPane({
  onRun,
  onSubmit,
  onProctorEvent,
  isTestRunning = false,
  isSubmitting = false,
  isRunning = false,
  codeResult = null,
  initialStarterCode = '',
  defaultLanguage = 'python',
}) {
  const [selectedLanguage, setSelectedLanguage] = useState(defaultLanguage || 'python');
  const [code, setCode] = useState(
    initialStarterCode || '# Write your solution here\n\ndef solution():\n    pass\n'
  );
  const [activeConsoleTab, setActiveConsoleTab] = useState('tests'); // 'tests' | 'terminal'
  const [pasteAlert, setPasteAlert] = useState(null);

  // Sync language with backend recommendation when department is detected
  useEffect(() => {
    if (defaultLanguage && defaultLanguage !== selectedLanguage) {
      setSelectedLanguage(defaultLanguage);
    }
  }, [defaultLanguage]);

  // Sync starter code when provided by the question generator
  useEffect(() => {
    if (initialStarterCode && initialStarterCode.trim()) {
      setCode(initialStarterCode);
    }
  }, [initialStarterCode]);

  // Auto-switch to test cases tab when test results arrive
  useEffect(() => {
    if (codeResult) {
      if (codeResult.test_results && codeResult.test_results.length > 0) {
        setActiveConsoleTab('tests');
      } else {
        setActiveConsoleTab('terminal');
      }
    }
  }, [codeResult]);

  /* ── Anti-Cheat Proctor Telemetry Listeners ──────────────────────── */
  // 1. Window Blur / Tab Switch Detection
  useEffect(() => {
    const handleVisibilityChange = () => {
      if (document.hidden) {
        onProctorEvent?.('tab_switch', { reason: 'visibility_hidden', timestamp: Date.now() });
      }
    };
    const handleWindowBlur = () => {
      onProctorEvent?.('blur', { reason: 'window_blur', timestamp: Date.now() });
    };

    window.addEventListener('visibilitychange', handleVisibilityChange);
    window.addEventListener('blur', handleWindowBlur);

    return () => {
      window.removeEventListener('visibilitychange', handleVisibilityChange);
      window.removeEventListener('blur', handleWindowBlur);
    };
  }, [onProctorEvent]);

  // 2. Clipboard Paste Telemetry inside Monaco Editor
  const handleEditorPaste = (e) => {
    try {
      const pastedText = e.clipboardData?.getData('text') || '';
      if (pastedText.length > 40) {
        setPasteAlert(`⚠️ Large text block pasted (${pastedText.length} chars) — logged in proctor telemetry`);
        setTimeout(() => setPasteAlert(null), 4000);
        onProctorEvent?.('paste_large_block', {
          length: pastedText.length,
          preview: pastedText.slice(0, 30).replace(/\s+/g, ' ') + '...',
          timestamp: Date.now(),
        });
      }
    } catch (err) {
      console.debug('Paste event inspect skipped:', err);
    }
  };

  const handleRunCode = () => {
    if (code.trim() && onRun) {
      onRun(code, selectedLanguage);
    }
  };

  const handleSubmitSolution = () => {
    if (code.trim() && onSubmit) {
      onSubmit(code, selectedLanguage);
    }
  };

  const isBusy = isRunning || isTestRunning || isSubmitting;

  return (
    <section
      className="pane pane-code-compiler"
      onPaste={handleEditorPaste}
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        overflow: 'hidden',
        background: 'rgba(36, 22, 16, 0.94)',
        backdropFilter: 'blur(16px)',
        WebkitBackdropFilter: 'blur(16px)',
        borderRadius: '20px',
        border: '1px solid rgba(90, 64, 50, 0.4)',
        position: 'relative',
      }}
    >
      {/* ── Proctor Alert Toast ──────────────────────────────────── */}
      {pasteAlert && (
        <div
          style={{
            position: 'absolute',
            top: '55px',
            right: '20px',
            zIndex: 100,
            background: 'rgba(184, 74, 57, 0.95)',
            color: '#FBF8F3',
            padding: '8px 14px',
            borderRadius: '10px',
            fontSize: '11px',
            fontFamily: 'var(--font-mono)',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            boxShadow: '0 4px 16px rgba(0,0,0,0.4)',
            animation: 'fadeIn 0.2s ease',
          }}
        >
          <ShieldAlert size={14} />
          <span>{pasteAlert}</span>
        </div>
      )}

      {/* ── Editor Toolbar Header ────────────────────────────────── */}
      <div
        style={{
          padding: '12px 20px',
          background: 'rgba(36, 22, 16, 0.98)',
          borderBottom: '1px solid rgba(90, 64, 50, 0.4)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: '12px',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Code size={18} style={{ color: '#DCCBB8' }} />
          <span style={{ color: '#FBF8F3', fontSize: '14px', fontWeight: 700, fontFamily: 'var(--font-display)' }}>
            Compiler & Live Sandbox
          </span>
          <span
            style={{
              fontSize: '10px',
              color: '#8FD9A8',
              background: 'rgba(74, 124, 89, 0.25)',
              padding: '2px 8px',
              borderRadius: '6px',
              fontFamily: 'var(--font-mono)',
              border: '1px solid rgba(74, 124, 89, 0.4)',
            }}
          >
            Judge0 + Multi-Language Local Fallback
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <label style={{ fontSize: '11px', color: '#DCCBB8', textTransform: 'uppercase', fontFamily: 'var(--font-mono)' }}>
            Language:
          </label>
          <select
            value={selectedLanguage}
            onChange={(e) => setSelectedLanguage(e.target.value)}
            style={{
              background: 'rgba(52, 32, 25, 0.85)',
              color: '#FBF8F3',
              border: '1px solid rgba(90, 64, 50, 0.5)',
              padding: '6px 12px',
              borderRadius: '10px',
              fontSize: '12px',
              fontWeight: 600,
              fontFamily: 'var(--font-mono)',
              cursor: 'pointer',
              outline: 'none',
            }}
          >
            <option value="python">Python 3 (Local / Judge0)</option>
            <option value="javascript">JavaScript / Node.js (Local / Judge0)</option>
            <option value="java">Java 13 (javac / Judge0)</option>
            <option value="cpp">C++ 17 (gcc / Judge0)</option>
            <option value="c">C (gcc / Judge0)</option>
          </select>
        </div>
      </div>

      {/* ── Monaco Editor Workspace ──────────────────────────────── */}
      <div style={{ flex: 1, minHeight: 0 }}>
        <Editor
          height="100%"
          language={selectedLanguage === 'cpp' || selectedLanguage === 'c' ? 'cpp' : selectedLanguage}
          theme="vs-dark"
          value={code}
          onChange={(val) => setCode(val || '')}
          options={{
            minimap: { enabled: false },
            fontSize: 14,
            lineNumbers: 'on',
            scrollBeyondLastLine: false,
            automaticLayout: true,
            padding: { top: 12 },
            fontFamily: "'JetBrains Mono', monospace",
          }}
        />
      </div>

      {/* ── Test Suite / Compiler Output Console ─────────────────── */}
      <div
        style={{
          borderTop: '1px solid rgba(90, 64, 50, 0.5)',
          background: 'rgba(28, 17, 12, 0.96)',
          display: 'flex',
          flexDirection: 'column',
          maxHeight: '220px',
        }}
      >
        {/* Console Tab Selector */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            padding: '6px 16px',
            borderBottom: '1px solid rgba(90, 64, 50, 0.3)',
            background: 'rgba(36, 22, 16, 0.7)',
          }}
        >
          <div style={{ display: 'flex', gap: '8px' }}>
            <button
              onClick={() => setActiveConsoleTab('tests')}
              style={{
                background: activeConsoleTab === 'tests' ? 'rgba(200, 138, 46, 0.2)' : 'transparent',
                border: activeConsoleTab === 'tests' ? '1px solid rgba(200, 138, 46, 0.5)' : 'none',
                color: activeConsoleTab === 'tests' ? '#FBF8F3' : '#A8927F',
                borderRadius: '8px',
                padding: '4px 10px',
                fontSize: '11px',
                fontWeight: 600,
                fontFamily: 'var(--font-mono)',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
              }}
            >
              <Layers size={13} />
              <span>Test Suite</span>
              {codeResult?.total_count > 0 && (
                <span
                  style={{
                    fontSize: '10px',
                    padding: '1px 6px',
                    borderRadius: '4px',
                    background: codeResult.passed_count === codeResult.total_count ? 'rgba(74, 124, 89, 0.4)' : 'rgba(184, 74, 57, 0.4)',
                    color: '#FBF8F3',
                  }}
                >
                  {codeResult.passed_count}/{codeResult.total_count}
                </span>
              )}
            </button>

            <button
              onClick={() => setActiveConsoleTab('terminal')}
              style={{
                background: activeConsoleTab === 'terminal' ? 'rgba(200, 138, 46, 0.2)' : 'transparent',
                border: activeConsoleTab === 'terminal' ? '1px solid rgba(200, 138, 46, 0.5)' : 'none',
                color: activeConsoleTab === 'terminal' ? '#FBF8F3' : '#A8927F',
                borderRadius: '8px',
                padding: '4px 10px',
                fontSize: '11px',
                fontWeight: 600,
                fontFamily: 'var(--font-mono)',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
              }}
            >
              <Terminal size={13} />
              <span>Terminal & Details</span>
            </button>
          </div>

          {codeResult && (
            <span
              style={{
                fontSize: '10px',
                fontFamily: 'var(--font-mono)',
                color: codeResult.is_test_run ? '#C88A2E' : '#4A7C59',
                fontWeight: 700,
              }}
            >
              {codeResult.is_test_run ? '⚡ Sample Test Run' : '🏆 Final Submission Evaluated'}
            </span>
          )}
        </div>

        {/* Tab Body */}
        <div style={{ padding: '12px 18px', overflowY: 'auto', flex: 1, minHeight: '80px', maxHeight: '170px' }}>
          {!codeResult && !isBusy && (
            <div style={{ color: '#8A7263', fontSize: '12px', fontFamily: 'var(--font-mono)' }}>
              Click <strong>"Run Code"</strong> to test your solution against sample assertions, or <strong>"Submit Solution"</strong> to finalize.
            </div>
          )}

          {isBusy && (
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#DCCBB8', fontSize: '12px', fontFamily: 'var(--font-mono)' }}>
              <Cpu className="animate-spin" size={15} style={{ color: '#C88A2E' }} />
              <span>{isTestRunning ? 'Running sample test cases in sandbox…' : 'Evaluating full test suite & scoring solution…'}</span>
            </div>
          )}

          {codeResult && activeConsoleTab === 'tests' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {/* Overall status badge */}
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  fontSize: '12px',
                  fontWeight: 700,
                  fontFamily: 'var(--font-mono)',
                  color: codeResult.passed_count === codeResult.total_count ? '#8FD9A8' : '#F08080',
                }}
              >
                {codeResult.passed_count === codeResult.total_count ? (
                  <CheckCircle2 size={16} style={{ color: '#8FD9A8' }} />
                ) : (
                  <XCircle size={16} style={{ color: '#F08080' }} />
                )}
                <span>
                  {codeResult.passed_count} of {codeResult.total_count} Tests Passed ({codeResult.total_count > 0 ? Math.round((codeResult.passed_count / codeResult.total_count) * 100) : 0}%)
                </span>
                {codeResult.is_test_run && (
                  <span style={{ fontSize: '10px', color: '#DCCBB8', fontWeight: 400 }}>
                    (Free iteration — doesn't affect final placement score)
                  </span>
                )}
              </div>

              {/* Individual test cases */}
              {codeResult.test_results && codeResult.test_results.length > 0 ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {codeResult.test_results.map((tr, idx) => (
                    <div
                      key={idx}
                      style={{
                        padding: '8px 12px',
                        borderRadius: '8px',
                        background: tr.passed ? 'rgba(74, 124, 89, 0.15)' : 'rgba(184, 74, 57, 0.15)',
                        border: tr.passed ? '1px solid rgba(74, 124, 89, 0.4)' : '1px solid rgba(184, 74, 57, 0.4)',
                        fontSize: '11px',
                        fontFamily: 'var(--font-mono)',
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                        <span style={{ fontWeight: 700, color: tr.passed ? '#8FD9A8' : '#F08080' }}>
                          {tr.test_case} {tr.passed ? 'Passed ✅' : 'Failed ❌'}
                        </span>
                        {tr.status && <span style={{ color: '#A8927F' }}>{tr.status}</span>}
                      </div>

                      {tr.input !== undefined && (
                        <div style={{ color: '#DCCBB8', fontSize: '11px' }}>
                          <span style={{ color: '#8A7263' }}>Input: </span>
                          <code style={{ color: '#FBF8F3' }}>{tr.input}</code>
                        </div>
                      )}
                      {tr.expected !== undefined && (
                        <div style={{ color: '#DCCBB8', fontSize: '11px' }}>
                          <span style={{ color: '#8A7263' }}>Expected: </span>
                          <code style={{ color: '#8FD9A8' }}>{tr.expected}</code>
                        </div>
                      )}
                      {tr.actual !== undefined && (
                        <div style={{ color: '#DCCBB8', fontSize: '11px' }}>
                          <span style={{ color: '#8A7263' }}>Actual: </span>
                          <code style={{ color: tr.passed ? '#8FD9A8' : '#F08080' }}>{tr.actual}</code>
                        </div>
                      )}
                      {tr.error && (
                        <div style={{ color: '#F08080', fontSize: '10px', marginTop: '2px' }}>
                          Error: {tr.error}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <pre style={{ margin: 0, whiteSpace: 'pre-wrap', wordBreak: 'break-word', color: '#FBF8F3', fontSize: '11px', fontFamily: 'var(--font-mono)' }}>
                  {codeResult.output || 'Execution complete.'}
                </pre>
              )}
            </div>
          )}

          {codeResult && activeConsoleTab === 'terminal' && (
            <div style={{ fontSize: '11px', fontFamily: 'var(--font-mono)' }}>
              {codeResult.details && (
                <div style={{ color: '#C88A2E', marginBottom: '6px' }}>
                  ℹ️ {codeResult.details}
                </div>
              )}
              <pre
                style={{
                  margin: 0,
                  whiteSpace: 'pre-wrap',
                  wordBreak: 'break-word',
                  color: codeResult.status === 'passed' ? '#8FD9A8' : '#FBF8F3',
                  lineHeight: 1.45,
                }}
              >
                {codeResult.output || 'No compiler errors.'}
              </pre>
            </div>
          )}
        </div>
      </div>

      {/* ── Execute & Submit Control Bar ─────────────────────────── */}
      <div
        style={{
          padding: '12px 20px',
          background: 'rgba(36, 22, 16, 0.98)',
          borderTop: '1px solid rgba(90, 64, 50, 0.4)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: '12px',
        }}
      >
        <span
          style={{
            fontSize: '11px',
            color: '#DCCBB8',
            fontFamily: 'var(--font-mono)',
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
          }}
        >
          <Terminal size={14} style={{ color: '#DCCBB8' }} />
          <span>
            {isTestRunning
              ? 'Running sample assertions…'
              : isSubmitting
              ? 'Evaluating final code…'
              : 'Test your logic freely or submit final solution'}
          </span>
        </span>

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          {/* 1. Run Code Button (Sample Tests) */}
          <button
            id="code-run-test-btn"
            onClick={handleRunCode}
            disabled={isBusy || !code.trim()}
            style={{
              padding: '9px 18px',
              background: isBusy || !code.trim() ? '#5A4032' : '#C88A2E',
              color: '#FBF8F3',
              border: 'none',
              borderRadius: '10px',
              fontSize: '12px',
              fontWeight: 700,
              cursor: isBusy || !code.trim() ? 'not-allowed' : 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              transition: 'all 0.2s ease',
              boxShadow: isBusy ? 'none' : '0 2px 10px rgba(200, 138, 46, 0.3)',
            }}
          >
            <Play size={14} />
            <span>{isTestRunning ? 'Running…' : '▶ Run Code (Test)'}</span>
          </button>

          {/* 2. Submit Final Solution Button */}
          <button
            id="code-submit-btn"
            onClick={handleSubmitSolution}
            disabled={isBusy || !code.trim()}
            style={{
              padding: '9px 20px',
              background: isBusy || !code.trim() ? '#5A4032' : '#4A7C59',
              color: '#FBF8F3',
              border: 'none',
              borderRadius: '10px',
              fontSize: '12px',
              fontWeight: 700,
              cursor: isBusy || !code.trim() ? 'not-allowed' : 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              transition: 'all 0.2s ease',
              boxShadow: isBusy ? 'none' : '0 4px 14px rgba(74, 124, 89, 0.35)',
            }}
          >
            <Send size={14} />
            <span>{isSubmitting ? 'Evaluating…' : '✓ Submit Solution'}</span>
          </button>
        </div>
      </div>
    </section>
  );
}
