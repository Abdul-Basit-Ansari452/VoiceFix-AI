export type Item = {
  product_id: string | null;
  quantity: number | null;
  size: string | null;
  modifications: string[];
};
export type Tx = {
  intent: string;
  order_id: string | null;
  items: Item[];
  excluded_order_ids: string[];
};
export type Context = {
  customer_id: string;
  customers: { customer_id: string; name: string }[];
  orders: {
    order_id: string;
    status: string;
    placed_on: string;
    items: Item[];
  }[];
  products: {
    product_id: string;
    name: string;
    price: number;
    available_sizes: string[];
    available_modifications: string[];
    aliases: string[];
  }[];
  policies: Record<string, string[]>;
  previous: Tx | null;
  pending: Tx | null;
  conversation: { utterance: string; question: string | null }[];
};
export type Result = {
  transaction: Tx | null;
  transcript: string;
  alternative: string | null;
  status: string;
  order_status: string | null;
  calls: unknown[];
  latency_ms: number;
  cost: number | null;
  ambiguities: string[];
  routing_reason: string;
  proposal_id: string | null;
  clarification_question: string | null;
};
export type Run = {
  expected?: string;
  run_id: string;
  session_id: string;
  context: Omit<Context, "customers">;
  baseline: Result;
  enhanced: Result;
};
export type Health = {
  configured: boolean;
  models: string[];
  max_bytes: number;
};
const base = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
export async function api<T>(path: string, body?: object): Promise<T> {
  const opts: RequestInit = body
    ? {
        method: "POST",
        ...(body instanceof FormData
          ? { body }
          : {
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify(body),
            }),
      }
    : {};
  const r = await fetch(base + path, {
    ...opts,
    cache: "no-store",
    signal: AbortSignal.timeout(150000),
  });
  if (!r.ok) {
    const d = await r.json().catch(() => null);
    throw Error(
      typeof d?.detail === "string"
        ? d.detail
        : "Request failed. Check the input and backend.",
    );
  }
  return r.json();
}
export const money = (x: number | null) =>
  x == null ? "Unknown" : "$" + x.toFixed(5);
export const pretty = (s: string) => s.replaceAll("_", " ");
export const describe = (c: Context, i: Item) =>
  [
    i.quantity ?? "?",
    "×",
    i.size,
    c.products.find((p) => p.product_id === i.product_id)?.name || i.product_id,
    ...i.modifications,
  ].join(" ");
