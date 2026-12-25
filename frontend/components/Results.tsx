import { Layers, AudioLines, ArrowRight, ShieldCheck } from "lucide-react";
import { type Run, type Context, pretty, money, describe } from "../lib/api";

export function Json({
  value,
  title = "Structured JSON",
}: {
  value: unknown;
  title?: string;
}) {
  return (
    <details>
      <summary>{title}</summary>
      <pre>{JSON.stringify(value, null, 2)}</pre>
    </details>
  );
}
export function Results({
  run,
  c,
  confirm,
  disabled,
}: {
  run?: Run;
  c: Context;
  confirm: (id: string) => void;
  disabled: boolean;
}) {
  return (
    <div className="pair">
      {(["baseline", "enhanced"] as const).map((key, i) => {
        const r = run?.[key],
          t = r?.transaction;
        return (
          <section key={key} className={"card result " + (i ? "enhanced" : "")}>
            <h2>
              <i>{i ? <AudioLines /> : <Layers />}</i>
              {i ? "VoiceFix Enhanced" : "Standard AI"} Pipeline
            </h2>
            {!r ? (
              <>
                <p>
                  {i
                    ? "Reviews uncertain details with a second pass when needed."
                    : "Transcribes, extracts the request and checks business rules."}
                </p>
                <div className="steps">
                  {(i
                    ? ["Shared input", "Adaptive review", "Validate"]
                    : ["Transcribe", "Extract", "Validate"]
                  ).map((step, n) => (
                    <span key={step}>
                      {n > 0 && <ArrowRight />}
                      {step}
                    </span>
                  ))}
                </div>
              </>
            ) : (
              <>
                <div className="line">
                  <b className={"status " + r.status}>{pretty(r.status)}</b>
                  {r.order_status}
                </div>
                <label>
                  {r.routing_reason === "Customer correction"
                    ? "Customer correction"
                    : "Initial transcription"}
                </label>
                <p dir="auto">{r.transcript || "No transcript returned"}</p>
                {r.alternative && (
                  <>
                    <label>Alternative transcription</label>
                    <p dir="auto">{r.alternative}</p>
                  </>
                )}
                {t && (
                  <>
                    <div className="line">
                      <b>{pretty(t.intent)}</b>
                      {t.order_id}
                    </div>
                    {t.items.map((x, j) => (
                      <p key={j}>{describe(c, x)}</p>
                    ))}
                    {t.excluded_order_ids.length > 0 && (
                      <p>Excluded · {t.excluded_order_ids.join(", ")}</p>
                    )}
                  </>
                )}
                <p className="route">{r.routing_reason}</p>
                {Boolean(i) && run && r.calls.length > 2 && (
                  <p>
                    <b>Review triggered by</b>{" "}
                    {run.baseline.ambiguities.join(" · ")}
                  </p>
                )}
                {Boolean(i) && run && (
                  <>
                    <p>
                      {run.context.orders.length} orders ·{" "}
                      {run.context.products.length} products ·{" "}
                      {run.context.conversation.length} prior turns
                    </p>
                    <Json value={run.context} title="Context used" />
                  </>
                )}
                {r.ambiguities.length > 0 && (
                  <p className="warning">{r.ambiguities.join(" · ")}</p>
                )}
                {r.clarification_question && <b>{r.clarification_question}</b>}
                <div className="stats">
                  <span>
                    Model calls<b>{r.calls.length}</b>
                  </span>
                  <span>
                    Latency<b>{r.latency_ms.toFixed(1)} ms</b>
                  </span>
                  <span>
                    Est. cost<b>{money(r.cost)}</b>
                  </span>
                </div>
                <Json value={r} />
                {r.proposal_id && (
                  <button
                    disabled={disabled}
                    className="primary"
                    onClick={() => confirm(r.proposal_id!)}
                  >
                    <ShieldCheck />
                    Confirm simulation
                  </button>
                )}
              </>
            )}
          </section>
        );
      })}
    </div>
  );
}
