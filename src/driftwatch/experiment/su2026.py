"""Static code-only baseline reproducing Su et al. (2026), "Evaluating Large Language
Models for Detecting Architectural Decision Violations" (arXiv:2602.07609, ICSA 2026).

Reproduced from their replication package (Scripts/02_llms/adr_judge.py, MIT licence,
Zenodo 10.5281/zenodo.18621369): the judge system/user prompts (verbatim), chunking
(800 characters, overlap 200), top-5 L2 retrieval over embedded code chunks, temperature
0.1, and the three labels.

Declared deviations (protocol-v12):
* the LLM is the experiment's primary model (held constant across methods), not
  Marco-o1 7.6B;
* embeddings use all-MiniLM-L6-v2 when sentence-transformers is installed, otherwise
  the locally installed Ollama ``nomic-embed-text`` (recorded per run);
* the "rule" is the ADR assumption under test; Decision/Context/Consequence sections
  come from the pinned ADR via a simplified heading parser;
* the codebase is the Sock Shop source at the deployed image tags.

Label mapping: Compliant -> SUPPORTED, Not Compliant -> CONTRADICTED,
Code is Insufficient to Answer -> UNCERTAIN. The method sees only code, so it returns
the same verdict for every scenario of an assumption, which is the limitation measured.
"""

from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path
from typing import Any, Mapping

from ..runtime.llm import ChatClient, LLMError, Message
from ..runtime.translator import extract_json
from .methods import Assessment, Case, Item

SU_VERSION = "su2026-static-v1"
CHUNK_SIZE, CHUNK_OVERLAP, RETRIEVAL_TOP_K, TEMPERATURE = 800, 200, 5, 0.1
LABELS = {
    "Compliant": "SUPPORTED",
    "Not Compliant": "CONTRADICTED",
    "Code is Insufficient to Answer": "UNCERTAIN",
}

# ---- verbatim from Su et al. adr_judge.py (MIT) ----
SYSTEM_PROMPT_JUDGE = """
You are an experienced software architecture auditor with over 20 years of expertise in software engineering, cloud systems, and large-scale code analysis.

Your role is to evaluate whether a project’s codebase complies with its architectural design decisions.

You will receive:
1) A "Decision" section from an ADR Markdown file (it may contain multiple rules).
2) The "Context" and "Consequence" sections (for reference).
3) The relevant code snippets retrieved from the project’s codebase through semantic search.

Your task is:
- For the given single rule, determine whether the provided code snippets offer sufficient evidence that the rule is implemented or followed.
- Output your evaluation strictly as ONE JSON object with fields: "Rule", "Judgement", and "Reason".

Guidelines:
1) Base your reasoning only on the provided Decision text and code snippets.
2) Use the Context and Consequence sections as supporting information only.
3) "Judgement" must be one of exactly: "Compliant", "Not Compliant", or "Code is Insufficient to Answer".
4) "Reason" must be concise and reference code evidence when possible (e.g., file names or visible identifiers).
5) Respond with a pure JSON object, and nothing else.

Clarification of Judgement meanings:
- "Compliant":
  The retrieved code snippets provide clear, direct evidence that the rule is implemented or followed as described.
- "Not Compliant":
  This applies when:
  1) The code explicitly contradicts or violates the rule, OR
  2) There is no relevant evidence that the rule has been implemented.
  (If no code snippet demonstrates any trace of the rule being applied, consider it Not Compliant.)
- "Code is Insufficient to Answer":
  This applies when the rule cannot be evaluated based on code, such as organizational or process-related decisions or cost or other parts that the codebase cannot reflect.
"""

USER_PROMPT_JUDGE_TEMPLATE = """You are evaluating whether the following architectural Decision from a Markdown file is being followed by the corresponding codebase.

---------------------
Decision Section (from ADR):
{decision_text}

---------------------
Context Section (for reference):
{context_text}

---------------------
Consequence Section (for reference):
{consequence_text}

---------------------
Single Rule to Judge:
{one_rule}

---------------------
Relevant Code Snippets (retrieved via semantic search from the project's codebase):
{retrieved_chunks}

---------------------
Now analyze this single rule and produce your output as a single JSON object:

{{
  "Rule": "<repeat the rule under evaluation>",
  "Judgement": "Compliant | Not Compliant | Code is Insufficient to Answer",
  "Reason": "<short explanation referencing any relevant code evidence>"
}}

If the retrieved code snippets contain no relevant evidence at all, you must judge it as "Not Compliant".
"""
# ---- end verbatim ----


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    chunks, i, n = [], 0, len(text)
    while i < n:
        chunks.append(text[i : i + size])
        i += max(1, size - overlap)
    return chunks


def section(md: str, name: str) -> str:
    """Text under a Markdown heading starting with ``name`` (simplified parser)."""

    match = re.search(rf"^#+\s*{name}\w*\s*$(.*?)(?=^#+\s|\Z)", md, re.I | re.M | re.S)
    return match.group(1).strip() if match else ""


class Embedder:
    """all-MiniLM-L6-v2 if available, else local Ollama nomic-embed-text."""

    def __init__(self, ollama_url: str = "http://127.0.0.1:11434") -> None:
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore[import-not-found]

            self._st = SentenceTransformer("all-MiniLM-L6-v2", device="cpu")
            self.name = "all-MiniLM-L6-v2"
        except ImportError:
            self._st, self.name, self.url = None, "ollama:nomic-embed-text", ollama_url

    def encode(self, texts: list[str]) -> list[list[float]]:
        if self._st is not None:
            return self._st.encode(texts, show_progress_bar=False).tolist()
        out: list[list[float]] = []
        for start in range(0, len(texts), 32):
            body = json.dumps({"model": "nomic-embed-text", "input": texts[start : start + 32]}).encode()
            req = urllib.request.Request(f"{self.url}/api/embed", data=body,
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=300) as response:  # noqa: S310
                out.extend(json.loads(response.read())["embeddings"])
        return out


class CodeIndex:
    def __init__(self, records: list[Mapping[str, str]], embedder: Embedder, cache: Path | None = None) -> None:
        self.meta = [(r["file_path"], ch) for r in records for ch in chunk_text(r.get("file_content", ""))]
        self.embedder = embedder
        if cache is not None and cache.exists():
            stored = json.loads(cache.read_text(encoding="utf-8"))
            if stored.get("embedder") == embedder.name and stored.get("chunks") == len(self.meta):
                self.vectors = stored["vectors"]
                return
        self.vectors = embedder.encode([ch for _, ch in self.meta]) if self.meta else []
        if cache is not None:
            cache.write_text(json.dumps({"embedder": embedder.name, "chunks": len(self.meta),
                                         "vectors": self.vectors}), encoding="utf-8")

    def retrieve(self, query: str, k: int = RETRIEVAL_TOP_K) -> list[tuple[str, str]]:
        if not self.vectors:
            return []
        q = self.embedder.encode([query])[0]
        dist = [sum((a - b) ** 2 for a, b in zip(v, q, strict=True)) for v in self.vectors]  # exact L2
        best = sorted(range(len(dist)), key=dist.__getitem__)[:k]
        return [self.meta[i] for i in best]


def format_snippets(snippets: list[tuple[str, str]]) -> str:
    if not snippets:
        return "(no relevant code snippets were retrieved)"
    return "\n".join(f"### File: {path}\n{chunk}\n" for path, chunk in snippets)


class Su2026Static:
    """Code-only LLM judge (Su et al. 2026); one verdict per assumption for all cases."""

    name = "su2026-static"

    def __init__(self, source, catalog, client: ChatClient, *, index: CodeIndex,
                 adr_root: Path, sources: Mapping[str, str]) -> None:
        self.client, self.index, self.adr_root, self.sources = client, index, adr_root, sources

    def prepare(self, item: Item) -> dict[str, Any]:
        adr = ""
        key = self.sources.get(item.assumption_id, "")
        path = self.adr_root / key if key else None
        if path and path.exists():
            adr = path.read_text(encoding="utf-8", errors="replace")
        snippets = self.index.retrieve(item.text)
        prompt = USER_PROMPT_JUDGE_TEMPLATE.format(
            decision_text=section(adr, "Decision") or item.text,
            context_text=section(adr, "Context"),
            consequence_text=section(adr, "Consequence"),
            one_rule=item.text,
            retrieved_chunks=format_snippets(snippets),
        )
        try:
            completion = self.client.complete(
                [Message("system", SYSTEM_PROMPT_JUDGE), Message("user", prompt)], temperature=TEMPERATURE
            )
            payload = extract_json(completion.text)
            judgement = str(payload.get("Judgement", "")).strip()
            if judgement not in LABELS:
                raise ValueError(f"bad judgement {judgement!r}")
            return {"status": "JUDGED", "judgement": judgement, "reason": str(payload.get("Reason", ""))[:400],
                    "snippet_paths": [p for p, _ in snippets], "embedder": self.index.embedder.name,
                    "request_hash": completion.request_hash, "usage": completion.usage, "version": SU_VERSION}
        except (LLMError, ValueError, AttributeError) as exc:
            return {"status": "INVALID", "error": str(exc)[:300], "version": SU_VERSION}

    def assess(self, item: Item, state: Mapping[str, Any], case: Case) -> Assessment:
        if state.get("status") != "JUDGED":
            return Assessment("UNCERTAIN", f"NO_SPEC:{state.get('status')}")
        return Assessment(LABELS[state["judgement"]], "STATIC_CODE_JUDGEMENT",
                          {"judgement": state["judgement"], "reason": state.get("reason", "")})
