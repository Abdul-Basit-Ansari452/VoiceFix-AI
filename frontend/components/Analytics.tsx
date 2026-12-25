import { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  CartesianGrid,
  Legend,
} from "recharts";
import { api, money, type Run, type Tx } from "../lib/api";
import scripts from "../../data/evaluation_cases.json";
import { ClipboardList } from "lucide-react";
import { Json } from "./Results";
type Metrics = {
  accuracy: number;
  correct: number;
  incorrect: number;
  clarifications: number;
  clarification_rate: number;
  failed: number;
  latency: number;
  cost: number | null;
  calls: number;
};
type Row = {
  run_id: string;
  expected: Tx;
  baseline: { score: string };
  enhanced: { score: string };
};
type Summary = {
  count: number;
  baseline: Metrics;
  enhanced: Metrics;
  rows: Row[];
};
const pct = (x: number) => (100 * x).toFixed(1) + "%";
export function CasePicker({
  customer,
  value,
  change,
  disabled,
}: {
  customer: string;
  value: string;
  change: (v: string) => void;
  disabled: boolean;
}) {
  const cases = scripts.filter((s) => s.customer_id === customer);
  const [index, select] = useState("");
  const selected = index !== "" ? cases[Number(index)] : undefined;
  const current =
    selected && JSON.stringify(selected.expected, null, 2) === value
      ? selected
      : undefined;
  return (
    <section className="cases">
      <div className="casebar">
        <label htmlFor="scenario">
          <ClipboardList />
          Evaluation script
        </label>
        <select
          id="scenario"
          disabled={disabled}
          value={current ? index : ""}
          onChange={(e) => {
            const id = e.target.value;
            select(id);
            change(
              id === ""
                ? ""
                : JSON.stringify(cases[Number(id)].expected, null, 2),
            );
          }}
        >
          <option value="">Free speech · Choose a script to evaluate</option>
          {cases.map((s, i) => (
            <option key={i} value={i}>
              {i + 1}. {s.script}
            </option>
          ))}
        </select>
      </div>
      {current && (
        <p className="script">
          Read aloud <strong>“{current.script}”</strong> · {current.note}
        </p>
      )}
      <Label value={value} change={change} disabled={disabled} />
    </section>
  );
}
export function Label({
  disabled,
  value,
  change,
}: {
  value: string;
  disabled?: boolean;
  change: (v: string) => void;
}) {
  return (
    <details className="labelEditor">
      <summary>
        {value ? "Review expected transaction" : "Enter a custom label"}
      </summary>
      <p>
        Prepare your label before running the comparison. Leave items empty
        except for creation or modification. Include exclusions.
      </p>
      <textarea
        disabled={disabled}
        aria-label="Expected transaction JSON"
        rows={5}
        className="w-full border rounded-lg p-3 mt-3 font-mono text-sm"
        placeholder={
          '{"intent":"track_order","order_id":"QB-1005","items":[],"excluded_order_ids":[]}'
        }
        value={value}
        onChange={(e) => change(e.target.value)}
      />
      <small>
        Item format ·{" "}
        {JSON.stringify({
          product_id: "P1",
          quantity: 1,
          size: "Regular",
          modifications: [],
        })}
      </small>
    </details>
  );
}
export default function Analytics({
  overview,
  run,
  value,
  change,
}: {
  overview: boolean;
  run?: Run;
  value: string;
  change: (s: string) => void;
}) {
  const [data, set] = useState<Summary>(),
    [error, fail] = useState(""),
    [saving, lock] = useState(false);
  useEffect(() => {
    api<Summary>("/api/evaluations/summary")
      .then(set)
      .catch(() => fail("Could not load evaluations."));
  }, []);
  async function save() {
    if (!run) return;
    lock(true);
    fail("");
    try {
      await api("/api/evaluations", {
        run_id: run.run_id,
        session_id: run.session_id,
        expected: JSON.parse(value),
      });
      change("");
      set(await api<Summary>("/api/evaluations/summary"));
    } catch (e) {
      fail(
        e instanceof SyntaxError ? "Enter valid transaction JSON." : String(e),
      );
    } finally {
      lock(false);
    }
  }
  const a = data?.baseline,
    b = data?.enhanced;
  return (
    <div className="mt-5">
      {!overview && run && !data?.rows.some((r) => r.run_id === run.run_id) && (
        <>
          <section className="card mb-3">
            <h2>Score this recording</h2>
            <p>
              {value
                ? "Your label was prepared before processing."
                : "Use a previously prepared independent label."}
            </p>
            <Label
              value={value}
              change={change}
              disabled={Boolean(run.expected)}
            />
          </section>
          <button
            className="primary"
            disabled={!value || saving}
            onClick={save}
          >
            Score original run · {run.run_id.slice(0, 8)}
          </button>
        </>
      )}
      {error && <p role="alert">{error}</p>}
      {data && a && b && (
        <>
          <h3>Evaluated recordings · {data.count}</h3>
          {!data.count ? (
            <section className="card">
              <h2>No labeled comparisons yet</h2>
              <p>
                Choose an evaluation script in Voice Playground, record it, then
                score the original run in Evaluation Analytics. Accuracy,
                latency and cost will appear here.
              </p>
            </section>
          ) : (
            <>
              <div className="pair">
                {[a, b].map((m, i) => (
                  <section className={"card " + (i ? "enhanced" : "")} key={i}>
                    <h2>{i ? "VoiceFix Enhanced" : "Standard AI"}</h2>
                    <strong className="text-3xl text-blue-700">
                      {pct(m.accuracy)}
                    </strong>
                    <p>
                      Exact transaction accuracy · correct actionable or read
                      proposals
                    </p>
                    <div className="line">
                      Average latency <b>{m.latency.toFixed(1)} ms</b>
                    </div>
                    <div className="line">
                      Total estimated cost <b>{money(m.cost)}</b>
                    </div>
                    {!overview && (
                      <>
                        <div className="line">
                          Model calls <b>{m.calls}</b>
                        </div>
                        <div className="line">
                          Clarification rate <b>{pct(m.clarification_rate)}</b>
                        </div>
                        <p>
                          {m.correct} correct · {m.incorrect} incorrect
                          proposals · {m.clarifications} clarifications ·{" "}
                          {m.failed} errors or handoffs
                        </p>
                      </>
                    )}
                  </section>
                ))}
              </div>
              {!overview && (
                <>
                  <section className="card mt-5">
                    <h2>Transaction outcomes</h2>
                    <ResponsiveContainer width="100%" height={275}>
                      <BarChart
                        data={[
                          "correct",
                          "incorrect",
                          "clarifications",
                          "failed",
                        ].map((k) => ({
                          name: k,
                          Standard: a[k as keyof Metrics],
                          VoiceFix: b[k as keyof Metrics],
                        }))}
                      >
                        <CartesianGrid vertical={false} />
                        <XAxis dataKey="name" fontSize={11} />
                        <YAxis width={35} allowDecimals={false} />
                        <Tooltip />
                        <Legend />
                        <Bar dataKey="Standard" fill="#536886" />
                        <Bar dataKey="VoiceFix" fill="#155af5" />
                      </BarChart>
                    </ResponsiveContainer>
                  </section>
                  <h3>Individual evaluations</h3>
                  {data.rows.map((r) => (
                    <section key={r.run_id} className="card mb-3">
                      <b>
                        {r.run_id.slice(0, 8)} · {r.expected.intent}
                      </b>
                      <p>
                        Standard · {r.baseline.score} / VoiceFix ·{" "}
                        {r.enhanced.score}
                      </p>
                      <Json value={r} />
                    </section>
                  ))}
                </>
              )}
              <p className="mt-4">
                Small demo sample. Each standalone estimate includes shared
                calls. Clarifications and handoffs remain unresolved. These
                results do not predict production performance.
              </p>
            </>
          )}
        </>
      )}
    </div>
  );
}
