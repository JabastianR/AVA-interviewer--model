import { useReducer, useRef, useCallback, useEffect, useMemo, useState } from 'react';
import { API_BASE_URL, WS_BASE_URL } from '../config.js';

/* ---------------------------------------------------------------
   Domain Resolver Helper
--------------------------------------------------------------- */
function resolveDomain(role = '') {
  const r = (role || '').toLowerCase();
  if (r.includes('data') || r.includes('analytics')) return 'DataScience';
  if (r.includes('machine learning') || r.includes('ai') || r.includes('ml')) return 'AI/ML';
  if (r.includes('ux') || r.includes('design') || r.includes('product manager')) return 'UX';
  if (r.includes('cyber') || r.includes('security')) return 'Cyber';
  if (r.includes('mech') || r.includes('hardware')) return 'MechEng';
  return 'SWE';
}

/* ---------------------------------------------------------------
   Live Transcript Technical Formatter (Instant Client-Side Clean)
--------------------------------------------------------------- */
function formatLiveTranscript(text = '') {
  if (!text) return '';
  return text
    .replace(/\b(?:yellow|yelo|yallo)\s+models?\b/gi, 'YOLO model')
    .replace(/\b(?:yellow|yelo)\b(?=.*(?:detection|object|image|vision|darknet|model|ai|ml))/gi, 'YOLO')
    .replace(/\bllms?\b/gi, (m) => m.toLowerCase() === 'llms' ? 'LLMs' : 'LLM')
    .replace(/\brag\b/gi, 'RAG')
    .replace(/\blang\s*chain\b/gi, 'LangChain')
    .replace(/\bllama\s*index\b/gi, 'LlamaIndex')
    .replace(/\bcrew\s*ai\b/gi, 'CrewAI')
    .replace(/\bauto\s*gen\b/gi, 'AutoGen')
    .replace(/\bmulti\s*agent\b/gi, 'multi-agent')
    .replace(/\bvector\s*(?:db|database|databases)\b/gi, 'Vector DB')
    .replace(/\bchroma\s*db\b/gi, 'ChromaDB')
    .replace(/\bfast\s*api\b/gi, 'FastAPI')
    .replace(/\brest\s*apis?\b/gi, 'REST API')
    .replace(/\bpostgre?s?ql?\b/gi, 'PostgreSQL')
    .replace(/\bmongo\s*db\b/gi, 'MongoDB')
    .replace(/\bmy\s*sql\b/gi, 'MySQL')
    .replace(/\bpy\s*torch\b/gi, 'PyTorch')
    .replace(/\btensor\s*flow\b/gi, 'TensorFlow')
    .replace(/\bopen\s*cv\b/gi, 'OpenCV')
    .replace(/\bk8s\b/gi, 'Kubernetes')
    .replace(/\bdsa\b/gi, 'DSA')
    .replace(/\boop\b/gi, 'OOP');
}

/* ---------------------------------------------------------------
   Initial State & Reducer
--------------------------------------------------------------- */
const initial = {
  sessionId: null,
  phase: 'INIT',             // 'INIT' | 'INTRO' | 'TECHNICAL' | 'CODING' | 'HR' | 'COMPLETED'
  phaseIndex: 0,
  questionIndex: 0,
  agentState: 'idle',       // 'idle' | 'speaking' | 'listening' | 'evaluating'
  caption: '',              // AGH's current spoken line (shown while speaking)
  userTranscript: '',       // Candidate's live transcribed words in real-time
  currentQuestion: '',      // Persistent question text visible during answer
  codeChallenge: '',        // Full coding challenge problem text
  liveCaption: 'Connecting to interview room...',
  canAdvance: false,
  elapsed: 0,
  totalTopics: 0,
  department: 'CSE',
  departmentLabel: 'Computer Science & Engineering',
  codingEnabled: true,
  codingLanguage: 'python',
  codingStarterCode: '',
  codingSampleTests: [],
  codingChallengeData: null,
  report: null,
  error: null,
  isCodeRunning: false,
  isTestRunning: false,
  isSubmitting: false,
  codeResult: null,
  proctorViolations: 0,
  proctorWarningMessage: '',
  pacingMode: 'normal',    // 'normal' | 'trim' | 'expand'
  slotIndex: 1,            // 1 to 16
  slotSource: 'self_intro',// 'self_intro' | 'resume' | 'generic' | 'coding' | 'hr'
  graphArchetype: 'INITIAL',
  graphNode: '',
  graphDepthLevel: 1,
  candidateProfile: null,
};

function reducer(state, action) {
  switch (action.type) {
    case 'SET_SESSION':
      return {
        ...state,
        sessionId: action.sessionId,
        totalTopics: action.totalTopics || 0,
        department: action.department || state.department,
        departmentLabel: action.departmentLabel || state.departmentLabel,
        codingEnabled: action.codingEnabled ?? state.codingEnabled,
        codingLanguage: action.codingLanguage || state.codingLanguage,
        codingStarterCode: action.codingStarterCode ?? state.codingStarterCode,
        candidateProfile: action.candidateProfile || state.candidateProfile,
        liveCaption: 'Interview session established.',
      };

    case 'SPEAK_QUESTION': {
      const newPhase = action.phase || state.phase;
      const isCodingOn = action.codingEnabled ?? state.codingEnabled;
      const phaseToIndex = isCodingOn
        ? { INIT: 0, INTRO: 0, TECHNICAL: 1, CODING: 2, HR: 3, WRAP_UP: 4, COMPLETED: 4 }
        : { INIT: 0, INTRO: 0, TECHNICAL: 1, HR: 2, WRAP_UP: 3, COMPLETED: 3 };
      const isCodePhase = newPhase === 'CODING' && isCodingOn;
      // For coding: if text contains '\n---\n', first segment is intro line, rest is the problem
      let spokenCaption = action.text;
      let codeChallenge = state.codeChallenge;
      if (isCodePhase && action.text && action.text.includes('\n---\n')) {
        const parts = action.text.split('\n---\n');
        spokenCaption = parts[0].trim();
        codeChallenge = action.text;
      } else if (isCodePhase) {
        // AGH spoke a hint or reaction mid-coding; do not overwrite persistent problem statement!
        spokenCaption = action.text;
      }
      return {
        ...state,
        agentState: 'speaking',
        caption: spokenCaption,
        userTranscript: '',
        currentQuestion: action.text,
        codeChallenge: isCodePhase ? (action.codeChallenge || codeChallenge) : state.codeChallenge,
        codingLanguage: action.codingLanguage || state.codingLanguage,
        codingStarterCode: action.codingStarterCode !== undefined ? action.codingStarterCode : state.codingStarterCode,
        codingSampleTests: action.codingSampleTests || state.codingSampleTests,
        codingChallengeData: action.codingChallengeData || state.codingChallengeData,
        liveCaption: `AGH: ${spokenCaption}`,
        canAdvance: false,
        phase: newPhase,
        department: action.department || state.department,
        departmentLabel: action.departmentLabel || state.departmentLabel,
        codingEnabled: isCodingOn,
        pacingMode: action.pacingMode || state.pacingMode,
        slotIndex: action.slotIndex ?? state.slotIndex,
        slotSource: action.slotSource || state.slotSource,
        questionIndex: action.questionIndex ?? (state.questionIndex + 1),
        phaseIndex: phaseToIndex[newPhase] ?? state.phaseIndex,
        isCodeRunning: false,
        isTestRunning: false,
        isSubmitting: false,
        graphArchetype: action.graphArchetype || state.graphArchetype,
        graphNode: action.graphNode || state.graphNode,
        graphDepthLevel: action.graphDepthLevel ?? state.graphDepthLevel,
        candidateProfile: action.candidateProfile || state.candidateProfile,
      };
    }

    case 'START_LISTENING':
      return {
        ...state,
        agentState: 'listening',
        caption: '',          // clear spoken line, but currentQuestion stays visible
        userTranscript: '',
        liveCaption: 'Listening… speak your answer',
        canAdvance: true,
      };

    case 'UPDATE_USER_TRANSCRIPT': {
      const formatted = formatLiveTranscript(action.text);
      return {
        ...state,
        userTranscript: formatted,
        liveCaption: `You: "${formatted}"`,
      };
    }

    case 'SET_EVALUATING':
      return {
        ...state,
        agentState: 'evaluating',
        canAdvance: false,
        liveCaption: 'AI Evaluator: Scoring answer & phrasing next question...',
      };

    case 'COMPLETED':
      return {
        ...state,
        agentState: 'idle',
        phase: 'COMPLETED',
        phaseIndex: 3,
        canAdvance: false,
        liveCaption: 'Interview completed! Final report ready.',
        report: action.report || state.report,
      };

    case 'SET_ERROR':
      return {
        ...state,
        error: action.error,
        liveCaption: `Error: ${action.error}`,
        isCodeRunning: false,
      };

    case 'SET_CODE_RUNNING':
      return { ...state, isCodeRunning: true, isTestRunning: false, isSubmitting: false, codeResult: null };

    case 'SET_TEST_RUNNING':
      return { ...state, isTestRunning: true, isCodeRunning: true, codeResult: null };

    case 'SET_SUBMITTING':
      return { ...state, isSubmitting: true, isCodeRunning: true, codeResult: null };

    case 'CODE_RESULT':
      return {
        ...state,
        isCodeRunning: false,
        isTestRunning: false,
        isSubmitting: false,
        codeResult: action.result,
      };

    case 'PROCTOR_WARNING':
      return {
        ...state,
        proctorViolations: action.totalViolations ?? (state.proctorViolations + 1),
        proctorWarningMessage: action.message || 'Integrity alert: Potential external assistance or tab switch detected.',
      };

    case 'TICK':
      return { ...state, elapsed: state.elapsed + 1 };

    default:
      return state;
  }
}

/* ---------------------------------------------------------------
   useInterview Hook connected to FastAPI WebSocket & REST API
--------------------------------------------------------------- */
export function useInterview({ sessionConfig, onEnd }) {
  const [state, dispatch] = useReducer(reducer, initial);
  const [audioElement, setAudioElement] = useState(null);

  const socketRef = useRef(null);
  const timerRef = useRef(null);
  const audioPlayerRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);
  const speechRecognitionRef = useRef(null);

  /* ---- Timer ---- */
  const startTimer = useCallback(() => {
    if (!timerRef.current) {
      timerRef.current = setInterval(() => dispatch({ type: 'TICK' }), 1000);
    }
  }, []);

  const stopTimer = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  const isListeningRef = useRef(false);
  const speechRestartTimeoutRef = useRef(null);
  const autoSilenceTimerRef = useRef(null);
  const advanceInFlightRef = useRef(false);
  const advanceRef = useRef(null);

  /* ---- Start Browser Live Speech Recognition (Pipeline A: ~100ms Interim Streaming) ---- */
  const startSpeechRecognition = useCallback(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      console.warn('[LiveTranscription] Web Speech API not supported in this browser environment.');
      return;
    }

    if (!isListeningRef.current) return;

    // Clear any pending restart timeout to prevent overlapping sessions
    if (speechRestartTimeoutRef.current) {
      clearTimeout(speechRestartTimeoutRef.current);
      speechRestartTimeoutRef.current = null;
    }

    try {
      if (speechRecognitionRef.current) {
        try {
          speechRecognitionRef.current.onend = null;
          speechRecognitionRef.current.onerror = null;
          speechRecognitionRef.current.onresult = null;
          speechRecognitionRef.current.abort();
        } catch {}
        speechRecognitionRef.current = null;
      }

      const recognition = new SpeechRecognition();
      recognition.continuous = true;
      recognition.interimResults = true;
      recognition.lang = 'en-IN';
      recognition.maxAlternatives = 1;

      recognition.onstart = () => {
        console.log('🎤 [LiveTranscription] SpeechRecognition ACTIVE & listening (en-IN)');
      };

      recognition.onresult = (event) => {
        let interim = '';
        let final = '';
        for (let i = 0; i < event.results.length; ++i) {
          const item = event.results[i];
          if (item.isFinal) {
            final += item[0].transcript + ' ';
          } else {
            interim += item[0].transcript;
          }
        }
        const spokenText = (final + interim).trim();
        if (spokenText) {
          console.log('🗣️ [Live Spoken Word]:', spokenText);

          // ── 1. Real-Time Barge-In (Interruptibility) ─────────────
          // If candidate starts speaking while AI vocalizer is playing, interrupt immediately
          if (audioPlayerRef.current && !audioPlayerRef.current.paused) {
            console.log('⚡ [Barge-In] Candidate speech detected during AI vocalization. Interrupting playback.');
            try {
              audioPlayerRef.current.pause();
              audioPlayerRef.current = null;
            } catch {}
            try { window.dispatchEvent(new CustomEvent('ava:stop')); } catch { /* ignore */ }
            setAudioElement(null);
            dispatch({ type: 'START_LISTENING' });
            isListeningRef.current = true;
            if (socketRef.current?.readyState === WebSocket.OPEN) {
              socketRef.current.send(JSON.stringify({ type: 'interrupt' }));
            }
          }

          dispatch({ type: 'UPDATE_USER_TRANSCRIPT', text: spokenText });

          // ── 2. Automatic Turn-Taking VAD (Zero-Click Flow) ───────
          // Wait through ordinary pauses before treating speech as a finished answer.
          if (autoSilenceTimerRef.current) {
            clearTimeout(autoSilenceTimerRef.current);
            autoSilenceTimerRef.current = null;
          }
          if (spokenText.length >= 8 && isListeningRef.current) {
            autoSilenceTimerRef.current = setTimeout(() => {
              if (isListeningRef.current && advanceRef.current) {
                console.log('🤖 [Auto-VAD] 3s natural silence detected after answer — auto-advancing turn.');
                advanceRef.current();
              }
            }, 3000);
          }
        }
      };

      recognition.onerror = (e) => {
        console.warn('⚠️ [LiveTranscription] Notice:', e.error);
        if (e.error === 'language-not-supported' || e.error === 'service-not-allowed') {
          // Fallback to standard English if Indian English is unsupported in environment
          try {
            recognition.lang = 'en-US';
          } catch {}
        }
      };

      recognition.onend = () => {
        // Only restart if the user is still answering/listening
        if (isListeningRef.current) {
          speechRestartTimeoutRef.current = setTimeout(() => {
            if (isListeningRef.current) {
              startSpeechRecognition();
            }
          }, 100);
        }
      };

      recognition.start();
      speechRecognitionRef.current = recognition;
    } catch (srErr) {
      console.warn('[LiveTranscription] Failed to start:', srErr);
    }
  }, []);

  const interimAudioIntervalRef = useRef(null);

  /* ---- Setup Microphone MediaRecorder & Live Speech Recognition ---- */
  const startMicRecording = useCallback(async () => {
    try {
      isListeningRef.current = true;
      audioChunksRef.current = [];

      // 1. Pipeline A1: Start instant browser Web Speech recognition
      startSpeechRecognition();

      // 2. Pipeline B: Start audio stream capture
      if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
        return;
      }
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const options = (typeof MediaRecorder !== 'undefined' && MediaRecorder.isTypeSupported('audio/webm'))
        ? { mimeType: 'audio/webm' }
        : undefined;
      const mediaRecorder = new MediaRecorder(stream, options);

      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) {
          audioChunksRef.current.push(e.data);
        }
      };

      // Emit audio timeslices every 400ms
      mediaRecorder.start(400);
      mediaRecorderRef.current = mediaRecorder;

      // 3. Pipeline A2: Live Streaming Whisper over WebSocket (every 1.2s)
      if (interimAudioIntervalRef.current) {
        clearInterval(interimAudioIntervalRef.current);
      }
      interimAudioIntervalRef.current = setInterval(() => {
        if (!isListeningRef.current) return;
        if (audioChunksRef.current.length === 0) return;
        if (!socketRef.current || socketRef.current.readyState !== WebSocket.OPEN) return;

        try {
          // Cap interim payload to sliding window (WebM header + last 15 slices ~6s) to ensure fast ~80ms Whisper decoding
          const slices = audioChunksRef.current.length > 16
            ? [audioChunksRef.current[0], ...audioChunksRef.current.slice(-15)]
            : audioChunksRef.current;

          const currentBlob = new Blob(slices, { type: 'audio/webm' });
          if (currentBlob.size < 1200) return; // Skip initial empty header

          const reader = new FileReader();
          reader.onloadend = () => {
            const res = reader.result;
            if (typeof res === 'string') {
              const base64Data = res.split(',')[1];
              if (base64Data && isListeningRef.current && socketRef.current?.readyState === WebSocket.OPEN) {
                socketRef.current.send(JSON.stringify({
                  type: 'interim_audio',
                  audio_b64: base64Data
                }));
              }
            }
          };
          reader.readAsDataURL(currentBlob);
        } catch (streamErr) {
          console.debug('[LiveAudioStream] chunk skipped:', streamErr);
        }
      }, 1200);

    } catch (err) {
      console.warn('Microphone access unavailable or denied:', err);
    }
  }, [startSpeechRecognition]);

  /* ---- Stop Microphone Recording and return Audio Blob ---- */
  const stopMicRecording = useCallback(() => {
    isListeningRef.current = false;

    if (autoSilenceTimerRef.current) {
      clearTimeout(autoSilenceTimerRef.current);
      autoSilenceTimerRef.current = null;
    }

    if (interimAudioIntervalRef.current) {
      clearInterval(interimAudioIntervalRef.current);
      interimAudioIntervalRef.current = null;
    }

    if (speechRestartTimeoutRef.current) {
      clearTimeout(speechRestartTimeoutRef.current);
      speechRestartTimeoutRef.current = null;
    }

    // 1. Stop Live Speech Recognition
    if (speechRecognitionRef.current) {
      try {
        speechRecognitionRef.current.onend = null;
        speechRecognitionRef.current.onerror = null;
        speechRecognitionRef.current.onresult = null;
        speechRecognitionRef.current.stop();
      } catch {}
      speechRecognitionRef.current = null;
    }

    return new Promise((resolve) => {
      const recorder = mediaRecorderRef.current;
      if (!recorder || recorder.state === 'inactive') {
        resolve(null);
        return;
      }

      recorder.onstop = () => {
        const blob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
        recorder.stream.getTracks().forEach(track => track.stop());
        mediaRecorderRef.current = null;
        resolve(blob);
      };

      recorder.stop();
    });
  }, []);

  /* ---- Play TTS Audio ---- */
  const playQuestionAudio = useCallback((
    audioBase64,
    questionText,
    phase,
    pacingMode,
    slotIndex,
    slotSource,
    department,
    departmentLabel,
    codingEnabled,
    graphArchetype,
    graphNode,
    graphDepthLevel,
    candidateProfile,
    codingLanguage,
    codingStarterCode,
    codingSampleTests,
    codingChallengeData
  ) => {
    if (autoSilenceTimerRef.current) {
      clearTimeout(autoSilenceTimerRef.current);
      autoSilenceTimerRef.current = null;
    }

    dispatch({
      type: 'SPEAK_QUESTION',
      text: questionText,
      phase,
      pacingMode,
      slotIndex,
      slotSource,
      department,
      departmentLabel,
      codingEnabled,
      graphArchetype,
      graphNode,
      graphDepthLevel,
      candidateProfile,
      codingLanguage,
      codingStarterCode,
      codingSampleTests,
      codingChallengeData,
    });

    // Ava (docked avatar face): ask her to say the same question with her own voice and lips.
    // While Ava is live, the Kokoro audio below is muted; if she is not live, Kokoro speaks exactly as before.
    try {
      window.dispatchEvent(new CustomEvent('ava:say', { detail: { text: String(questionText || '').split('\n---\n')[0] } }));
    } catch { /* ignore */ }

    // Enable background speech listener early so barge-in can trigger even while question audio is playing
    startSpeechRecognition();

    if (audioBase64) {
      try {
        if (audioPlayerRef.current) {
          audioPlayerRef.current.pause();
        }
        const audioUrl = `data:audio/mp3;base64,${audioBase64}`;
        const audio = new Audio(audioUrl);
        audioPlayerRef.current = audio;
        audio.muted = !!window.__avaActive;   // one voice only: Ava's, when she is live
        setAudioElement(audio);

        audio.onended = () => {
          setAudioElement(null);
          dispatch({ type: 'START_LISTENING' });
          startMicRecording();
        };
        audio.onerror = (e) => {
          console.warn('[AudioPlayer] Audio playback failed fallback to listening mode:', e);
          setAudioElement(null);
          dispatch({ type: 'START_LISTENING' });
          startMicRecording();
        };

        audio.play().catch(err => {
          console.warn('[AudioPlayer] Auto-play restricted by browser, starting listening mode:', err);
          setAudioElement(null);
          dispatch({ type: 'START_LISTENING' });
          startMicRecording();
        });
      } catch (err) {
        console.error('[AudioPlayer] Error initializing audio player:', err);
        setAudioElement(null);
        dispatch({ type: 'START_LISTENING' });
        startMicRecording();
      }
    } else {
      setAudioElement(null);
      // If text-only fallback mode
      const duration = Math.max(3000, questionText.split(' ').length * 300);
      setTimeout(() => {
        dispatch({ type: 'START_LISTENING' });
        startMicRecording();
      }, duration);
    }
  }, [startMicRecording, startSpeechRecognition]);

  /* ---- Connect WebSocket Gateway ---- */
  const connectWebSocket = useCallback((sessionId) => {
    const wsUrl = `${WS_BASE_URL}/ws/interview/${sessionId}`;
    
    console.log(`🔌 Connecting WebSocket: ${wsUrl}`);
    const ws = new WebSocket(wsUrl);
    socketRef.current = ws;

    ws.onopen = () => {
      console.log('✅ Connected to Interview WebSocket Gateway');
      startTimer();
      // Send ready signal to backend to initiate turn 1
      ws.send(JSON.stringify({ type: 'ready_signal' }));
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        console.log('📩 WebSocket Message Received:', data);

        if (data.type === 'question') {
          advanceInFlightRef.current = false;
          playQuestionAudio(
            data.audio_base64,
            data.question,
            data.phase,
            data.pacing_mode,
            data.slot_index,
            data.slot_source,
            data.department,
            data.department_label,
            data.coding_enabled,
            data.graph_archetype,
            data.graph_node,
            data.graph_depth_level,
            data.candidate_profile,
            data.coding_language,
            data.coding_starter_code,
            data.coding_sample_tests,
            data.coding_challenge_data
          );
        } else if (data.type === 'user_transcription') {
          if (data.text) {
            dispatch({ type: 'UPDATE_USER_TRANSCRIPT', text: data.text });
          }
        } else if (data.type === 'reconnected') {
          advanceInFlightRef.current = false;
          console.log('🔄 Reconnected to active session:', data);
          if (data.question) {
            playQuestionAudio(
              data.audio_base64,
              data.question,
              data.phase,
              data.pacing_mode,
              data.slot_index,
              data.slot_source,
              data.department,
              data.department_label,
              data.coding_enabled,
              data.graph_archetype,
              data.graph_node,
              data.graph_depth_level,
              data.candidate_profile,
              data.coding_language,
              data.coding_starter_code,
              data.coding_sample_tests,
              data.coding_challenge_data
            );
          } else {
            startMicRecording();
          }
        } else if (data.type === 'completed') {
          advanceInFlightRef.current = false;
          stopTimer();
          if (data.closing_text) {
            playQuestionAudio(data.audio_base64, data.closing_text);
          }
          dispatch({ type: 'COMPLETED', report: data.report });
        } else if (data.type === 'status') {
          dispatch({ type: 'SET_EVALUATING' });
        } else if (data.type === 'code_result') {
          dispatch({ type: 'CODE_RESULT', result: data });
        } else if (data.type === 'proctor_warning') {
          console.warn('🚨 Proctor Telemetry Warning:', data);
          dispatch({
            type: 'PROCTOR_WARNING',
            message: data.message,
            totalViolations: data.total_violations,
          });
        } else if (data.type === 'error') {
          advanceInFlightRef.current = false;
          dispatch({ type: 'SET_ERROR', error: data.message });
        }
      } catch (err) {
        console.error('Error handling WebSocket message:', err);
      }
    };

    ws.onerror = (err) => {
      console.error('WebSocket Error:', err);
      dispatch({ type: 'SET_ERROR', error: 'WebSocket connection error' });
    };

    ws.onclose = () => {
      console.log('🔒 WebSocket disconnected');
    };
  }, [playQuestionAudio, startMicRecording, startTimer, stopTimer]);

  /* ---- Initialize Interview Session ---- */
  const start = useCallback(async () => {
    try {
      dispatch({ type: 'SET_EVALUATING' });
      const role = sessionConfig.role || 'Software Engineer';
      const domain = sessionConfig.domain || resolveDomain(role);

      const formData = new FormData();
      formData.append('username', sessionConfig.name || 'Candidate');
      formData.append('role', role);
      formData.append('domain', domain);
      if (sessionConfig.department) {
        formData.append('department', sessionConfig.department);
      }
      formData.append('self_intro_text', sessionConfig.self_intro_text || '');
      
      if (sessionConfig.file) {
        formData.append('file', sessionConfig.file);
      }

      const res = await fetch(`${API_BASE_URL}/api/interview/start`, {
        method: 'POST',
        body: formData,
      });

      if (!res.ok) {
        throw new Error(`Failed to start interview: ${res.statusText}`);
      }

      const data = await res.json();
      console.log('🚀 Interview Session Initialized:', data);

      dispatch({
        type: 'SET_SESSION',
        sessionId: data.sessionId,
        totalTopics: data.total_topics_queued,
        department: data.department,
        departmentLabel: data.department_label,
        codingEnabled: data.coding_enabled,
        candidateProfile: data.candidate_profile,
      });

      connectWebSocket(data.sessionId);

    } catch (err) {
      console.error('Failed to start interview session:', err);
      dispatch({ type: 'SET_ERROR', error: err.message });
    }
  }, [sessionConfig, connectWebSocket]);

  /* ---- Send Explicit Ready Signal ---- */
  const sendReadySignal = useCallback(() => {
    if (socketRef.current && socketRef.current.readyState === WebSocket.OPEN) {
      console.log('🟢 Sending ready_signal to backend');
      socketRef.current.send(JSON.stringify({ type: 'ready_signal' }));
    }
  }, []);

  /* ---- Advance / Submit Answer ---- */
  const advance = useCallback(async (manualAnswerText = null) => {
    if (autoSilenceTimerRef.current) {
      clearTimeout(autoSilenceTimerRef.current);
      autoSilenceTimerRef.current = null;
    }

    if (advanceInFlightRef.current) return;
    if (!socketRef.current || socketRef.current.readyState !== WebSocket.OPEN) {
      console.warn('WebSocket not connected');
      return;
    }

    advanceInFlightRef.current = true;
    dispatch({ type: 'SET_EVALUATING' });

    try {
      // 1. Get audio blob from recording
      const audioBlob = await stopMicRecording();
      const socket = socketRef.current;
      if (!socket || socket.readyState !== WebSocket.OPEN) {
        advanceInFlightRef.current = false;
        console.warn('WebSocket disconnected before the answer could be submitted');
        return;
      }

      // 2. Send answer payload over WebSocket
      if (manualAnswerText && manualAnswerText.trim()) {
        socket.send(JSON.stringify({ answer_text: manualAnswerText.trim() }));
      } else if (audioBlob && audioBlob.size > 0) {
        socket.send(audioBlob);
      } else {
        socket.send(JSON.stringify({ answer_text: "[Candidate completed turn]" }));
      }
    } catch (err) {
      advanceInFlightRef.current = false;
      console.error('Failed to submit candidate answer:', err);
      dispatch({ type: 'SET_ERROR', error: err.message });
    }

  }, [stopMicRecording]);

  advanceRef.current = advance;

  /* ---- Run Code (Sample Tests Sandbox) ---- */
  const runCode = useCallback((code, language) => {
    if (!socketRef.current || socketRef.current.readyState !== WebSocket.OPEN) {
      console.warn('WebSocket not connected');
      return;
    }
    dispatch({ type: 'SET_TEST_RUNNING' });
    socketRef.current.send(JSON.stringify({ type: 'code_run', code, language }));
  }, []);

  /* ---- Submit Code (Final Evaluation & Score) ---- */
  const submitCode = useCallback((code, language) => {
    if (!socketRef.current || socketRef.current.readyState !== WebSocket.OPEN) {
      console.warn('WebSocket not connected');
      return;
    }
    dispatch({ type: 'SET_SUBMITTING' });
    socketRef.current.send(JSON.stringify({ type: 'code_submission', code, language }));
  }, []);

  /* ---- Request Coding Hint (Zero Penalty Guidance) ---- */
  const requestHint = useCallback((code) => {
    if (!socketRef.current || socketRef.current.readyState !== WebSocket.OPEN) {
      console.warn('WebSocket not connected');
      return;
    }
    dispatch({ type: 'SET_EVALUATING' });
    socketRef.current.send(JSON.stringify({ type: 'request_hint', code }));
  }, []);

  /* ---- Send Proctor Telemetry Event ---- */
  const sendProctorEvent = useCallback((event, details = {}) => {
    if (socketRef.current && socketRef.current.readyState === WebSocket.OPEN) {
      socketRef.current.send(JSON.stringify({ type: 'proctor_event', event, details }));
    }
  }, []);

  /* ---- Skip Question / Slot ---- */
  const skipSlot = useCallback(() => {
    stopMicRecording();
    if (socketRef.current && socketRef.current.readyState === WebSocket.OPEN) {
      console.log('⏭ Candidate clicked Skip Question');
      dispatch({ type: 'SET_EVALUATING' });
      socketRef.current.send(JSON.stringify({ type: 'skip_slot' }));
    }
  }, [stopMicRecording]);

  /* ---- End Interview Manually (Sends end_requested signal) ---- */
  const endInterview = useCallback(() => {
    stopMicRecording();
    if (socketRef.current && socketRef.current.readyState === WebSocket.OPEN) {
      console.log('🛑 Sending end_requested signal to backend');
      dispatch({ type: 'SET_EVALUATING' });
      socketRef.current.send(JSON.stringify({ type: 'end_requested' }));
    } else {
      stopTimer();
      onEnd?.();
    }
  }, [stopMicRecording, stopTimer, onEnd]);

  /* ---- Cleanup ---- */
  useEffect(() => {
    return () => {
      stopTimer();
      stopMicRecording();
      if (socketRef.current) {
        socketRef.current.close();
      }
      if (audioPlayerRef.current) {
        audioPlayerRef.current.pause();
      }
    };
  }, [stopTimer, stopMicRecording]);

  const phases = useMemo(() => {
    if (state.codingEnabled === false) {
      return [
        { id: 'intro', label: 'Resume & Setup' },
        { id: 'technical', label: 'Technical Phase' },
        { id: 'hr', label: 'HR Behavioral' },
        { id: 'feedback', label: 'Report' },
      ];
    }
    return [
      { id: 'intro', label: 'Resume & Setup' },
      { id: 'technical', label: 'Technical Phase' },
      { id: 'coding', label: 'Coding Challenge' },
      { id: 'hr', label: 'HR Behavioral' },
      { id: 'feedback', label: 'Report' },
    ];
  }, [state.codingEnabled]);

  return {
    ...state,
    phases,
    audioElement,
    start,
    advance,
    skipSlot,
    runCode,
    submitCode,
    requestHint,
    sendProctorEvent,
    endInterview,
  };
}
