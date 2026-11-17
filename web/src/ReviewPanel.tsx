import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { AssessmentPanel } from "./AssessmentPanel";

type SourceDocument = { path: string; sha256: string; text: string };
type Patch = { commit_sha: string; path: string; patch: string | null; sha256: string | null; exclusion_reason: string | null };
type RecordEntry = { sequence_number: number; id: string; kind: string; claim_id: string | null; actor_label: string; created_at: string; payload: { origin: string; interpretation?: string; document_path?: string; source_quote?: string; supersedes_claim_id?: string; supersedes_review_id?: string; source_annotation_ids?: string[]; document_sha256?: string; source_blob_id?: string; snapshot_sha?: string; cutoff_basis?: string; cutoff_time?: string | null; commit_sha?: string; path?: string; relation_label?: string; resolved_label?: string; rationale?: string; scope?: string; start_line?: number; end_line?: number } };
type Task = { claim_id: string; commit_sha: string; path: string; state: string; finalized_relation_label: string | null; review_digest: string; source_annotation_ids: string[] };
type Export = { records: RecordEntry[]; tasks: Task[]; superseded_claim_ids: string[]; aggregate_status: null; independence_verified: false };
const labels = ["SUPPORTS", "CONTRADICTS", "IRRELEVANT", "INSUFFICIENT"];

export function ReviewPanel({ apiKey, jobId, source, patches }: { apiKey: string; jobId: string; source: SourceDocument; patches: Patch[] }) {
  const [data, setData] = useState<Export | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [saving, setSaving] = useState(false);
  const [actor, setActor] = useState("");
  const [recordedVia, setRecordedVia] = useState("DIRECT_LOCAL_OPERATOR");
  const [confirmationNote, setConfirmationNote] = useState("");
  const [start, setStart] = useState(1);
  const [end, setEnd] = useState(1);
  const [interpretation, setInterpretation] = useState("");
  const [scope, setScope] = useState("");
  const [classification, setClassification] = useState("");
  const [basis, setBasis] = useState("UNKNOWN");
  const [cutoff, setCutoff] = useState("");
  const [boundaryReason, setBoundaryReason] = useState("");
  const [claimConfirmed, setClaimConfirmed] = useState(false);
  const [parentClaim, setParentClaim] = useState("");
  const [claimId, setClaimId] = useState("");
  const [patchId, setPatchId] = useState("");
  const [label, setLabel] = useState("");
  const [rationale, setRationale] = useState("");
  const [reviewConfirmed, setReviewConfirmed] = useState(false);
  const [resolutionLabel, setResolutionLabel] = useState("");
  const [resolutionReason, setResolutionReason] = useState("");
  const [resolutionConfirmed, setResolutionConfirmed] = useState(false);
  const pending = useRef<{ body: string; key: string } | null>(null);
  async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const response = await fetch(`/api/v1${path}`, { ...init, headers: { Authorization: `Bearer ${apiKey}`, "Content-Type": "application/json", ...init.headers } });
    if (!response.ok) { const body = await response.json().catch(() => ({})); throw new Error(typeof body.detail === "string" ? body.detail : `Review request failed (${response.status}).`); }
    return response.json();
  }
  async function load() { setData(await request<Export>(`/repository-imports/${jobId}/reviews`)); }
  useEffect(() => {
    let active = true;
    setData(null); setError(""); setNotice(""); setInterpretation(""); setScope(""); setStart(1); setEnd(1); setClassification(""); setClaimConfirmed(false); setClaimId(""); setPatchId(""); setParentClaim(""); setBasis("UNKNOWN"); setCutoff(""); setBoundaryReason(""); setReviewConfirmed(false); setResolutionConfirmed(false);
    request<Export>(`/repository-imports/${jobId}/reviews`).then(value => { if (active) setData(value); }).catch(cause => { if (active) setError(message(cause)); });
    return () => { active = false; };
  }, [jobId, source.path]);
  async function save(path: string, payload: unknown) {
    const body = JSON.stringify(payload);
    if (pending.current?.body !== path + body) pending.current = { body: path + body, key: crypto.randomUUID() };
    setSaving(true); setError(""); setNotice("");
    try { await request(path, { method: "POST", headers: { "Idempotency-Key": pending.current.key }, body }); pending.current = null; await load(); setNotice("Saved with original source and review history. No assumption status was assigned."); return true; }
    catch (cause) { setError(message(cause)); return false; }
    finally { setSaving(false); }
  }
  const claims = data?.records.filter(r => r.kind === "CLAIM" && !data.superseded_claim_ids.includes(r.id)) || [];
  const availablePatches = patches.filter(p => p.patch !== null && p.sha256 && !p.exclusion_reason);
  const selectedPatch = availablePatches.find(p => p.commit_sha + ":" + p.path === patchId);
  const selectedClaim = claims.find(c => c.id === claimId);
  const task = data?.tasks.find(t => t.claim_id === claimId && t.commit_sha === selectedPatch?.commit_sha && t.path === selectedPatch?.path);
  const prior = data?.records.filter(r => r.kind === "ANNOTATION" && r.claim_id === claimId && r.actor_label === actor.trim() && r.payload.origin === "HUMAN_DECLARED" && r.payload.commit_sha === selectedPatch?.commit_sha && r.payload.path === selectedPatch?.path).at(-1);
  const quote = source.text.split(/\r?\n/).slice(start - 1, end).map((line, i) => `${start + i}: ${line}`).join("\n");
  async function submitClaim(event: FormEvent) {
    event.preventDefault();
    const saved = await save(`/repository-imports/${jobId}/claims`, { actor_label: actor, origin: "HUMAN_DECLARED", recorded_via: recordedVia, confirmation_note: confirmationNote, source_reviewed: claimConfirmed, document_path: source.path, document_sha256: source.sha256, start_line: start, end_line: end, interpretation, scope, classification, cutoff_basis: basis, cutoff_time: basis === "UNKNOWN" ? null : new Date(cutoff).toISOString(), cutoff_rationale: basis === "UNKNOWN" ? "" : boundaryReason, supersedes_claim_id: parentClaim || null });
    if (saved) { setClaimConfirmed(false); setInterpretation(""); setScope(""); setClassification(""); setParentClaim(""); }
  }
  async function submitRelation(event: FormEvent) {
    event.preventDefault(); if (!selectedPatch) return;
    const saved = await save(`/claims/${claimId}/annotations`, { actor_label: actor, origin: "HUMAN_DECLARED", recorded_via: recordedVia, confirmation_note: confirmationNote, source_reviewed: reviewConfirmed, commit_sha: selectedPatch.commit_sha, path: selectedPatch?.path, patch_sha256: selectedPatch.sha256, relation_label: label, rationale, supersedes_review_id: prior?.id || null });
    if (saved) { setReviewConfirmed(false); setRationale(""); setLabel(""); }
  }
  async function submitResolution(event: FormEvent) {
    event.preventDefault(); if (!selectedPatch || !task) return;
    const saved = await save(`/claims/${claimId}/resolutions`, { actor_label: actor, origin: "HUMAN_DECLARED", recorded_via: recordedVia, confirmation_note: confirmationNote, source_reviewed: resolutionConfirmed, commit_sha: selectedPatch.commit_sha, path: selectedPatch?.path, patch_sha256: selectedPatch.sha256, expected_review_digest: task.review_digest, resolved_label: resolutionLabel, rationale: resolutionReason });
    if (saved) { setResolutionConfirmed(false); setResolutionReason(""); setResolutionLabel(""); }
  }
  async function download() {
    try { const result = await request<Export>(`/repository-imports/${jobId}/reviews`); const url = URL.createObjectURL(new Blob([JSON.stringify(result, null, 2)], { type: "application/json" })); const link = window.document.createElement("a"); link.href = url; link.download = `reviews-${jobId}.json`; link.click(); URL.revokeObjectURL(url); }
    catch (cause) { setError(message(cause)); }
  }
  return <section className="review-panel" aria-label="Source review workflow">
    <h3>Source review</h3>
    <p>Record your interpretation of actual source lines. Review labels remain separate from source and model suggestions. Actor names are self-declared in local shared-key mode; independent reviewers are not verified.</p>
    {error && <p className="error" role="alert">{error}</p>}{notice && <p role="status">{notice}</p>}
    <p>{claims.length} active interpretations; {data?.records.length || 0} preserved review records.</p>
    <button className="secondary" onClick={() => load().catch(cause => setError(message(cause)))}>Refresh reviews</button>{" "}<button className="secondary" onClick={download}>Export review history</button>
    <label htmlFor="review-actor">Your reviewer name or identifier</label><input id="review-actor" value={actor} onChange={e => { setActor(e.target.value); setClaimConfirmed(false); setReviewConfirmed(false); setResolutionConfirmed(false); }} maxLength={100}/>
    <label htmlFor="review-entry-method">Review entry method</label><select id="review-entry-method" value={recordedVia} onChange={e => { setRecordedVia(e.target.value); setClaimConfirmed(false); setReviewConfirmed(false); setResolutionConfirmed(false); }}><option value="DIRECT_LOCAL_OPERATOR">Reviewer enters their own judgment</option><option value="ASSISTANT_RECORDED_USER_CONFIRMATION">Assistant records explicit user confirmation</option></select>
    {recordedVia === "ASSISTANT_RECORDED_USER_CONFIRMATION" && <><label htmlFor="review-confirmation-note">Where the user confirmed this judgment</label><textarea id="review-confirmation-note" value={confirmationNote} onChange={e => { setConfirmationNote(e.target.value); setClaimConfirmed(false); setReviewConfirmed(false); setResolutionConfirmed(false); }} maxLength={2000} required/></>}
    <details><summary>Record a source interpretation</summary><form onSubmit={submitClaim}>
      <p>Document: <code>{source.path}</code></p>
      <label htmlFor="claim-parent">Interpretation version</label><select id="claim-parent" value={parentClaim} onChange={e => setParentClaim(e.target.value)}><option value="">New interpretation</option>{claims.filter(c => c.payload.document_path === source.path).map(c => <option key={c.id} value={c.id}>Revise: {c.payload.interpretation}</option>)}</select>
      <label htmlFor="claim-start">First source line</label><input id="claim-start" type="number" min={1} value={start} onChange={e => { setStart(Number(e.target.value)); setClaimConfirmed(false); }} required/>
      <label htmlFor="claim-end">Last source line</label><input id="claim-end" type="number" min={start} value={end} onChange={e => { setEnd(Number(e.target.value)); setClaimConfirmed(false); }} required/>
      <pre className="source-text">{quote}</pre>
      <label htmlFor="claim-text">Your interpretation</label><textarea id="claim-text" value={interpretation} onChange={e => { setInterpretation(e.target.value); setClaimConfirmed(false); }} maxLength={2000} required/>
      <label htmlFor="claim-scope">Scope and applicability</label><textarea id="claim-scope" value={scope} onChange={e => { setScope(e.target.value); setClaimConfirmed(false); }} maxLength={1000} required/>
      <label htmlFor="claim-classification">How the source states this claim</label><select id="claim-classification" value={classification} onChange={e => { setClassification(e.target.value); setClaimConfirmed(false); }} required><option value="">Choose after reading the source</option><option value="EXPLICIT">Explicit in the passage</option><option value="INFERRED">Inferred interpretation</option><option value="AMBIGUOUS">Ambiguous</option></select>
      <label htmlFor="claim-boundary">Decision-time basis</label><select id="claim-boundary" value={basis} onChange={e => { setBasis(e.target.value); setClaimConfirmed(false); }}><option value="UNKNOWN">Unknown (no timestamp invented)</option><option value="DECLARED_ADOPTION_TIME">Declared adoption time, not independently verified</option><option value="DECLARED_RECORD_PROXY">Declared record-time proxy, not actual adoption</option></select>
      {basis !== "UNKNOWN" && <><label htmlFor="claim-cutoff">Declared time (local time, stored as UTC)</label><input id="claim-cutoff" type="datetime-local" value={cutoff} onChange={e => { setCutoff(e.target.value); setClaimConfirmed(false); }} required/><label htmlFor="claim-cutoff-reason">Source and limits of this timestamp</label><textarea id="claim-cutoff-reason" value={boundaryReason} onChange={e => { setBoundaryReason(e.target.value); setClaimConfirmed(false); }} maxLength={2000} required/></>}
      <label className="review-check"><input type="checkbox" checked={claimConfirmed} onChange={e => setClaimConfirmed(e.target.checked)} required/>I reviewed the selected passage and wrote this interpretation and scope.</label>
      <button disabled={saving || !actor.trim() || !claimConfirmed}>Save source interpretation</button>
    </form></details>
    <details><summary>Review a claim against a committed patch</summary>
      <label htmlFor="review-claim">Source interpretation</label><select id="review-claim" value={claimId} onChange={e => { setClaimId(e.target.value); setReviewConfirmed(false); setResolutionConfirmed(false); }}><option value="">Choose an interpretation</option>{claims.map(c => <option key={c.id} value={c.id}>{c.payload.interpretation}</option>)}</select>
      {selectedClaim && <><p>Source: <code>{selectedClaim.payload.document_path}</code>, lines {selectedClaim.payload.start_line}-{selectedClaim.payload.end_line}</p><p>Scope: {selectedClaim.payload.scope}</p><pre className="source-text">{selectedClaim.payload.source_quote}</pre></>}
      <label htmlFor="review-patch">Actual patch</label><select id="review-patch" value={patchId} onChange={e => { setPatchId(e.target.value); setReviewConfirmed(false); setResolutionConfirmed(false); }}><option value="">Choose a materialized patch</option>{availablePatches.map(p => <option key={p.commit_sha + p.path} value={p.commit_sha + ":" + p.path}>{p.path} | {p.commit_sha.slice(0, 12)}</option>)}</select>
      {selectedPatch && <pre className="source-text">{selectedPatch.patch}</pre>}
      {task && <p>Review state: <strong>{task.state}</strong>. Finalized relation: {task.finalized_relation_label || "none"}. Temporal applicability is not verified by this relation view; see the separate assessment checks.</p>}
      <form onSubmit={submitRelation}><label htmlFor="relation-label">Your relation label</label><select id="relation-label" value={label} onChange={e => { setLabel(e.target.value); setReviewConfirmed(false); }} required><option value="">Choose after reviewing both sources</option>{labels.map(l => <option key={l}>{l}</option>)}</select><label htmlFor="relation-rationale">Source-based rationale</label><textarea id="relation-rationale" value={rationale} onChange={e => { setRationale(e.target.value); setReviewConfirmed(false); }} maxLength={3000} required/>
      <label className="review-check"><input type="checkbox" checked={reviewConfirmed} onChange={e => setReviewConfirmed(e.target.checked)} required/>I reviewed the interpretation and exact patch. This is my original relation judgment.</label><button disabled={saving || !actor.trim() || !claimId || !selectedPatch || !reviewConfirmed}>{prior ? "Save a review revision" : "Save original review"}</button></form>
      <details><summary>Record explicit adjudication or leave unresolved</summary><p>Original annotations remain unchanged. A new annotation invalidates an adjudication based on an older review set. This is not independent research verification.</p><form onSubmit={submitResolution}><label htmlFor="resolution-label">Adjudicated relation</label><select id="resolution-label" value={resolutionLabel} onChange={e => { setResolutionLabel(e.target.value); setResolutionConfirmed(false); }} required><option value="">Choose a resolution</option>{[...labels, "UNRESOLVED"].map(l => <option key={l}>{l}</option>)}</select><label htmlFor="resolution-reason">Adjudication rationale</label><textarea id="resolution-reason" value={resolutionReason} onChange={e => { setResolutionReason(e.target.value); setResolutionConfirmed(false); }} required maxLength={3000}/><label className="review-check"><input type="checkbox" checked={resolutionConfirmed} onChange={e => setResolutionConfirmed(e.target.checked)} required/>I reviewed the original annotations and explicitly record this resolution.</label><button disabled={saving || !actor.trim() || !task?.source_annotation_ids.length || !resolutionConfirmed}>Save adjudication</button></form></details>
    </details>
    <AssessmentPanel apiKey={apiKey} claims={claims.map(c => ({ id: c.id, interpretation: c.payload.interpretation || c.id }))} actorLabel={actor} entryMethod={recordedVia} confirmationNote={confirmationNote} reviewVersion={data?.records.length || 0} onSpecSaved={load}/>
    <details><summary>Preserved interpretations and original annotations</summary>{data?.records.map(r => <article key={r.id} id={"review-" + r.id}><strong>#{r.sequence_number} {r.kind} | {r.actor_label}</strong><p>{r.created_at} | {r.payload.origin}</p><p>{r.payload.interpretation || r.payload.relation_label || r.payload.resolved_label}</p><p>{r.payload.rationale || r.payload.scope}</p><code>{r.id}</code>{r.claim_id && <p>Interpretation: <a href={"#review-" + r.claim_id}>{r.claim_id}</a></p>}{(r.payload.supersedes_claim_id || r.payload.supersedes_review_id) && <p>Revises: <a href={"#review-" + (r.payload.supersedes_claim_id || r.payload.supersedes_review_id)}>{r.payload.supersedes_claim_id || r.payload.supersedes_review_id}</a></p>}{r.payload.source_annotation_ids && <div>Original annotations: <ul>{r.payload.source_annotation_ids.map(id => <li key={id}><a href={"#review-" + id}>{id}</a></li>)}</ul></div>}{r.payload.document_path && <p><code>{r.payload.document_path}</code> | lines {r.payload.start_line}-{r.payload.end_line}</p>}{r.payload.source_blob_id && <details><summary>Exact source identity and declared time</summary><p>Snapshot: <code>{r.payload.snapshot_sha}</code></p><p>Git blob: <code>{r.payload.source_blob_id}</code></p><p>Document SHA-256: <code>{r.payload.document_sha256}</code></p><p>Decision-time basis: {r.payload.cutoff_basis}. Time: {r.payload.cutoff_time || "unknown"}. Temporal applicability is not verified.</p></details>}{r.payload.source_quote && <pre className="source-text">{r.payload.source_quote}</pre>}</article>)}</details>
  </section>;
}
function message(cause: unknown) { return cause instanceof Error ? cause.message : "Review request failed."; }
