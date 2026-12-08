"use client";

import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/input";
import { api, apiErrorMessage, getWsBaseUrl, TOKEN_STORAGE_KEY } from "@/lib/api-client";
import type {
  InterviewDetailResponse,
  InterviewQuestionRead,
  InterviewSessionTurnResponse,
  JobDescriptionRead,
  ResumeRead,
} from "@/types/api";
import { Mic, MicOff, Pause, Play, Send, Square, Volume2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

const INTERVIEW_TYPES = [
  { id: "hr", label: "HR" },
  { id: "technical", label: "Technical" },
  { id: "resume", label: "Resume-based" },
  { id: "job_specific", label: "Job-specific" },
] as const;

type SpeechRecognitionCtor = new () => {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: (() => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
};

export default function InterviewPage() {
  const router = useRouter();
  const [jobs, setJobs] = useState<JobDescriptionRead[]>([]);
  const [resumes, setResumes] = useState<ResumeRead[]>([]);
  const [jobId, setJobId] = useState("");
  const [resumeId, setResumeId] = useState("");
  const [type, setType] = useState<(typeof INTERVIEW_TYPES)[number]["id"]>("technical");
  const [mode, setMode] = useState<"text" | "voice">("text");
  const [consent, setConsent] = useState(false);

  const [session, setSession] = useState<InterviewDetailResponse | null>(null);
  const [activeIndex, setActiveIndex] = useState(0);
  const [answerText, setAnswerText] = useState("");
  const [paused, setPaused] = useState(false);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const [evaluating, setEvaluating] = useState(false);
  const [micActive, setMicActive] = useState(false);
  const [aiSpeaking, setAiSpeaking] = useState(false);
  const [studentSpeaking, setStudentSpeaking] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState("Not in session");
  const [liveAiNote, setLiveAiNote] = useState<string | null>(null);
  const [bars, setBars] = useState<number[]>(() => Array.from({ length: 24 }, () => 14));
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const geminiLiveRef = useRef(false);
  const streamRef = useRef<MediaStream | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const playbackCtxRef = useRef<AudioContext | null>(null);
  const nextPlayTimeRef = useRef(0);
  const processorRef = useRef<ScriptProcessorNode | null>(null);
  const rafRef = useRef<number | null>(null);
  const recognitionRef = useRef<InstanceType<SpeechRecognitionCtor> | null>(null);

  useEffect(() => {
    Promise.all([api.get<JobDescriptionRead[]>("/api/v1/jobs"), api.get<ResumeRead[]>("/api/v1/resume/history")])
      .then(([jRes, rRes]) => {
        setJobs(jRes.data);
        setResumes(rRes.data);
        if (jRes.data[0]) setJobId(jRes.data[0].id);
        if (rRes.data[0]) setResumeId(rRes.data[0].id);
      })
      .catch(() => {});
  }, []);

  const cleanupMedia = useCallback(() => {
    if (rafRef.current != null) cancelAnimationFrame(rafRef.current);
    rafRef.current = null;
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {}
      recognitionRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    if (processorRef.current) {
      try {
        processorRef.current.disconnect();
      } catch {}
      processorRef.current = null;
    }
    if (audioCtxRef.current) {
      audioCtxRef.current.close().catch(() => {});
      audioCtxRef.current = null;
    }
    if (playbackCtxRef.current) {
      playbackCtxRef.current.close().catch(() => {});
      playbackCtxRef.current = null;
    }
    nextPlayTimeRef.current = 0;
    geminiLiveRef.current = false;
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    if (wsRef.current) {
      try {
        wsRef.current.send(JSON.stringify({ type: "close" }));
        wsRef.current.close();
      } catch {}
      wsRef.current = null;
    }
    setMicActive(false);
    setStudentSpeaking(false);
    setAiSpeaking(false);
  }, []);

  useEffect(() => {
    return () => {
      cleanupMedia();
    };
  }, [cleanupMedia]);

  // Interview timer
  useEffect(() => {
    if (!session || paused) return;
    const id = window.setInterval(() => {
      setElapsedSeconds((prev) => prev + 1);
    }, 1000);
    return () => window.clearInterval(id);
  }, [session, paused]);

  const playPcm24kChunk = useCallback((base64Pcm: string) => {
    try {
      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (!playbackCtxRef.current) {
        playbackCtxRef.current = new AudioCtx({ sampleRate: 24000 });
        nextPlayTimeRef.current = playbackCtxRef.current.currentTime;
      }
      const ctx = playbackCtxRef.current;
      const bin = window.atob(base64Pcm);
      const bytes = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      const int16 = new Int16Array(bytes.buffer);
      const float32 = new Float32Array(int16.length);
      for (let i = 0; i < int16.length; i++) float32[i] = int16[i] / 32768;

      const buffer = ctx.createBuffer(1, float32.length, 24000);
      buffer.copyToChannel(float32, 0);
      const src = ctx.createBufferSource();
      src.buffer = buffer;
      src.connect(ctx.destination);
      const startAt = Math.max(ctx.currentTime, nextPlayTimeRef.current);
      src.start(startAt);
      nextPlayTimeRef.current = startAt + buffer.duration;
      setAiSpeaking(true);
      src.onended = () => {
        if (playbackCtxRef.current && playbackCtxRef.current.currentTime >= nextPlayTimeRef.current - 0.05) {
          setAiSpeaking(false);
        }
      };
    } catch {}
  }, []);

  const speakPrompt = useCallback((prompt: string) => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(prompt);
    utter.rate = 1.0;
    utter.onstart = () => setAiSpeaking(true);
    utter.onend = () => setAiSpeaking(false);
    utter.onerror = () => setAiSpeaking(false);
    window.speechSynthesis.speak(utter);
  }, []);

  const startMicrophone = useCallback(async () => {
    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      setErrorMsg("Microphone API unavailable in this browser; use the text fallback below.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      setMicActive(true);

      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      const ctx = new AudioCtx();
      audioCtxRef.current = ctx;
      const source = ctx.createMediaStreamSource(stream);
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 64;
      source.connect(analyser);

      // Stream 16kHz 16-bit PCM chunks when Gemini Live WebSocket is active
      const processor = ctx.createScriptProcessor(4096, 1, 1);
      processorRef.current = processor;
      source.connect(processor);
      processor.connect(ctx.destination);
      processor.onaudioprocess = (ev) => {
        if (!geminiLiveRef.current || !wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
        const input = ev.inputBuffer.getChannelData(0);
        const ratio = ctx.sampleRate / 16000;
        const outLen = Math.floor(input.length / ratio);
        const pcm = new Int16Array(outLen);
        for (let i = 0; i < outLen; i++) {
          const sample = Math.max(-1, Math.min(1, input[Math.floor(i * ratio)] ?? 0));
          pcm[i] = sample < 0 ? sample * 0x8000 : sample * 0x7fff;
        }
        const bytes = new Uint8Array(pcm.buffer);
        let bin = "";
        for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
        wsRef.current.send(JSON.stringify({ type: "audio", data: window.btoa(bin) }));
      };

      const dataArray = new Uint8Array(analyser.frequencyBinCount);
      const tick = () => {
        analyser.getByteFrequencyData(dataArray);
        const nextBars = Array.from({ length: 24 }, (_, idx) => {
          const val = dataArray[idx % dataArray.length] ?? 0;
          return Math.max(10, Math.min(60, Math.round(10 + (val / 255) * 50)));
        });
        const avg = dataArray.reduce((a, b) => a + b, 0) / Math.max(1, dataArray.length);
        setStudentSpeaking(avg > 18);
        setBars(nextBars);
        rafRef.current = requestAnimationFrame(tick);
      };
      rafRef.current = requestAnimationFrame(tick);

      const win = window as unknown as {
        SpeechRecognition?: SpeechRecognitionCtor;
        webkitSpeechRecognition?: SpeechRecognitionCtor;
      };
      const Recognition = win.SpeechRecognition || win.webkitSpeechRecognition;
      if (Recognition) {
        const rec = new Recognition();
        rec.continuous = true;
        rec.interimResults = true;
        rec.lang = "en-US";
        rec.onresult = (event) => {
          let transcript = "";
          for (let i = 0; i < event.results.length; i++) {
            transcript += event.results[i][0].transcript + " ";
          }
          setAnswerText(transcript.trim());
        };
        rec.onerror = () => {};
        rec.start();
        recognitionRef.current = rec;
      }
    } catch {
      setErrorMsg("Microphone permission denied or unavailable. Text fallback remains active.");
      setMicActive(false);
    }
  }, []);

  async function startSession() {
    setErrorMsg(null);
    if (mode === "voice" && !consent) {
      setErrorMsg("Please check the audio consent box before starting a voice interview.");
      return;
    }
    try {
      const res = await api.post<InterviewDetailResponse>("/api/v1/interview/start", {
        interview_type: type,
        mode,
        consent_audio: consent,
        job_description_id: jobId || null,
        resume_id: resumeId || null,
      });
      setSession(res.data);
      setActiveIndex(0);
      setElapsedSeconds(0);
      setPaused(false);
      setAnswerText("");

      const firstQ = res.data.questions[0];
      if (mode === "voice") {
        setConnectionStatus(res.data.gemini_configured ? "Connecting Gemini Live…" : "Voice active (Browser Speech)");
        setLiveAiNote(null);
        const token = window.localStorage.getItem(TOKEN_STORAGE_KEY) ?? "";
        if (res.data.live_ws_url && token) {
          const ws = new WebSocket(
            `${getWsBaseUrl()}${res.data.live_ws_url}?token=${encodeURIComponent(token)}&modality=audio`,
          );
          wsRef.current = ws;
          ws.onmessage = (ev) => {
            try {
              const msg = JSON.parse(ev.data);
              if (msg.type === "status") {
                geminiLiveRef.current = Boolean(msg.gemini_live);
                setConnectionStatus(
                  msg.gemini_live ? `Gemini Live (${msg.model ?? "live"})` : "Voice active (Browser Speech)",
                );
                if (msg.gemini_live && firstQ) {
                  ws.send(
                    JSON.stringify({
                      type: "text",
                      text: `Please greet the candidate briefly and ask this opening question: ${firstQ.prompt}`,
                    }),
                  );
                }
              } else if (msg.type === "ai_audio" && msg.data) {
                playPcm24kChunk(String(msg.data));
              } else if (msg.type === "ai_text" && msg.text) {
                setLiveAiNote((prev) => ((prev ?? "") + " " + String(msg.text)).trim());
              } else if (msg.type === "user_transcript" && msg.text) {
                setAnswerText((prev) => ((prev ? prev + " " : "") + String(msg.text)).trim());
              } else if (msg.type === "turn_complete") {
                setAiSpeaking(false);
              }
            } catch {}
          };
          ws.onerror = () => {
            geminiLiveRef.current = false;
            setConnectionStatus("Voice active (Text/Speech Fallback)");
          };
        }
        await startMicrophone();
        if (firstQ && !res.data.gemini_configured) speakPrompt(firstQ.prompt);
      } else {
        setConnectionStatus("Text session active");
      }
    } catch (err) {
      setErrorMsg(apiErrorMessage(err));
    }
  }

  function togglePause() {
    if (!session) return;
    if (!paused) {
      setPaused(true);
      if (typeof window !== "undefined" && "speechSynthesis" in window) {
        window.speechSynthesis.pause();
      }
      if (recognitionRef.current) {
        try {
          recognitionRef.current.stop();
        } catch {}
      }
    } else {
      setPaused(false);
      if (typeof window !== "undefined" && "speechSynthesis" in window) {
        window.speechSynthesis.resume();
      }
      if (mode === "voice" && micActive && recognitionRef.current) {
        try {
          recognitionRef.current.start();
        } catch {}
      }
    }
  }

  const currentQuestion: InterviewQuestionRead | undefined = session?.questions[activeIndex];

  async function submitAnswer() {
    if (!session || !currentQuestion || !answerText.trim()) return;
    setSubmitting(true);
    setErrorMsg(null);
    try {
      const res = await api.post<InterviewSessionTurnResponse>("/api/v1/interview/session", {
        interview_id: session.interview.id,
        question_id: currentQuestion.id,
        answer_text: answerText.trim(),
        duration_seconds: elapsedSeconds,
        audio_retained: false,
        request_followup: session.questions.length < 5,
      });

      const updatedQuestions = [...session.questions];
      if (res.data.followup_question) {
        updatedQuestions.push(res.data.followup_question);
      }
      setSession({
        ...session,
        questions: updatedQuestions,
        answers: [...session.answers, res.data.answer],
      });
      setAnswerText("");

      const nextIdx = activeIndex + 1;
      if (nextIdx < updatedQuestions.length) {
        setActiveIndex(nextIdx);
        if (mode === "voice") {
          speakPrompt(updatedQuestions[nextIdx].prompt);
        }
      }
    } catch (err) {
      setErrorMsg(apiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  async function endAndEvaluate() {
    if (!session) return;
    setEvaluating(true);
    setErrorMsg(null);
    try {
      // Save current non-empty draft before evaluating
      if (currentQuestion && answerText.trim()) {
        await api.post("/api/v1/interview/session", {
          interview_id: session.interview.id,
          question_id: currentQuestion.id,
          answer_text: answerText.trim(),
          duration_seconds: elapsedSeconds,
          audio_retained: false,
          request_followup: false,
        });
      }
      await api.post("/api/v1/interview/evaluate", { interview_id: session.interview.id });
      cleanupMedia();
      router.push(`/interview/results?id=${session.interview.id}`);
    } catch (err) {
      setErrorMsg(apiErrorMessage(err));
      setEvaluating(false);
    }
  }

  const mm = String(Math.floor(elapsedSeconds / 60)).padStart(2, "0");
  const ss = String(elapsedSeconds % 60).padStart(2, "0");

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Interview"
        title="AI voice & text mock interview"
        description="Practice HR, technical, resume-based, or job-specific interviews with adaptive follow-up questions and 5-criterion rubric evaluation."
      />

      {!session ? (
        <Card>
          <CardHeader>
            <CardTitle>Configure session</CardTitle>
          </CardHeader>
          <CardContent className="space-y-5">
            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs text-slate-400">Target job description (optional)</label>
                <select
                  value={jobId}
                  onChange={(e) => setJobId(e.target.value)}
                  className="w-full rounded-2xl border border-white/15 bg-[#091426] px-3 py-2 text-sm text-white"
                >
                  <option value="">General placement role</option>
                  {jobs.map((j) => (
                    <option key={j.id} value={j.id}>
                      {j.title}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs text-slate-400">Resume context (optional)</label>
                <select
                  value={resumeId}
                  onChange={(e) => setResumeId(e.target.value)}
                  className="w-full rounded-2xl border border-white/15 bg-[#091426] px-3 py-2 text-sm text-white"
                >
                  <option value="">No specific resume</option>
                  {resumes.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.original_filename}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <p className="mb-2 text-xs text-slate-400">Interview type</p>
              <div className="flex flex-wrap gap-2">
                {INTERVIEW_TYPES.map((item) => (
                  <Button
                    key={item.id}
                    type="button"
                    variant={type === item.id ? "default" : "secondary"}
                    onClick={() => setType(item.id)}
                  >
                    {item.label}
                  </Button>
                ))}
              </div>
            </div>

            <div>
              <p className="mb-2 text-xs text-slate-400">Mode</p>
              <div className="flex gap-2">
                <Button type="button" variant={mode === "text" ? "default" : "secondary"} onClick={() => setMode("text")}>
                  Text mode
                </Button>
                <Button type="button" variant={mode === "voice" ? "default" : "secondary"} onClick={() => setMode("voice")}>
                  Voice mode (Mic + AI Speech)
                </Button>
              </div>
            </div>

            <label className="flex items-start gap-3 text-sm text-slate-300">
              <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
              I consent to microphone access for live voice interview interaction. Transcripts are stored in my account; raw audio is not saved to disk.
            </label>

            <Button type="button" onClick={startSession}>
              <Mic className="h-4 w-4" /> Start mock interview
            </Button>
            {errorMsg ? <p className="text-sm text-rose-200">{errorMsg}</p> : null}
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Badge>{connectionStatus}</Badge>
                <Badge>
                  Question {activeIndex + 1} / {session.questions.length}
                </Badge>
                {aiSpeaking ? (
                  <Badge>
                    <Volume2 className="mr-1 inline h-3 w-3" /> AI speaking
                  </Badge>
                ) : null}
                {studentSpeaking ? <Badge>Student speaking</Badge> : null}
              </div>
              <span className="font-mono text-sm text-teal-200">
                {mm}:{ss} {paused ? "(Paused)" : ""}
              </span>
            </div>
          </CardHeader>
          <CardContent className="space-y-5">
            <div className="flex h-16 items-end gap-1" aria-hidden>
              {bars.map((height, index) => (
                <span
                  key={index}
                  className="w-1.5 rounded-full bg-gradient-to-t from-sky-400 to-teal-300 transition-all duration-75"
                  style={{ height: `${height}px` }}
                />
              ))}
            </div>

            <div className="rounded-2xl border border-white/15 bg-white/5 p-5">
              <p className="text-xs uppercase tracking-wider text-sky-300">
                Interviewer prompt ({currentQuestion?.category ?? type})
              </p>
              <p className="mt-2 font-display text-xl leading-snug text-white">
                {currentQuestion?.prompt ?? "All questions completed. Click End & Evaluate."}
              </p>
              {liveAiNote ? (
                <p className="mt-3 text-xs text-teal-200">Gemini Live audio transcript: {liveAiNote}</p>
              ) : null}
            </div>

            <div>
              <label className="mb-1 block text-xs text-slate-400">
                {mode === "voice" ? "Live voice transcript / text fallback" : "Your answer"}
              </label>
              <Textarea
                rows={5}
                value={answerText}
                onChange={(e) => setAnswerText(e.target.value)}
                disabled={paused}
                placeholder="Speak into your microphone or type your structured answer here..."
              />
            </div>

            <div className="flex flex-wrap gap-2">
              <Button type="button" onClick={submitAnswer} disabled={submitting || paused || !answerText.trim()}>
                <Send className="h-4 w-4" /> {submitting ? "Submitting…" : "Submit & next question"}
              </Button>
              {mode === "voice" ? (
                <Button
                  type="button"
                  variant="secondary"
                  onClick={() => (micActive ? cleanupMedia() : void startMicrophone())}
                >
                  {micActive ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
                  {micActive ? "Mute mic" : "Enable mic"}
                </Button>
              ) : null}
              <Button type="button" variant="secondary" onClick={togglePause}>
                {paused ? <Play className="h-4 w-4" /> : <Pause className="h-4 w-4" />}
                {paused ? "Resume" : "Pause"}
              </Button>
              <Button type="button" variant="secondary" onClick={endAndEvaluate} disabled={evaluating}>
                <Square className="h-4 w-4" /> {evaluating ? "Evaluating…" : "End & evaluate"}
              </Button>
            </div>

            {errorMsg ? <p className="text-sm text-rose-200">{errorMsg}</p> : null}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
