const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function fetchReviews() {
  const res = await fetch(`${API_BASE}/api/reviews`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to load reviews");
  return res.json();
}

export async function fetchReviewDetail(reviewId: string) {
  const res = await fetch(`${API_BASE}/api/reviews/${encodeURIComponent(reviewId)}`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to load review details");
  return res.json();
}

export async function fetchReviewTrace(reviewId: string) {
  const res = await fetch(`${API_BASE}/api/reviews/${encodeURIComponent(reviewId)}/trace`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to load trace");
  return res.json();
}

export async function fetchHITLQueue() {
  const res = await fetch(`${API_BASE}/api/hitl`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to load HITL queue");
  return res.json();
}

export async function decideHITL(reviewId: string, status: "approved" | "rejected", reviewer: string, notes: string) {
  const res = await fetch(`${API_BASE}/api/hitl/${encodeURIComponent(reviewId)}/decide`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status, reviewer, decision_notes: notes }),
  });
  if (!res.ok) throw new Error("Failed to submit HITL decision");
  return res.json();
}

export async function fetchAgentHealth() {
  const res = await fetch(`${API_BASE}/api/economics/agent-health`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to load agent health");
  return res.json();
}

export async function fetchRecentEvents(limit = 100) {
  const res = await fetch(`${API_BASE}/api/reviews/events/recent?limit=${limit}`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to load live agent events");
  return res.json();
}
