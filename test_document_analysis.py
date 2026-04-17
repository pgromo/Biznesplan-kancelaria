"""
test_document_analysis.py
─────────────────────────
Testuje funkcję analyze_legal_document() z przewodnika
"Claude API w praktyce: 8 gotowych rozwiązań dla kancelarii prawnych"
na dwóch przykładowych dokumentach:
  1. umowa_o_swiadczenie_uslug_IT.txt  – umowa o świadczenie usług IT
  2. wezwanie_do_zaplaty.txt           – pismo: wezwanie do zapłaty

Wymagania:
  pip install anthropic pydantic
  export ANTHROPIC_API_KEY=sk-ant-...
"""

import json
import os
from pathlib import Path
from typing import Optional

import anthropic
from pydantic import BaseModel

from dotenv import load_dotenv
import os



# ─── Schema ──────────────────────────────────────────────────────────────────

class DocumentAnalysis(BaseModel):
    document_type: str
    parties: list[str]
    effective_date: Optional[str] = None
    expiration_date: Optional[str] = None
    subject_matter: str
    key_obligations: list[str]
    financial_terms: list[str]
    governing_law: Optional[str] = None
    risk_flags: list[str]


# ─── Core function ────────────────────────────────────────────────────────────

def analyze_legal_document(document_text: str) -> DocumentAnalysis:
    client = anthropic.Anthropic()

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        system=(
            "Jesteś starszym analitykiem prawnym w polskiej kancelarii prawnej. "
            "Specjalizujesz się w analizie umów (contracts), pism procesowych "
            "oraz korespondencji prawnej. "
            "Wyodrębniaj informacje precyzyjnie. Jeśli pole nie występuje w dokumencie, "
            "użyj null. Nigdy nie wymyślaj informacji. "
            "Wątpliwości zawsze odnotowuj w risk_flags. "
            "Odpowiadaj wyłącznie w formacie JSON."
        ),
        messages=[
            {
                "role": "user",
                "content": f"""Przeanalizuj poniższy dokument prawny i wyodrębnij kluczowe informacje.

Zwróć szczególną uwagę na:
- Wszystkie strony i ich role (wynajmujący/najemca, kupujący/sprzedający itp.)
- Daty: wejście w życie, wygaśnięcie, terminy odnowienia
- Warunki finansowe: kwoty, harmonogramy płatności, kary umowne
- Prawo właściwe i jurysdykcję
- Wszelkie niestandardowe lub ryzykowne postanowienia

Tekst dokumentu:
<document>
{document_text}
</document>

Zwróć obiekt JSON z dokładnie tymi polami:
- document_type: typ dokumentu prawnego (po polsku)
- parties: lista wszystkich stron wraz z rolami
- effective_date: data wejścia w życie (lub null)
- expiration_date: data wygaśnięcia (lub null)
- subject_matter: krótki opis celu dokumentu
- key_obligations: lista głównych zobowiązań każdej ze stron
- financial_terms: lista wszystkich warunków finansowych z kwotami
- governing_law: właściwe prawo/jurysdykcja (lub null)
- risk_flags: lista nietypowych, brakujących lub ryzykownych postanowień""",
            }
        ],
    )

    raw = response.content[0].text
    if "```json" in raw:
        raw = raw.split("```json")[1].split("```")[0]
    elif "```" in raw:
        raw = raw.split("```")[1].split("```")[0]

    data = json.loads(raw.strip())
    return DocumentAnalysis(**data)


# ─── Pretty printer ───────────────────────────────────────────────────────────

def print_analysis(name: str, analysis: DocumentAnalysis) -> None:
    SEP = "═" * 70
    sep = "─" * 70

    print(f"\n{SEP}")
    print(f"  ANALIZA: {name}")
    print(SEP)

    print(f"\n📄 Typ dokumentu : {analysis.document_type}")
    print(f"📌 Przedmiot     : {analysis.subject_matter}")
    print(f"⚖️  Prawo właściwe: {analysis.governing_law or '— nie określono —'}")
    print(f"📅 Data wejścia  : {analysis.effective_date or '— brak —'}")
    print(f"📅 Data wygaśnięcia: {analysis.expiration_date or '— brak —'}")

    print(f"\n{sep}")
    print("👥 STRONY UMOWY")
    print(sep)
    for party in analysis.parties:
        print(f"  • {party}")

    print(f"\n{sep}")
    print("💰 WARUNKI FINANSOWE")
    print(sep)
    for term in analysis.financial_terms:
        print(f"  • {term}")

    print(f"\n{sep}")
    print("📋 KLUCZOWE ZOBOWIĄZANIA")
    print(sep)
    for i, obligation in enumerate(analysis.key_obligations, 1):
        print(f"  {i}. {obligation}")

    print(f"\n{sep}")
    flag_icon = "🔴" if analysis.risk_flags else "✅"
    print(f"{flag_icon} FLAGI RYZYKA ({len(analysis.risk_flags)})")
    print(sep)
    if analysis.risk_flags:
        for flag in analysis.risk_flags:
            print(f"  ⚠️  {flag}")
    else:
        print("  Brak zidentyfikowanych ryzyk.")

    print()


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    # Ścieżki do dokumentów testowych
    # Przy uruchamianiu lokalnie zmień na właściwe ścieżki
    docs = {
        "Umowa o świadczenie usług IT": "umowa_o_swiadczenie_uslug_IT.txt",
        "Wezwanie do zapłaty":          "wezwanie_do_zaplaty.txt",
    }
    load_dotenv()
    print('Hello key')
    # print(os.getenv('ANTHROPIC_API_KEY'))
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("❌ Brak zmiennej środowiskowej ANTHROPIC_API_KEY")
        print("   Ustaw: export ANTHROPIC_API_KEY=sk-ant-...")
        return

    for display_name, filename in docs.items():
        path = Path(filename)
        if not path.exists():
            print(f"\n⚠️  Plik '{filename}' nie znaleziony – pomijam.")
            continue

        print(f"\n⏳ Analizuję: {filename} ...")
        text = path.read_text(encoding="utf-8")

        try:
            analysis = analyze_legal_document(text)
            print_analysis(display_name, analysis)

            # Opcjonalnie: zapisz JSON do pliku
            out_path = path.with_suffix(".analysis.json")
            out_path.write_text(
                json.dumps(analysis.model_dump(), ensure_ascii=False, indent=2),
                encoding="utf-8"
            )
            print(f"💾 Wynik JSON zapisano → {out_path}")

        except Exception as e:
            print(f"❌ Błąd podczas analizy '{filename}': {e}")


if __name__ == "__main__":
    main()
