"""The provider switch: LLM_PROFILE=local points the app at a local OpenAI-compatible server."""
from config.settings import BASE_DIR, Settings
from src import llm


def test_openai_is_the_default():
    s = Settings(_env_file=None)
    assert s.llm_profile == "openai" and s.llm_base_url == "" and s.index_dir == BASE_DIR / "vector_db"
    assert s.llm_reasoning_effort == ""  # OpenAI calls keep their own per-call reasoning effort


def test_local_profile_fills_ollama_defaults_and_keeps_a_separate_index():
    s = Settings(_env_file=None, llm_profile="local")
    assert s.llm_base_url == "http://localhost:11434/v1" and s.embedding_base_url == s.llm_base_url
    assert s.chat_model == s.rewrite_model == "qwen3-8b-12k" and s.embedding_model == "nomic-embed-text"
    assert s.llm_reasoning_effort == "none"  # qwen3's thinking takes over a minute per call
    assert s.index_dir == BASE_DIR / "vector_db_local" and s.company_names_overrule_off_topic
    assert s.judge_model == Settings(_env_file=None).judge_model  # the grader doesn't change


def test_explicit_settings_override_the_local_defaults():
    s = Settings(_env_file=None, llm_profile="local", chat_model="qwen2.5-7b-16k", llm_reasoning_effort="")
    assert s.chat_model == "qwen2.5-7b-16k" and s.rewrite_model == "qwen3-8b-12k"
    assert s.llm_reasoning_effort == ""  # round 1's qwen2.5 setup is still one setting away


def test_local_chat_model_drops_openai_only_options(monkeypatch):
    monkeypatch.setattr(llm.settings, "llm_base_url", "http://localhost:11434/v1")
    m = llm.chat_model("qwen2.5:7b", reasoning_effort="low", use_responses_api=True)
    assert m.model_name == "qwen2.5:7b"
    assert m.openai_api_base == "http://localhost:11434/v1"
    assert m.reasoning_effort is None and not m.use_responses_api
    assert m.max_tokens == 2048  # a looping structured reply fails instead of running forever


def test_local_embeddings_send_small_batches(monkeypatch):
    monkeypatch.setattr(llm.settings, "embedding_base_url", "http://localhost:11434/v1")
    assert llm.embeddings().chunk_size == 32


def test_judge_stays_on_openai_under_the_local_profile(monkeypatch):
    monkeypatch.setattr(llm.settings, "llm_base_url", "http://localhost:11434/v1")
    monkeypatch.setattr(llm.settings, "openai_api_key", "sk-test")
    assert llm.judge_model().openai_api_base is None


def test_a_local_reasoning_effort_is_passed_through(monkeypatch):
    monkeypatch.setattr(llm.settings, "llm_base_url", "http://localhost:11434/v1")
    assert llm.chat_model("qwen3-8b-12k", reasoning_effort="low").reasoning_effort is None  # OpenAI's value dropped
    monkeypatch.setattr(llm.settings, "llm_reasoning_effort", "none")
    assert llm.chat_model("qwen3-8b-12k", reasoning_effort="low").reasoning_effort == "none"


def test_judge_can_point_at_another_model_family(monkeypatch):
    monkeypatch.setattr(llm.settings, "judge_base_url", "http://localhost:11434/v1")
    monkeypatch.setattr(llm.settings, "judge_model", "qwen3-8b-judge")
    monkeypatch.setattr(llm.settings, "judge_reasoning_effort", "none")
    m = llm.judge_model()
    assert m.openai_api_base == "http://localhost:11434/v1" and m.model_name == "qwen3-8b-judge"
    assert m.temperature == 0 and m.reasoning_effort == "none" and m.max_tokens == 2048
