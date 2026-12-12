"use client";

import { useEffect, useState } from "react";
import {
  decideHITL,
  fetchAgentHealth,
  fetchHITLQueue,
  fetchRecentEvents,
  fetchReviewDetail,
  fetchReviews,
  fetchReviewTrace,
} from "@/lib/api";

type Tab = "terminal" | "reviews" | "hitl" | "trace" | "health";

export default function DashboardPage() {
  const [tab, setTab] = useState<Tab>("terminal");
  const [live, setLive] = useState<boolean>(true);
  const [reviews, setReviews] = useState<any[]>([]);
  const [hitl, setHitl] = useState<any[]>([]);
  const [health, setHealth] = useState<any[]>([]);
  const [events, setEvents] = useState<any[]>([]);
  const [selectedReviewId, setSelectedReviewId] = useState<string>("");
  const [selectedReview, setSelectedReview] = useState<any | null>(null);
  const [trace, setTrace] = useState<any[]>([]);
  const [reviewerName, setReviewerName] = useState<string>("local-reviewer");
  const [decisionNotes, setDecisionNotes] = useState<Record<string, string>>({});
  const [error, setError] = useState<string>("");

  async function loadAll() {
    setError("");
    try {
      const [r, h, e, ev] = await Promise.all([
        fetchReviews(),
        fetchHITLQueue(),
        fetchAgentHealth(),
        fetchRecentEvents(100),
      ]);
      setReviews(r);
      setHitl(h);
      setHealth(e);
      setEvents(ev);
    } catch (err: any) {
      setError(
        `${err.message || "Failed to fetch"} — Make sure FastAPI is running on http://localhost:8000 and TimescaleDB is up.`
      );
    }
  }

  useEffect(() => {
    loadAll();
    if (!live) return;
    const id = setInterval(loadAll, 3000);
    return () => clearInterval(id);
  }, [live]);

  async function openTrace(reviewId: string) {
    setSelectedReviewId(reviewId);
    setTab("trace");
    try {
      setTrace(await fetchReviewTrace(reviewId));
    } catch (err: any) {
      setError(err.message);
    }
  }

  async function openFindings(reviewId: string) {
    try {
      setSelectedReview(await fetchReviewDetail(reviewId));
    } catch (err: any) {
      setError(err.message);
    }
  }

  async function handleDecision(reviewId: string, status: "approved" | "rejected") {
    const notes = decisionNotes[reviewId] || `Marked ${status} from PRism UI`;
    await decideHITL(reviewId, status, reviewerName || "local-reviewer", notes);
    await loadAll();
  }

  return (
    <main style={{ maxWidth: 1180, margin: "0 auto", padding: 24 }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
        <div>
          <h1 style={{ margin: 0, fontSize: 24 }}>PRism</h1>
          <p style={{ margin: "4px 0 0", color: "#9ca3af", fontSize: 14 }}>
            Local-First Multi-Agent PR Review System
          </p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button
            onClick={() => setLive((v) => !v)}
            style={{
              padding: "8px 14px",
              background: live ? "#065f46" : "#1f2937",
              color: "#fff",
              border: "1px solid #374151",
              borderRadius: 6,
              cursor: "pointer",
            }}
          >
            {live ? "Live: ON (3s)" : "Live: OFF"}
          </button>
          <button
            onClick={loadAll}
            style={{
              padding: "8px 14px",
              background: "#1f2937",
              color: "#fff",
              border: "1px solid #374151",
              borderRadius: 6,
              cursor: "pointer",
            }}
          >
            Refresh
          </button>
        </div>
      </header>

      <nav style={{ display: "flex", gap: 8, marginBottom: 20, flexWrap: "wrap" }}>
        {(["terminal", "reviews", "hitl", "trace", "health"] as Tab[]).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            style={{
              padding: "8px 16px",
              borderRadius: 6,
              border: "1px solid #374151",
              background: tab === t ? "#2563eb" : "#111827",
              color: "#fff",
              cursor: "pointer",
              textTransform: "uppercase",
              fontSize: 12,
              fontWeight: 600,
            }}
          >
            {t === "terminal"
              ? `Live AI Terminal (${events.length})`
              : t === "hitl"
              ? `HITL Queue (${hitl.length})`
              : t}
          </button>
        ))}
      </nav>

      {error && (
        <div style={{ padding: 12, background: "#7f1d1d", borderRadius: 6, marginBottom: 16, fontSize: 14 }}>
          {error}
        </div>
      )}

      {tab === "terminal" && (
        <section>
          <h2 style={{ fontSize: 16, marginBottom: 8 }}>Live AI Agent Terminal</h2>
          <div
            style={{
              background: "#030712",
              border: "1px solid #1f2937",
              borderRadius: 8,
              padding: 14,
              fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace",
              fontSize: 12,
              maxHeight: 520,
              overflowY: "auto",
            }}
          >
            {events.length === 0 ? (
              <div style={{ color: "#6b7280" }}>
                Waiting for AI agent events... Open a PR or trigger /webhook/github to watch security, quality, tests, and docs agents in real time.
              </div>
            ) : (
              events.map((ev, idx) => (
                <div key={`${ev.span_id}-${idx}`} style={{ padding: "4px 0", borderBottom: "1px solid #111827" }}>
                  <span style={{ color: "#6b7280" }}>[{new Date(ev.ts).toLocaleTimeString()}]</span>{" "}
                  <span style={{ color: "#60a5fa", fontWeight: 600 }}>{ev.agent}</span>{" "}
                  <span style={{ color: "#fbbf24" }}>{ev.event_type}</span>{" "}
                  <span style={{ color: "#9ca3af" }}>({ev.review_id})</span>{" "}
                  {ev.model && <span style={{ color: "#a78bfa" }}>model={ev.model}</span>}{" "}
                  {ev.latency_ms > 0 && <span style={{ color: "#34d399" }}>{Number(ev.latency_ms).toFixed(0)}ms</span>}{" "}
                  {ev.outcome && <span style={{ color: ev.outcome === "error" ? "#f87171" : "#10b981" }}>[{ev.outcome}]</span>}{" "}
                  {ev.confidence !== null && ev.confidence !== undefined && (
                    <span style={{ color: "#cbd5e1" }}>conf={Number(ev.confidence).toFixed(2)}</span>
                  )}
                </div>
              ))
            )}
          </div>
        </section>
      )}

      {tab === "reviews" && (
        <section>
          <h2>PR Reviews</h2>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
            <thead>
              <tr style={{ textAlign: "left", borderBottom: "1px solid #374151" }}>
                <th style={{ padding: 8 }}>Review ID</th>
                <th style={{ padding: 8 }}>Repo</th>
                <th style={{ padding: 8 }}>PR</th>
                <th style={{ padding: 8 }}>Status</th>
                <th style={{ padding: 8 }}>Confidence</th>
                <th style={{ padding: 8 }}>Trace</th>
              </tr>
            </thead>
            <tbody>
              {reviews.map((r) => (
                <tr key={r.review_id} style={{ borderBottom: "1px solid #1f2937" }}>
                  <td style={{ padding: 8 }}>{r.review_id}</td>
                  <td style={{ padding: 8 }}>{r.repo}</td>
                  <td style={{ padding: 8 }}>#{r.pr_number}</td>
                  <td style={{ padding: 8 }}>{r.status}</td>
                  <td style={{ padding: 8 }}>{Number(r.overall_confidence).toFixed(2)}</td>
                  <td style={{ padding: 8, display: "flex", gap: 6 }}>
                    <button onClick={() => openFindings(r.review_id)} style={{ cursor: "pointer" }}>
                      Findings
                    </button>
                    <button onClick={() => openTrace(r.review_id)} style={{ cursor: "pointer" }}>
                      View Trace
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {selectedReview && (
            <div style={{ marginTop: 20, padding: 16, border: "1px solid #374151", borderRadius: 8, background: "#030712" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <h3 style={{ margin: 0 }}>Findings for {selectedReview.review_id}</h3>
                <button onClick={() => setSelectedReview(null)} style={{ cursor: "pointer" }}>Close</button>
              </div>
              {selectedReview.findings?.length === 0 ? (
                <p style={{ color: "#9ca3af" }}>No findings reported.</p>
              ) : (
                selectedReview.findings?.map((f: any) => (
                  <div key={f.id} style={{ padding: 12, borderBottom: "1px solid #1f2937" }}>
                    <div>
                      <strong style={{ color: f.severity === "CRITICAL" ? "#f87171" : "#fbbf24" }}>
                        [{f.severity}]
                      </strong>{" "}
                      <code>{f.file_path}:{f.line_start}-{f.line_end}</code>{" "}
                      <span style={{ color: "#9ca3af" }}>({f.agent_type}, conf={Number(f.confidence).toFixed(2)})</span>
                    </div>
                    <div style={{ marginTop: 4 }}>{f.summary}</div>
                    {f.rationale && <div style={{ color: "#9ca3af", fontSize: 12, marginTop: 4 }}>Rationale: {f.rationale}</div>}
                    {f.suggestion && <div style={{ color: "#34d399", fontSize: 12, marginTop: 4 }}>Suggestion: {f.suggestion}</div>}
                  </div>
                ))
              )}
            </div>
          )}
        </section>
      )}

      {tab === "hitl" && (
        <section>
          <h2>HITL Approval &amp; Review Queue</h2>
          <div style={{ marginBottom: 14, display: "flex", alignItems: "center", gap: 8 }}>
            <label style={{ fontSize: 13, color: "#9ca3af" }}>Reviewer:</label>
            <input
              value={reviewerName}
              onChange={(e) => setReviewerName(e.target.value)}
              placeholder="Your name or GitHub handle"
              style={{ padding: "6px 10px", borderRadius: 4, border: "1px solid #374151", background: "#111827", color: "#fff" }}
            />
          </div>
          {hitl.length === 0 ? (
            <p style={{ color: "#9ca3af" }}>No pending HITL reviews.</p>
          ) : (
            hitl.map((item) => (
              <div key={item.id} style={{ padding: 16, border: "1px solid #374151", borderRadius: 8, marginBottom: 12, background: "#030712" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <strong>{item.review_id}</strong>
                  <button onClick={() => openFindings(item.review_id)} style={{ cursor: "pointer", fontSize: 12 }}>
                    Inspect Findings
                  </button>
                </div>
                <p style={{ color: "#fbbf24", fontSize: 13, margin: "8px 0" }}>Escalation Reason: {item.reason}</p>
                <textarea
                  rows={3}
                  value={decisionNotes[item.review_id] || ""}
                  onChange={(e) => setDecisionNotes((prev) => ({ ...prev, [item.review_id]: e.target.value }))}
                  placeholder="Write your review comment or feedback for these changes..."
                  style={{
                    width: "100%",
                    padding: 8,
                    borderRadius: 6,
                    border: "1px solid #374151",
                    background: "#111827",
                    color: "#fff",
                    marginBottom: 10,
                    boxSizing: "border-box",
                  }}
                />
                <div style={{ display: "flex", gap: 8 }}>
                  <button
                    onClick={() => handleDecision(item.review_id, "approved")}
                    style={{ background: "#059669", color: "#fff", border: 0, padding: "8px 14px", borderRadius: 4, cursor: "pointer" }}
                  >
                    Approve &amp; Post Comment
                  </button>
                  <button
                    onClick={() => handleDecision(item.review_id, "rejected")}
                    style={{ background: "#dc2626", color: "#fff", border: 0, padding: "8px 14px", borderRadius: 4, cursor: "pointer" }}
                  >
                    Reject
                  </button>
                </div>
              </div>
            ))
          )}
        </section>
      )}

      {tab === "trace" && (
        <section>
          <h2>Trace Viewer {selectedReviewId ? `(${selectedReviewId})` : ""}</h2>
          {trace.length === 0 ? (
            <p style={{ color: "#9ca3af" }}>Select a review to inspect its agent_events timeline.</p>
          ) : (
            <pre style={{ background: "#111827", padding: 16, borderRadius: 8, overflowX: "auto", fontSize: 12 }}>
              {JSON.stringify(trace, null, 2)}
            </pre>
          )}
        </section>
      )}

      {tab === "health" && (
        <section>
          <h2>Agent Health (1m Rollups)</h2>
          <pre style={{ background: "#111827", padding: 16, borderRadius: 8, overflowX: "auto", fontSize: 12 }}>
            {JSON.stringify(health, null, 2)}
          </pre>
        </section>
      )}
    </main>
  );
}
