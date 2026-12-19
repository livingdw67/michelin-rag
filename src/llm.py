"""One place that creates every chat and embedding model, so a setting can switch providers.

With LLM_PROFILE=local (see config/settings.py) the app's models are served by a local
OpenAI-compatible server such as Ollama. The evaluation judge is set separately (JUDGE_BASE_URL), so it
stays the same whichever profile answers.
"""
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from config.settings import settings

# OpenAI-only options that local servers reject or don't implement
_OPENAI_ONLY = ("reasoning_effort", "use_responses_api")
# A small local model can loop inside a structured reply; cap it so the call fails instead of running forever
_LOCAL_MAX_TOKENS = 2048
# Ollama 0.40 intermittently rejects very large embedding requests (500 inputs); small batches don't trip it
_LOCAL_EMBEDDING_BATCH = 32


def chat_model(model=None, **kwargs):
    """A chat model for the app (answers, planning, query expansion, input classification)."""
    model = model or settings.chat_model
    if not settings.llm_base_url:
        return ChatOpenAI(model=model, api_key=settings.openai_api_key, **kwargs)
    for key in _OPENAI_ONLY:
        kwargs.pop(key, None)
    kwargs.setdefault("max_tokens", _LOCAL_MAX_TOKENS)
    if settings.llm_reasoning_effort:
        kwargs["reasoning_effort"] = settings.llm_reasoning_effort
    return ChatOpenAI(model=model, base_url=settings.llm_base_url, api_key=settings.llm_api_key or "local", **kwargs)


def judge_model():
    """The evaluation grader: OpenAI unless JUDGE_BASE_URL names another OpenAI-compatible server, whatever the
    app is running on."""
    if not settings.judge_base_url:
        return ChatOpenAI(model=settings.judge_model, api_key=settings.openai_api_key)
    kwargs = {"temperature": 0, "max_tokens": _LOCAL_MAX_TOKENS}
    if settings.judge_reasoning_effort:
        kwargs["reasoning_effort"] = settings.judge_reasoning_effort
    return ChatOpenAI(model=settings.judge_model, base_url=settings.judge_base_url,
                      api_key=settings.judge_api_key or "local", **kwargs)


def embeddings():
    if not settings.embedding_base_url:
        return OpenAIEmbeddings(model=settings.embedding_model, api_key=settings.openai_api_key)
    # Local servers take raw strings: skip LangChain's tiktoken pre-splitting, which sends token ids
    return OpenAIEmbeddings(model=settings.embedding_model, base_url=settings.embedding_base_url,
                            api_key=settings.llm_api_key or "local", check_embedding_ctx_length=False,
                            chunk_size=_LOCAL_EMBEDDING_BATCH)


def describe():
    """The models in use, for result files and reports."""
    return {"profile": settings.llm_profile, "chat_model": settings.chat_model, "rewrite_model": settings.rewrite_model,
            "embedding_model": settings.embedding_model, "judge_model": settings.judge_model,
            "judge_base_url": settings.judge_base_url or "openai"}
