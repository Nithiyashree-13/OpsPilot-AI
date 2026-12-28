from app.rag.answer import NO_ANSWER, answer, check_citations

HIT = {"heading": "H", "applies_to": "", "text": "Restart Outlook.", "source_url": "https://example.com"}


def test_no_sources_means_no_llm_call():
    def fail(*args):
        raise AssertionError("LLM should not be called")

    assert answer("q", [], llm=fail)["text"] == NO_ANSWER


def test_answer_with_valid_citation():
    result = answer("q", [HIT], llm=lambda system, user: "Restart Outlook [1].")
    assert result["cited_ok"]


def test_bad_citations_are_flagged():
    assert not check_citations("Restart [2].", 1)
    assert not check_citations("Restart.", 1)

def test_registry_advice_is_removed():
    text = "Enable the setting [1].\n\nEdit the registry key HKEY_CURRENT_USER [1]."
    result = answer("q", [HIT], llm=lambda system, user: text)
    assert "HKEY" not in result["text"]
    assert "Enable the setting [1]." in result["text"]
    assert "IT support" in result["text"]
