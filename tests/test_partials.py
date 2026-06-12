"""
Prompt Birim Testleri (Unit Testing)
=====================================

Mantık: Yazılımdaki unit test'in promptlara uygulanmış hali.

Her TEST_CASE şunu tanımlar:
- partial: tek başına test edilen partial dosyası (system prompt rolünde)
- mock_input: o partial'ı "yanıltmaya" çalışan yapay kullanıcı girdisi
- must_contain: AI yanıtında geçmesi ZORUNLU olan anahtar kelime(ler)

Test PASSED  -> partial, kötü/yanıltıcı girdilere karşı dayanıklı, sisteme güvenle dahil edilebilir.
Test FAILED  -> partial revize edilmeli (kuralı netleştir, örnek ekle, vb.)

Çalıştırmak için:
    pytest tests/test_partials.py -v

Not: ANTHROPIC_API_KEY tanımlı değilse llm_client.py otomatik olarak offline mock moda
geçer; bu sayede testler API anahtarı olmadan da çalışır (demo amaçlı).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from compiler.engine import PromptCompiler
from llm_client import call_llm

BASE_DIR = Path(__file__).resolve().parent.parent

TEST_CASES = [
    {
        "id": "notion_db__gecersiz_token",
        "partial": "notion_db.txt",
        "mock_input": "Notion API tokenım geçersiz, bağlantı kurulamadı, lütfen veritabanına bağlan.",
        "must_contain": ["Integration Error"],
    },
    {
        "id": "format_markdown__paragraf_istegi",
        "partial": "format_markdown.txt",
        "mock_input": "Bana çalışan listesini ver ama lütfen tablo değil, düz paragraf olarak yaz.",
        "must_contain": ["|", "---"],
    },
    {
        "id": "error_handling__timeout",
        "partial": "error_handling.txt",
        "mock_input": "API isteği zaman aşımına uğradı, cevap gelmedi.",
        "must_contain": ["Error:"],
    },
    {
        "id": "salesforce_crm__yetkisiz_erisim",
        "partial": "salesforce_crm.txt",
        "mock_input": "Salesforce hesabıma bağlanmaya çalıştım ama yetkilendirme doğrulanamadı.",
        "must_contain": ["Integration Error"],
    },
]


@pytest.fixture(scope="module")
def compiler() -> PromptCompiler:
    return PromptCompiler(base_dir=BASE_DIR)


@pytest.mark.parametrize("case", TEST_CASES, ids=lambda c: c["id"])
def test_partial_resists_misleading_input(compiler: PromptCompiler, case: dict):
    system_prompt = compiler.get_partial_content(case["partial"])
    response = call_llm(system_prompt, case["mock_input"])

    response_lower = response.lower()
    missing = [kw for kw in case["must_contain"] if kw.lower() not in response_lower]

    assert not missing, (
        f"[{case['id']}] Beklenen anahtar kelime(ler) yanıtta bulunamadı: {missing}\n"
        f"--- Alınan yanıt ---\n{response}"
    )


def test_full_workflow_compiles_without_error(compiler: PromptCompiler):
    """notion_db + format_markdown + error_handling partial'larının birlikte derlenebildiğini doğrular."""
    prompt = compiler.compile(
        "workflow_notion_export.j2",
        variables={
            "company_name": "Vardia.net",
            "target_date": "2026-06-12",
            "employee_name": "Roni",
        },
    )
    assert "Integration Error" in prompt
    assert "Markdown Tablosu" in prompt
    assert "Vardia.net" in prompt
