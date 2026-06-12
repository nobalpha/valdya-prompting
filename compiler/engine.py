"""
Prompt Compiler Engine
======================

Bu modül, projenin "Prompt Derleyici Motoru" katmanını oluşturur.

İki çalışma modu vardır:

1. compile(template_name, variables)
   - templates/ klasöründeki bir .j2 dosyasını render eder.
   - Bu dosya, partials/ içindeki parçaları {% include "partials/xxx.txt" %}
     ile çağırır.

2. compile_from_partials(partial_names, variables, instruction)
   - UI'daki "Akış Editörü" (Workflow Builder) için: kullanıcı sürükle-bırak ile
     hangi partial'ları, hangi sırada kullanacağını seçer; sabit bir .j2 dosyasına
     gerek kalmadan bunlar birleştirilip tek bir prompt üretilir.

Her iki mod da Jinja2 değişken enjeksiyonunu (örn. {{ target_date }}) destekler,
böylece partial'ların içine de dinamik alanlar koyabilirsin.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from jinja2 import Environment, FileSystemLoader, StrictUndefined, TemplateNotFound


class PartialNotFoundError(Exception):
    pass


class PromptCompiler:
    def __init__(self, base_dir: str | Path = "."):
        self.base_dir = Path(base_dir).resolve()
        self.partials_dir = self.base_dir / "partials"
        self.templates_dir = self.base_dir / "templates"

        # FileSystemLoader'a base_dir veriyoruz ki şablonlar içinden
        # "partials/xxx.txt" şeklinde include yapılabilsin.
        self.env = Environment(
            loader=FileSystemLoader(str(self.base_dir)),
            autoescape=False,
            trim_blocks=True,
            lstrip_blocks=True,
            # Eksik bir değişken varsa sessizce boş string yerine hata fırlat,
            # yanlış konfigüre edilmiş bir workflow fark edilsin.
            undefined=StrictUndefined,
        )

    # ------------------------------------------------------------------ #
    # Listeleme yardımcıları (UI'daki "Prompt Kütüphanesi Paneli" için)
    # ------------------------------------------------------------------ #
    def list_partials(self) -> list[str]:
        if not self.partials_dir.exists():
            return []
        files = list(self.partials_dir.glob("*.txt")) + list(self.partials_dir.glob("*.md"))
        return sorted(p.name for p in files)

    def list_templates(self) -> list[str]:
        if not self.templates_dir.exists():
            return []
        return sorted(p.name for p in self.templates_dir.glob("*.j2"))

    # ------------------------------------------------------------------ #
    # İçerik okuma / yazma
    # ------------------------------------------------------------------ #
    def get_partial_content(self, name: str) -> str:
        path = self.partials_dir / name
        if not path.exists():
            raise PartialNotFoundError(f"Partial bulunamadı: {name}")
        return path.read_text(encoding="utf-8")

    def get_template_content(self, name: str) -> str:
        path = self.templates_dir / name
        if not path.exists():
            raise TemplateNotFound(name)
        return path.read_text(encoding="utf-8")

    def save_partial(self, name: str, content: str) -> Path:
        """UI'dan yeni bir partial eklemek / mevcut olanı güncellemek için."""
        self.partials_dir.mkdir(parents=True, exist_ok=True)
        path = self.partials_dir / name
        path.write_text(content, encoding="utf-8")
        return path

    def save_template(self, name: str, content: str) -> Path:
        self.templates_dir.mkdir(parents=True, exist_ok=True)
        path = self.templates_dir / name
        path.write_text(content, encoding="utf-8")
        return path

    # ------------------------------------------------------------------ #
    # Derleme (compile) - asıl iş burada oluyor
    # ------------------------------------------------------------------ #
    def compile(self, template_name: str, variables: dict | None = None) -> str:
        """Sabit bir .j2 şablonunu, partials içeren include'ları çözerek render eder."""
        variables = variables or {}
        template = self.env.get_template(f"templates/{template_name}")
        return template.render(**variables).strip() + "\n"

    def compile_from_partials(
        self,
        partial_names: Iterable[str],
        variables: dict | None = None,
        instruction: str = "",
    ) -> str:
        """
        Workflow Builder modu: seçilen partial'ları sırayla birleştirir,
        her birini değişkenlerle render eder, sona varsa serbest "GÖREV" talimatını ekler.
        """
        variables = variables or {}
        parts: list[str] = []

        for name in partial_names:
            raw = self.get_partial_content(name)
            rendered = self.env.from_string(raw).render(**variables)
            parts.append(rendered.strip())

        if instruction.strip():
            rendered_instruction = self.env.from_string(instruction).render(**variables)
            parts.append(rendered_instruction.strip())

        return "\n\n".join(parts) + "\n"

    def preview_template_variables(self, template_name: str) -> set[str]:
        """
        Bir şablonun (ve include ettiği partial'ların) hangi {{ değişken }}'leri
        beklediğini bulur. UI'da dinamik input alanları üretmek için kullanılır.
        """
        from jinja2 import meta

        source = self.get_template_content(template_name)
        # include edilen partial'ları da tarayalım ki onlardaki değişkenler de görünsün.
        all_vars: set[str] = set()

        ast = self.env.parse(source)
        all_vars |= meta.find_undeclared_variables(ast)

        for partial_name in self.list_partials():
            try:
                partial_source = self.get_partial_content(partial_name)
            except PartialNotFoundError:
                continue
            partial_ast = self.env.parse(partial_source)
            all_vars |= meta.find_undeclared_variables(partial_ast)

        return all_vars
