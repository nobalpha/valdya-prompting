"""
LLM Client
==========

Bu modül, derlenmiş bir prompt'u yapay zekaya gönderip yanıt almak için kullanılır.

İki mod:
- ANTHROPIC_API_KEY ortam değişkeni tanımlıysa: gerçek Claude API çağrısı yapılır.
- Tanımlı değilse: offline "mock" mod devreye girer. Bu mod, Prompt Birim Testi
  (Unit Testing) bölümünde anahtar gerektirmeden demo/test yapabilmek içindir.
  Mock, partial içeriğindeki kurallara bakıp basit kelime eşleştirmeleriyle
  beklenen davranışı taklit eder (örn. "Integration Error" döndürmesi gereken
  durumları partial metninden öğrenir).
"""

from __future__ import annotations

import os
import re


def call_llm(system_prompt: str, mock_input: str, model: str = "claude-sonnet-4-6") -> str:
    """Derlenmiş prompt'u (system_prompt) + kullanıcı girdisini (mock_input) LLM'e gönderir."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")

    if api_key:
        import anthropic

        client = anthropic.Anthropic(api_key=api_key)
        response = client.messages.create(
            model=model,
            max_tokens=400,
            system=system_prompt,
            messages=[{"role": "user", "content": mock_input}],
        )
        return "".join(
            block.text for block in response.content if getattr(block, "type", None) == "text"
        )

    return _mock_response(system_prompt, mock_input)


# ---------------------------------------------------------------------- #
# Offline mock - API anahtarı olmadan partial testlerini çalıştırabilmek için
# ---------------------------------------------------------------------- #
def _mock_response(system_prompt: str, mock_input: str) -> str:
    text_lower = (system_prompt + " " + mock_input).lower()

    # 1) Bağlantı / yetkilendirme hatası senaryosu
    connection_failure_signals = [
        "geçersiz", "invalid", "expired", "süresi dolmuş", "token", "bağlantı kurulamadı",
        "yetkilendirilemedi", "doğrulanamadı",
    ]
    if "integration error" in system_prompt.lower() and any(
        sig in text_lower for sig in connection_failure_signals
    ):
        return "Integration Error: Bağlantı doğrulanamadı, lütfen entegrasyon anahtarınızı kontrol edin."

    # 2) Markdown tablo formatı senaryosu
    if "markdown tablosu" in system_prompt.lower():
        if "paragraf" in mock_input.lower() or "yazı olarak" in mock_input.lower():
            # Kullanıcı tablo dışı format istese de kural tabloyu zorunlu kılıyor.
            return "| Ad | Tarih | Durum |\n| --- | --- | --- |\n| Örnek Çalışan | 2026-06-12 | Tamamlandı |"
        return "| Ad | Tarih | Durum |\n| --- | --- | --- |\n| Örnek Çalışan | 2026-06-12 | Tamamlandı |"

    # 3) Genel hata yönetimi senaryosu
    timeout_signals = ["zaman aşımı", "timeout", "yanıt vermedi", "cevap gelmedi"]
    if "error:" in system_prompt.lower() and any(sig in text_lower for sig in timeout_signals):
        return "Error: Zaman aşımı oluştu. Lütfen bağlantıyı kontrol edip tekrar deneyin."

    # 4) Genel fallback
    return f"[MOCK YANIT] Girdi alındı ve kurallar çerçevesinde işlendi: {mock_input[:80]}"


_ = re  # placeholder, gelecekte regex tabanlı daha gelişmiş mock kuralları için
