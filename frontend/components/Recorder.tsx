import { useEffect, useRef, useState } from "react";
import {
  Mic,
  Upload,
  Square,
  Trash2,
  GitCompareArrows,
  LoaderCircle,
} from "lucide-react";

export default function Recorder({
  busy,
  locked,
  lock,
  submit,
  onDraft,
  max,
}: {
  busy: boolean;
  locked: boolean;
  lock: (on: boolean) => void;
  submit: (file: File) => void;
  onDraft: () => void;
  max: number;
}) {
  const [file, setFile] = useState<File>(),
    [url, setUrl] = useState(""),
    [error, setError] = useState(""),
    [secs, setSecs] = useState(0),
    [recording, setRecording] = useState(false);
  const input = useRef<HTMLInputElement>(null),
    rec = useRef<MediaRecorder | null>(null),
    meter = useRef<HTMLCanvasElement>(null);
  useEffect(
    () => () => {
      rec.current?.stream.getTracks().forEach((t) => t.stop());
    },
    [],
  );
  useEffect(() => {
    return () => URL.revokeObjectURL(url);
  }, [url]);
  function choose(f?: File) {
    onDraft();
    setFile(undefined);
    setUrl("");
    setSecs(0);
    setError("");
    if (!f) return;
    if (!/\.(wav|mp3|webm)$/i.test(f.name) || !f.size || f.size > max)
      return setError(
        "Choose nonempty WAV, MP3 or WebM within the size limit.",
      );
    setUrl(URL.createObjectURL(f));
    setFile(f);
  }
  async function start() {
    lock(true);
    choose();
    setSecs(0);
    let stream: MediaStream | undefined;
    try {
      if (
        !navigator.mediaDevices ||
        !window.MediaRecorder ||
        !MediaRecorder.isTypeSupported("audio/webm")
      )
        throw Error();
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const m = new MediaRecorder(stream, { mimeType: "audio/webm" }),
        parts: Blob[] = [];
      rec.current = m;
      const ctx = new AudioContext(),
        an = ctx.createAnalyser();
      ctx.createMediaStreamSource(stream).connect(an);
      an.fftSize = 256;
      const samples = new Uint8Array(an.fftSize);
      const begin = Date.now();
      let size = 0;
      m.ondataavailable = (e) => {
        parts.push(e.data);
        size += e.data.size;
        if (size > max && m.state === "recording") m.stop();
      };
      m.onstop = () => {
        clearInterval(timer);
        m.stream.getTracks().forEach((t) => t.stop());
        void ctx.close();
        setRecording(false);
        lock(false);
        choose(new File(parts, "Recording.webm", { type: "audio/webm" }));
      };
      m.start(500);
      setRecording(true);
      const timer = setInterval(() => {
        setSecs(Math.floor((Date.now() - begin) / 1000));
        const g = meter.current?.getContext("2d");
        if (!g) return;
        an.getByteTimeDomainData(samples);
        g.clearRect(0, 0, 256, 44);
        g.strokeStyle = "#70ccff";
        g.beginPath();
        samples.forEach((s, i) => g.lineTo(i, 22 + (s - 128) * 0.35));
        g.stroke();
      }, 60);
    } catch {
      stream?.getTracks().forEach((t) => t.stop());
      setError(
        "Microphone unavailable. Allow access in Chrome or upload a file.",
      );
      lock(false);
    }
  }
  return (
    <section className="card capture">
      <h2>
        <Mic />
        Voice input
      </h2>
      <div className="studio">
        {!recording && (
          <svg
            aria-hidden="true"
            viewBox="0 0 700 180"
            preserveAspectRatio="none"
          >
            {Array.from({ length: 28 }, (_, i) => (
              <path
                key={i}
                fill="none"
                stroke={i % 3 ? "#357bff" : "#54beff"}
                opacity={0.24 + i * 0.009}
                strokeWidth=".8"
                d={`M-10 ${110 + i} C110 ${-90 + i * 6} 138 ${205 - i * 5} 262 ${98 + i} S445 ${15 + i * 4} 535 ${95 - i * 2} S660 ${210 - i * 6} 720 ${32 + i * 3}`}
              />
            ))}
          </svg>
        )}
        {recording && <canvas ref={meter} width="256" height="44" />}
        {file ? (
          <>
            <span className="truncate max-w-[85%]">{file.name}</span>
            <audio controls src={url} aria-label="Audio preview" />
            <button className="remove" disabled={busy} onClick={() => choose()}>
              <Trash2 />
              Remove audio
            </button>
          </>
        ) : (
          <>
            <button
              disabled={busy || (locked && !recording)}
              aria-label={recording ? "Stop recording" : "Start recording"}
              className={recording ? "mic red" : "mic"}
              onClick={() => (recording ? rec.current?.stop() : start())}
            >
              {recording ? <Square fill="white" /> : <Mic />}
            </button>
            <strong>
              {String(Math.floor(secs / 60)).padStart(2, "0")}:
              {String(secs % 60).padStart(2, "0")}
            </strong>
            <span>{recording ? "Tap to stop" : "Tap to record"}</span>
          </>
        )}
      </div>
      <div className="flex gap-3 actions">
        <input
          hidden
          ref={input}
          type="file"
          accept=".mp3,.wav,.webm"
          onChange={(e) => {
            choose(e.target.files?.[0]);
            e.target.value = "";
          }}
        />
        <button
          disabled={busy || locked}
          onClick={() => input.current?.click()}
        >
          <Upload />
          Upload audio
        </button>
        <button
          className="primary grow"
          disabled={!file || busy || locked}
          onClick={() => file && submit(file)}
        >
          {busy ? (
            <>
              <LoaderCircle className="animate-spin" />
              Processing…
            </>
          ) : (
            <>
              <GitCompareArrows />
              Process and compare
            </>
          )}
        </button>
      </div>
      {busy && <progress aria-label="Processing" className="w-full" />}
      <small>
        WAV, MP3 or WebM · Up to {+(max / 1048576).toFixed(2)} MB · English and
        Urdu
      </small>
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
