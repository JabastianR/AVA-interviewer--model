import { useRef, useCallback, useEffect } from 'react';

/**
 * Custom hook for Pipeline A (LIVE DISPLAY) transcription using browser-native Web Speech API.
 * Optimized for ~100ms ultra-low latency interim updates with Indian English (en-IN) recognition.
 *
 * @param {Function} onInterimUpdate Callback receiving partial interim transcription word-by-word
 * @param {Function} onFinalResult   Callback receiving finalized utterance transcript
 * @param {Object}   options         Configuration options (lang, continuous, maxAlternatives)
 */
export function useLiveTranscription(onInterimUpdate, onFinalResult, options = {}) {
  const recognitionRef = useRef(null);
  const isRunningRef = useRef(false);
  const onInterimUpdateRef = useRef(onInterimUpdate);
  const onFinalResultRef = useRef(onFinalResult);

  // Keep callback refs updated to avoid re-triggering start/stop on re-renders
  useEffect(() => {
    onInterimUpdateRef.current = onInterimUpdate;
    onFinalResultRef.current = onFinalResult;
  });

  const start = useCallback(() => {
    if (typeof window === 'undefined') return;

    if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
      console.warn('[useLiveTranscription] Web Speech API not supported — live captions disabled');
      return;
    }

    // If already running, do not re-initialize
    if (recognitionRef.current && isRunningRef.current) {
      return;
    }

    try {
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      const recognition = new SpeechRecognition();

      recognition.continuous = options.continuous ?? true;
      recognition.interimResults = true;
      recognition.maxAlternatives = options.maxAlternatives ?? 1;
      recognition.lang = options.lang || 'en-IN'; // Indian English accent support

      recognition.onresult = (event) => {
        let interimTranscript = '';
        let finalTranscript = '';

        for (let i = 0; i < event.results.length; i++) {
          const transcript = event.results[i][0].transcript;
          if (event.results[i].isFinal) {
            finalTranscript += transcript + ' ';
          } else {
            interimTranscript += transcript;
          }
        }

        const fullSpoken = (finalTranscript + interimTranscript).trim();
        if (fullSpoken && onInterimUpdateRef.current) {
          onInterimUpdateRef.current(fullSpoken);
        }

        if (finalTranscript.trim() && onFinalResultRef.current) {
          onFinalResultRef.current(finalTranscript.trim());
        }
      };

      recognition.onerror = (e) => {
        // Restart on recoverable errors (silence / brief network disconnects)
        if (isRunningRef.current && (e.error === 'no-speech' || e.error === 'network')) {
          try {
            recognition.stop();
          } catch {}
          setTimeout(() => {
            if (isRunningRef.current && recognitionRef.current) {
              try {
                recognition.start();
              } catch {}
            }
          }, 300);
        }
      };

      recognition.onend = () => {
        // Auto-restart to keep continuous — Web Speech API halts after pauses
        if (isRunningRef.current && recognitionRef.current) {
          try {
            recognition.start();
          } catch {}
        }
      };

      isRunningRef.current = true;
      recognitionRef.current = recognition;
      recognition.start();
    } catch (err) {
      console.warn('[useLiveTranscription] Failed to start recognition:', err);
    }
  }, [options.continuous, options.lang, options.maxAlternatives]);

  const stop = useCallback(() => {
    isRunningRef.current = false;
    if (recognitionRef.current) {
      try {
        recognitionRef.current.onend = null;
        recognitionRef.current.onerror = null;
        recognitionRef.current.stop();
      } catch {}
      recognitionRef.current = null;
    }
  }, []);

  // Cleanup on component unmount
  useEffect(() => {
    return () => {
      stop();
    };
  }, [stop]);

  return { start, stop };
}
