"""Hybrid retrieval: BM25 keyword search + vector search, merged with reciprocal rank fusion.

Keyword search catches exact terms and figures ("adjusted EBIT", "2025"); vector search
catches paraphrases. Company filtering is deterministic (name matching), so a question
about Goodyear can never be answered from Michelin's report.
"""
import json
import re
import threading
from collections import Counter

from langchain_chroma import Chroma
from langchain_core.documents import Document
from pydantic import BaseModel
from rank_bm25 import BM25Okapi

from config.settings import COMPANIES, settings
from src.llm import chat_model
from src.pipeline.index import CHUNKS_FILE, COLLECTION, embeddings

TOKEN = re.compile(r"[a-z0-9]+(?:[.,][0-9]+)*")
PARENT_COMPANY = re.compile(r"parent[- ]company|statutory|compagnie g[ée]n[ée]rale|cgem", re.IGNORECASE)

EXPANSION_PROMPT = """Write 2 short search queries that would find the answer to this question in a company's \
annual report. Use the terminology annual reports use (for example: employees -> "global workforce", "headcount", "associates"; \
revenue -> "consolidated sales", "net sales"; profit -> "net income attributable to shareholders"). \
Keep every company name and year from the question.

Question: {question}"""


# Some reports write these out and others don't, so keyword search needs both forms
ABBREVIATIONS = {"capex": "capital expenditure", "opex": "operating expenses", "r&d": "research and development",
                 "sg&a": "selling, administrative and general expenses", "d&a": "depreciation and amortization",
                 "fcf": "free cash flow", "ocf": "operating cash flow", "eps": "earnings per share",
                 "cfo": "chief financial officer", "ceo": "chief executive officer", "cto": "chief technical officer"}
_BOTH_WAYS = {**ABBREVIATIONS, **{long: short.upper() for short, long in ABBREVIATIONS.items()}}
_EITHER_FORM = re.compile(r"(?<![\w&])(" + "|".join(sorted(map(re.escape, _BOTH_WAYS), key=len, reverse=True)) + r")(?![\w&])",
                          re.IGNORECASE)

# How a report names the role when it has no one with the Anglo-American title: German and French boards list
# members by responsibility ("Group Finance and Controlling")
ROLE_QUERIES = {"cfo": "member of the Executive Board responsible for finance",
                "ceo": "chairman of the Executive Board, managing chairman",
                "cto": "member of the executive committee responsible for research and development"}


def both_forms(query):
    """Add the other form of each abbreviation: "capex" -> "capex (capital expenditure)", "chief financial officer"
    -> "chief financial officer (CFO)"."""
    found = {m.group(0).lower() for m in _EITHER_FORM.finditer(query)}
    return _EITHER_FORM.sub(lambda m: m.group(0) if _BOTH_WAYS[m.group(0).lower()].lower() in found
                            else f"{m.group(0)} ({_BOTH_WAYS[m.group(0).lower()]})", query)


def role_queries(question):
    """One more search per executive title in the question, by company and responsibility."""
    q = question.lower()
    companies = " ".join(detect_companies(question)) if names_a_company(question) else ""
    return [f"{companies} {text}".strip() for short, text in ROLE_QUERIES.items()
            if re.search(rf"\b({short}|{ABBREVIATIONS[short]})s?\b", q)]


class SearchQueries(BaseModel):
    queries: list[str]


def tokenize(text):
    return TOKEN.findall(text.lower())


LETTERS = "abcdefghijklmnopqrstuvwxyzäöüéèàç"


def correct_word(word, vocabulary):
    """The likeliest word one typing slip away: a missing, doubled or swapped letter before a wrong one, then whichever
    the reports use most. The word itself if nothing fits."""
    splits = [(word[:i], word[i:]) for i in range(len(word) + 1)]
    slips = {a + c + b for a, b in splits for c in LETTERS}
    slips |= {a + b[1] + b[0] + b[2:] for a, b in splits if len(b) > 1}
    slips |= {a + b[1:] for a, b in splits if len(b) > 1 and b[0] == b[1]}
    wrong = {a + c + b[1:] for a, b in splits if b for c in LETTERS} | {a + b[1:] for a, b in splits if b}
    for candidates in (slips, wrong if len(word) > 3 else ()):  # short words are one letter from too many others
        known = [w for w in candidates if vocabulary.get(w, 0) >= 3]  # rarer than that may be a misread scan
        if known:
            return max(sorted(known), key=vocabulary.get)
    return word


def correct_spelling(question, vocabulary):
    """Correct the words no report contains. Only for keyword search, where such a word matches nothing anyway, so a
    wrong guess costs little; vector search copes with misspellings and keeps the question as typed."""
    return TOKEN.sub(lambda m: m.group(0) if len(m.group(0)) < 3 or not m.group(0).isalpha() or m.group(0) in vocabulary
                     else correct_word(m.group(0), vocabulary), question.lower())


_COMPANY_NAME = re.compile(r"\b(" + "|".join(re.escape(a) for meta in COMPANIES.values() for a in meta["aliases"])
                           + r")\b", re.IGNORECASE)


def names_a_company(question):
    """True if the question names one of the companies as a word ("conti", not "continue")."""
    return bool(_COMPANY_NAME.search(question))


def detect_companies(question):
    """Companies named in the question; all companies if none are named."""
    q = question.lower()
    found = [name for name, meta in COMPANIES.items() if any(a in q for a in meta["aliases"])]
    return found or list(COMPANIES)


def reciprocal_rank_fusion(rankings, k):
    """Merge ranked lists of ids. Items ranked high in either list rise to the top."""
    scores = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank + 1)
    return sorted(scores, key=scores.get, reverse=True)


def fuse(rankings, k, rrf_k):
    """The top k ids by rank fusion, plus any ranking's own best hit that didn't make the k.

    Fusion rewards ids that appear in several lists, so a passage only one search can find loses its place. Large
    tables of figures are the common case: they embed poorly, and Bridgestone's main results table came first by
    keyword yet fell out of the top 10 behind prose that both searches ranked lower. The best hits are added rather
    than swapped in, so nothing the searches agree on is lost; on average that's about one extra chunk.
    """
    fused = reciprocal_rank_fusion(rankings, rrf_k)
    best = {ranking[0] for ranking in rankings if ranking}
    return fused[:k] + [i for i in fused[k:] if i in best]


class HybridRetriever:
    def __init__(self):
        with open(settings.index_dir / CHUNKS_FILE, encoding="utf-8") as f:
            self.chunks = [json.loads(line) for line in f]
        self.by_id = {c["chunk_id"]: c for c in self.chunks}
        tokens = [tokenize(c["text"]) for c in self.chunks]
        self.bm25 = BM25Okapi(tokens)
        self.vocabulary = Counter(t for chunk in tokens for t in chunk)
        self.store = Chroma(collection_name=COLLECTION, embedding_function=embeddings(),
                            persist_directory=str(settings.index_dir))

    def _keyword(self, question, companies, scopes):
        scores = self.bm25.get_scores(tokenize(correct_spelling(question, self.vocabulary)))
        ranked = sorted(range(len(self.chunks)), key=lambda i: scores[i], reverse=True)
        hits = [self.chunks[i]["chunk_id"] for i in ranked
                if scores[i] > 0 and self.chunks[i]["company"] in companies and self.chunks[i]["scope"] in scopes]
        return hits[:settings.candidate_k]

    def _vector(self, question, companies, scopes):
        where = {"$and": [{"company": {"$in": companies}}, {"scope": {"$in": scopes}}]}
        docs = self.store.similarity_search(question, k=settings.candidate_k, filter=where)
        return [d.metadata["chunk_id"] for d in docs]

    def expand(self, question):
        """Extra search queries phrased the way annual reports word things. Falls back to none on error."""
        if not settings.query_expansion:
            return []
        try:
            llm = chat_model(settings.rewrite_model)
            return llm.with_structured_output(SearchQueries).invoke(EXPANSION_PROMPT.format(question=question)).queries[:2]
        except Exception:
            return []

    def _search(self, queries, companies, k, scopes):
        rankings = []
        for query in queries:
            rankings += [self._keyword(query, companies, scopes), self._vector(query, companies, scopes)]
        return fuse(rankings, k, settings.rrf_k)

    def retrieve(self, question, k=None):
        k = k or settings.retriever_k
        companies = detect_companies(question)
        # Parent-company statutory accounts are searched only when the question asks for them
        scopes = ["group", "parent_company"] if PARENT_COMPANY.search(question) else ["group"]
        queries = [both_forms(q) for q in [question] + self.expand(question)] + role_queries(question)
        named = companies if 1 < len(companies) < len(COMPANIES) else []
        if named:
            # Comparisons: search each named company separately, with the other names removed so they
            # don't skew keyword matching, and give each company its own share of the context
            per = max(4, k // len(named) + 2)
            ids = []
            for company in named:
                stripped = []
                for query in queries:
                    for other in named:
                        if other != company:
                            for alias in COMPANIES[other]["aliases"]:
                                query = re.sub(alias, "", query, flags=re.IGNORECASE)
                    stripped.append(query)
                ids += self._search(stripped, [company], per, scopes)
        else:
            ids = self._search(queries, companies, k, scopes)
        return [self._to_document(cid) for cid in ids]

    def _to_document(self, chunk_id):
        c = self.by_id[chunk_id]
        return Document(page_content=c["text"], metadata={key: v for key, v in c.items() if key != "text"})


_retriever = None
_retriever_lock = threading.Lock()


def get_retriever():
    """Shared retriever. Created once under a lock: concurrent first calls would race to open Chroma."""
    global _retriever
    with _retriever_lock:
        if _retriever is None:
            _retriever = HybridRetriever()
    return _retriever
