"use client";
import { useEffect, useEffectEvent, useState } from "react";
import {
  AudioLines,
  LayoutDashboard,
  Mic,
  Database,
  ChartColumn,
  UserRound,
  Package,
  ArrowRight,
  RefreshCw,
  ShieldCheck,
  RotateCcw,
  KeyRound,
  Pizza,
  Hamburger,
  Soup,
  Utensils,
} from "lucide-react";
import Analytics, { CasePicker } from "../components/Analytics";
import Recorder from "../components/Recorder";
import { Results, Json } from "../components/Results";
import {
  api,
  type Context,
  type Health,
  type Run,
  describe,
  pretty,
} from "../lib/api";
const pages = [
  "Overview",
  "Voice Playground",
  "Context Explorer",
  "Evaluation Analytics",
];
const icons = [LayoutDashboard, Mic, Database, ChartColumn];
const getContext = (id: string, sid?: string) =>
  api<Context>(
    "/api/demo/context?customer_id=" +
      encodeURIComponent(id) +
      (sid ? "&session_id=" + sid : ""),
  );
export default function Page() {
  const [page, nav] = useState(1),
    [health, setHealth] = useState<Health>(),
    [c, setC] = useState<Context>(),
    [error, setError] = useState(""),
    [busy, wait] = useState(false),
    [locked, lock] = useState(false),
    [run, setRun] = useState<Run>(),
    [correction, setCorrection] = useState<Run>(),
    [message, setMessage] = useState(""),
    [receipt, setReceipt] = useState(""),
    [spent, setSpent] = useState(false);
  const [label, setLabel] = useState("");
  const [scoreLabel, setScoreLabel] = useState("");
  const [draft, setDraft] = useState(false);
  const active = correction || run;
  async function act(fn: () => Promise<void>) {
    wait(true);
    setError("");
    try {
      await fn();
    } catch (e) {
      if (e instanceof TypeError) setHealth(undefined);
      setError(e instanceof Error ? e.message : "Connection failed");
    } finally {
      wait(false);
    }
  }
  function load(id = "C01") {
    void act(async () => {
      setHealth(undefined);
      setC(undefined);
      setLabel("");
      setScoreLabel("");
      setDraft(false);
      setRun(undefined);
      setCorrection(undefined);
      setReceipt("");
      setMessage("");
      setHealth(await api<Health>("/health"));
      setC(await getContext(id));
    });
  }
  const initialLoad = useEffectEvent(() => load());
  useEffect(() => {
    const timer = setTimeout(() => initialLoad(), 0);
    return () => clearTimeout(timer);
  }, []);
  const disabled = busy || locked;
  function submit(file: File) {
    if (!c) return;
    void act(async () => {
      const body = new FormData();
      body.set("audio", file);
      body.set("customer_id", c.customer_id);
      if (active) body.set("session_id", active.session_id);
      setRun(undefined);
      setCorrection(undefined);
      setReceipt("");
      setMessage("");
      setSpent(true);
      const x = await api<Run>("/api/compare", body);
      setRun({ ...x, expected: label });
      setScoreLabel(label);
      setDraft(false);
      setLabel("");
      setSpent(false);
      setC(await getContext(c.customer_id, x.session_id));
    });
  }
  function confirm(id: string) {
    if (!active || !c) return;
    void act(async () => {
      setSpent(true);
      const r = await api<{ outcome: string; receipt_id: string }>(
        "/api/confirm",
        { proposal_id: id, session_id: active.session_id, confirmed: true },
      );
      setReceipt(r.outcome + " · " + r.receipt_id);
      setC(await getContext(c.customer_id, active.session_id));
    });
  }
  const customer = c?.customers.find((x) => x.customer_id === c.customer_id);
  const selector = c && (
    <div className="selector">
      <i>
        {customer?.name
          .split(" ")
          .map((x) => x[0])
          .join("")}
      </i>
      <select
        aria-label="Demo customer"
        disabled={disabled}
        value={c.customer_id}
        onChange={(e) => load(e.target.value)}
      >
        {c.customers.map((x) => (
          <option key={x.customer_id} value={x.customer_id}>
            {x.name} · {x.customer_id}
          </option>
        ))}
      </select>
    </div>
  );
  const orders =
    c &&
    c.orders.map((o) => (
      <div className="order" key={o.order_id}>
        <i>
          {o.items[0]?.product_id === "P1" ? (
            <Hamburger />
          ) : o.items[0]?.product_id === "P2" ? (
            <Pizza />
          ) : o.items[0]?.product_id === "P3" ? (
            <Soup />
          ) : o.items.length ? (
            <Utensils />
          ) : (
            <Package />
          )}
        </i>
        <div className="grow">
          <div className="flex justify-between gap-1 flex-wrap">
            <b>{o.order_id}</b>
            <span className={"pill " + o.status.split(" ")[0]}>{o.status}</span>
          </div>
          {o.items.map((x, n) => (
            <small key={n}>{describe(c, x)}</small>
          ))}
          {page === 2 && <small>{o.placed_on}</small>}
        </div>
      </div>
    ));
  return (
    <>
      <header>
        <div className="wrap bar">
          <div className="brand">
            <i>
              <AudioLines />
            </i>
            VoiceFix <em>AI</em>
          </div>
          <nav>
            {pages.map((name, i) => {
              const Icon = icons[i];
              return (
                <button
                  key={name}
                  disabled={disabled}
                  aria-current={page === i ? "page" : undefined}
                  onClick={() => nav(i)}
                >
                  <Icon />
                  {name}
                </button>
              );
            })}
          </nav>
          <span className="online">
            <b className={health ? "green" : ""} />
            {health ? "API online" : busy ? "Connecting" : "Offline"}
          </span>
        </div>
      </header>
      <main className="wrap">
        <div className="heading">
          <div>
            <h1>{pages[page]}</h1>
            <p>
              {
                [
                  "Check service availability and measured pipeline performance.",
                  "Compare how two AI pipelines interpret the same voice request.",
                  "Inspect the records and session state available to the pipelines.",
                  "Measure both pipelines against independent transaction labels.",
                ][page]
              }
            </p>
          </div>
          <div className="headingControls">
            {active && (
              <button disabled={disabled} onClick={() => load(c?.customer_id)}>
                <RotateCcw />
                New session
              </button>
            )}
            <span className="mode">
              <ShieldCheck />
              Simulation only
            </span>
          </div>
        </div>
        {error && (
          <div role="alert">
            {error}{" "}
            <button disabled={disabled} onClick={() => load(c?.customer_id)}>
              <RefreshCw />
              Reconnect
            </button>
          </div>
        )}
        {!c && busy && <p role="status">Connecting to the local service…</p>}
        {c && health && (
          <>
            {page === 1 && (
              <>
                <div className="work">
                  <Recorder
                    onDraft={() => setDraft(true)}
                    busy={busy}
                    locked={locked}
                    lock={lock}
                    submit={submit}
                    max={health.max_bytes}
                  />
                  <section className="card">
                    <h2>
                      <UserRound />
                      Customer context
                    </h2>
                    {selector}
                    <div className="line sub">
                      Order history{" "}
                      <button disabled={disabled} onClick={() => nav(2)}>
                        Explore context <ArrowRight />
                      </button>
                    </div>
                    {orders}
                  </section>
                </div>
                <CasePicker
                  customer={c.customer_id}
                  value={label}
                  change={setLabel}
                  disabled={disabled}
                />
                {active && draft && (
                  <p role="status" className="warning">
                    Previous results are shown below. Compare the new recording
                    before confirming.
                  </p>
                )}
                <div className="compareTitle">
                  <h3>
                    {active && draft
                      ? "Previous comparison"
                      : "Pipeline comparison"}
                  </h3>
                  {run && (
                    <button disabled={disabled} onClick={() => nav(3)}>
                      Evaluate run <ArrowRight />
                    </button>
                  )}
                </div>
                {!health.configured && (
                  <details className="setup">
                    <summary>
                      <KeyRound />
                      OpenAI key required for live processing{" "}
                      <span>Setup guide</span>
                    </summary>
                    <p>
                      Set OPENAI_API_KEY in backend/.env, restart FastAPI and
                      refresh this page. You can record and preview audio now.
                      Keep your key on the server.
                    </p>
                  </details>
                )}
                <Results
                  c={c}
                  run={run}
                  disabled={
                    disabled || draft || spent || !!correction || !!message
                  }
                  confirm={confirm}
                />
                {correction && (
                  <>
                    <h3>Updated interpretation</h3>
                    <Results
                      c={c}
                      run={correction}
                      disabled={disabled || draft || spent || !!message}
                      confirm={confirm}
                    />
                  </>
                )}
                {active && !draft && !receipt && (
                  <form
                    className="card mt-5"
                    onSubmit={(e) => {
                      e.preventDefault();
                      void act(async () => {
                        setSpent(true);
                        const x = await api<Run>("/api/clarify", {
                          run_id: active.run_id,
                          session_id: active.session_id,
                          clarification: message,
                        });
                        setCorrection(x);
                        setSpent(false);
                        setMessage("");
                        setC(await getContext(c.customer_id, x.session_id));
                      });
                    }}
                  >
                    <h2>Clarify or correct the request</h2>
                    <div className="flex gap-2 flex-wrap">
                      <input
                        aria-label="Correction"
                        placeholder="Restate the action and exact details"
                        className="grow"
                        value={message}
                        maxLength={500}
                        onChange={(e) => setMessage(e.target.value)}
                      />
                      <button
                        className="primary"
                        disabled={disabled || !message.trim()}
                      >
                        Update proposal
                      </button>
                    </div>
                  </form>
                )}
                {receipt && (
                  <p role="status" className="card mt-4">
                    {receipt}
                  </p>
                )}
              </>
            )}
            {page === 2 && (
              <div className="pair">
                <section className="card">
                  <h2>Customer and orders</h2>
                  {selector}
                  {orders}
                  <h3>Conversation</h3>
                  {!c.conversation.length && <p>No turns in this session.</p>}
                  {c.conversation.map((x, i) => (
                    <p key={i}>
                      {x.utterance} {x.question}
                    </p>
                  ))}
                  {c.pending ? (
                    <Json title="Pending confirmation" value={c.pending} />
                  ) : (
                    <p>No pending transaction.</p>
                  )}
                  {active && (
                    <Json
                      title="Retrieved for latest request"
                      value={active.context}
                    />
                  )}
                </section>
                <section className="card">
                  <h2>Product catalogue</h2>
                  {c.products.map((p) => (
                    <article key={p.product_id}>
                      <b>
                        {p.product_id} · {p.name} · PKR {p.price}
                      </b>
                      <p>
                        {p.available_sizes.join(" / ")} ·{" "}
                        {p.available_modifications.join(", ")}
                      </p>
                      <small>Aliases · {p.aliases.join(", ")}</small>
                    </article>
                  ))}
                  <h3>Business policies</h3>
                  {Object.entries(c.policies).map(([k, v]) => (
                    <p key={k}>
                      {pretty(k)} · {v.join(", ")}
                    </p>
                  ))}
                  <p>Refund requests go to simulated review only.</p>
                </section>
              </div>
            )}
            {page === 0 && (
              <section className="card">
                <h2>Model configuration</h2>
                {health.models.map((m, i) => (
                  <div className="line" key={i}>
                    {
                      [
                        "Transcription",
                        "Primary extraction",
                        "Secondary review",
                      ][i]
                    }
                    <b>{m}</b>
                  </div>
                ))}
                <p>
                  {health.configured
                    ? "Key configured · Access unverified"
                    : "Backend API key missing"}
                </p>
              </section>
            )}
            {(page === 0 || page === 3) && (
              <Analytics
                overview={page === 0}
                run={run}
                value={scoreLabel}
                change={setScoreLabel}
              />
            )}
          </>
        )}
      </main>
    </>
  );
}
