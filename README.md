# Prompt Partial Compiler

Jinja2'deki `{% include "partials/..." %}` mantığını prompt mühendisliğine taşıyan,
modüler ve test edilebilir bir prompt derleyici. Vardia.net gibi platformlardaki AI
chatbotlarının her seferinde uzun, keskin promptlar yazılmasına gerek kalmadan,
önceden test edilmiş kural bloklarını (partials) lego gibi birleştirip nihai,
yapılandırılmış bir prompt üretmesini sağlar.

## Klasör Yapısı

```
prompt_compiler/
├── partials/                  # Tek bir göreve odaklanan, test edilmiş kural blokları
│   ├── notion_db.txt
│   ├── format_markdown.txt
│   ├── error_handling.txt
│   └── salesforce_crm.txt
├── templates/                  # Partials'ları include eden, dinamik değişkenli ana şablonlar
│   ├── workflow_notion_export.j2
│   └── workflow_crm_summary.j2
├── compiler/
│   └── engine.py               # Prompt Derleyici Motoru (PromptCompiler sınıfı)
├── llm_client.py                # LLM çağrı katmanı (gerçek API ya da offline mock)
├── tests/
│   └── test_partials.py         # Prompt Birim Testleri (Unit Testing)
├── api.py                        # FastAPI: harici araç olarak servis edilebilen API
├── app.py                         # Streamlit: 3 panelli kullanıcı arayüzü
└── requirements.txt
```

## Kurulum

```bash
cd prompt_compiler
pip install -r requirements.txt
```

Gerçek model çağrıları için (opsiyonel):

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

Bu değişken tanımlı değilse sistem otomatik olarak **offline mock mod**a geçer;
Test Konsolu ve birim testler API anahtarı olmadan da çalışır (demo/geliştirme amaçlı).

## 1. Partial Ekleme

`partials/` klasörüne, tek bir göreve odaklanmış kısa ve keskin bir `.txt`/`.md`
dosyası ekle. İçinde Jinja2 değişkenleri de kullanabilirsin: `{{ company_name }}`.

## 2. Şablon (Template) Oluşturma

`templates/` klasöründe bir `.j2` dosyası oluştur ve partials'ları include et:

```jinja
{% include "partials/notion_db.txt" %}
{% include "partials/format_markdown.txt" %}
{% include "partials/error_handling.txt" %}

GÖREV: {{ company_name }} için {{ target_date }} tarihindeki kayıtları çek.
```

## 3. Python ile Derleme

```python
from compiler.engine import PromptCompiler

compiler = PromptCompiler(base_dir="prompt_compiler")

# Sabit şablondan
prompt = compiler.compile(
    "workflow_notion_export.j2",
    variables={"company_name": "Vardia.net", "target_date": "2026-06-12", "employee_name": "Roni"},
)

# Workflow Builder mantığıyla, partial'ları doğrudan seçerek
prompt = compiler.compile_from_partials(
    partial_names=["notion_db.txt", "format_markdown.txt", "error_handling.txt"],
    variables={"company_name": "Vardia.net", "target_date": "2026-06-12"},
    instruction="GÖREV: {{ company_name }} için {{ target_date }} tarihindeki kayıtları çek.",
)
```

## 4. Birim Testleri Çalıştırma

```bash
pytest tests/test_partials.py -v
```

Her test, bir partial'ı yanıltmaya çalışan mock bir kullanıcı girdisiyle çalıştırır
ve AI yanıtında zorunlu anahtar kelimelerin (örn. `"Integration Error"`) geçip
geçmediğini kontrol eder. PASSED olan partial'lar sisteme güvenle dahil edilebilir.

## 5. API Olarak Çalıştırma

```bash
uvicorn api:app --reload --port 8000
```

Sonra:

```bash
curl -X POST http://localhost:8000/compile \
  -H "Content-Type: application/json" \
  -d '{"template_name": "workflow_notion_export.j2", "variables": {"company_name": "Vardia.net", "target_date": "2026-06-12", "employee_name": "Roni"}}'
```

## 6. Arayüz (UI)

```bash
streamlit run app.py
```

- **Sol panel**: Prompt Kütüphanesi — partial'ları gör, seç, yenisini ekle.
- **Orta panel**: Akış Editörü — seçili partial'ları + dinamik değişkenleri birleştirip
  nihai prompt'u canlı önizle, `.txt` olarak indir.
- **Sağ panel**: Test Konsolu — seçili partial'ı mock girdiyle test et, PASSED/FAILED.

## Genişletme Önerileri

- `partials/` altına şirkete özel her entegrasyon için ayrı dosya ekle
  (örn. `hubspot.txt`, `zendesk.txt`, `whatsapp_template.txt`).
- `tests/test_partials.py` içindeki `TEST_CASES` listesine yeni partial'lar için
  yeni senaryolar ekle; CI'da `pytest` çalıştırarak her PR'da otomatik doğrula.
- `api.py`'deki `/compile-from-partials` endpoint'ini, Vardia.net'in chatbot
  orkestrasyon katmanından doğrudan çağırarak "tek include = koca kural seti"
  deneyimini canlıya taşı.
