"""Jednostki generacji z tekstu jednolitego kodeksu (PDF z api.sejm.gov.pl/eli) — slayer#8.

Wejście: PDF obwieszczenia z tekstem jednolitym (born-digital, bez OCR). `pdftotext -layout`
-> czyszczenie (nagłówki stron "Dziennik Ustaw –N– Poz. X", bloki przypisów, wycentrowane
nagłówki KSIĘGA/TYTUŁ/DZIAŁ/Rozdział, znaczniki przypisów doklejone do słów, dzielenie wyrazów)
-> artykuły -> jednostki: każdy § (kodeksy) albo ustęp (ustawy: "1.", "1a." na początku wciętej
linii) osobno, artykuł bez podziału w całości. Artykuły i § "(uchylony)"
są pomijane. Indeksy górne `449[1]` -> `449¹`.

Wyjście: JSONL gotowy dla gen_legal_mcq.py (pola: id, act, article, para, cite, text,
article_text, eli, state, prefix).

Usage: build_code_units.py PDF --act k.c. --eli DU/2026/795 --prefix "Zgodnie z Kodeksem
       cywilnym," --out units.jsonl
"""

import argparse
import json
import re
import subprocess
from collections.abc import Iterator

SUP = str.maketrans("0123456789abcdefgh", "⁰¹²³⁴⁵⁶⁷⁸⁹ᵃᵇᶜᵈᵉᶠᵍʰ")
PAGE_HEADER = re.compile(r"^\f?\s*Dziennik Ustaw\s+–\s*\d+\s*–\s+Poz\.\s*\d+\s*$")
# Przypis: kolumna 0, "N)" + typowa formuła. Punkty treści też stoją w kolumnie 0 ("1) co do..."),
# więc samo "N)" nie wystarcza — formuły zebrane z 10 kodeksów (k.c., k.p.c., k.k., k.p.k., k.s.h.,
# k.p.a., k.r.o., k.p., k.w., u.s.p.).
FOOTNOTE_START = re.compile(
    r"^\d{1,3}\)\s+(?:W brzmieniu|W tym brzmieniu|Dodan|Zdanie |Ze zmian|Zmian[ay] |Przez art"
    r"|Utraci|Ustawa utraci|Z dniem|Oznaczeni|Obecnie|Uznan|Niniejsz|Uchylon\w* przez"
    r"|Wprowadzenie do|Rozdział dodany|Dział dodany|Wejdzie w|Tytuł (?:rozdziału|działu)"
    r"|Obowiązuje do|Na podstawie|Artykuł \d)")
ART_HEAD = re.compile(r"^\s{0,12}Art\.\s+(\d+[a-z]?(?:\[\d+[a-h]?\])?)\.(?:\d{1,3}\)(?:\s\d{1,3}\))*(?=\s))?\s*(.*)$")
PARA_HEAD = re.compile(r"^\s*§\s*(\d+[a-z]?(?:\[\d+[a-h]?\])?)\.(?:\d{1,3}\)(?=\s))?\s*(.*)$", re.S)
# Ustęp ustawy (nie kodeksu): "2. Treść", "1a. Treść" na początku wciętej linii.
UST_HEAD = re.compile(r"^(\d+[a-z]?(?:\[\d+[a-h]?\])?)\.(?:\d{1,3}\)(?=\s))?\s+(.*)$", re.S)
FOOTNOTE_MARK = re.compile(r"(?<=[^\s\d(§])\d{1,3}\)(?=[\s.,;:]|$)")
STATE_DATE = re.compile(r"stanu prawnego na dzień\s+(\d{1,2}\s+\w+\s+\d{4})\s*r\.")
NOTICE_DATE = re.compile(r"z dnia\s+(\d{1,2}\s+\w+\s+\d{4})\s*r\.")
# Ślady przypisu w treści jednostki (np. przypis przechodzący przez stronę) -> jednostka pomijana.
LEAK = re.compile(r"Dz\. Urz\. UE|Dodan\w* przez art\.|W brzmieniu ustalonym|Utracił moc z dniem")
CENTERED = 15  # wcięcie, od którego linia jest wycentrowanym nagłówkiem


def sup(token: str) -> str:
    """`449[1]` -> `449¹`, `598[11a]` -> `598¹¹ᵃ`."""
    return re.sub(r"\[(\d+[a-h]?)\]", lambda m: m.group(1).translate(SUP), token)


def resolve_flat(tokens: list[str]) -> list[str]:
    """Numery w kolejności tekstu -> postać z indeksem górnym. Część PDF-ów nie znakuje indeksu
    (`Art. 5761.` = art. 576¹, `§ 21` = § 2¹): token bez nawiasów, który da się podzielić na
    numer poprzedni + kolejny indeks (576 -> 576¹, 2¹ -> 2²), jest indeksem; inaczej zwykły numer."""
    out, prev = [], (0, 0)
    for tok in tokens:
        m = re.fullmatch(r"(\d+)([a-z]?)(?:\[(\d+)[a-h]?\])?", tok)
        if not m:
            out.append(sup(tok))
            continue
        digits, letter, marked = m.groups()
        if marked or letter:
            out.append(sup(tok))
            prev = (int(digits), int(marked) if marked else 0)
            continue
        split = next((k for k in range(1, len(digits)) if digits[k] != "0"
                      and int(digits[:k]) == prev[0] and int(digits[k:]) == prev[1] + 1), None)
        if split:
            out.append(digits[:split] + digits[split:].translate(SUP))
            prev = (int(digits[:split]), int(digits[split:]))
        else:
            out.append(digits)
            prev = (int(digits), 0)
    return out


def pdf_text(path: str) -> str:
    return subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True,
                          check=True).stdout


def legal_state(raw: str) -> str:
    """Data stanu prawnego z obwieszczenia; brak -> data samego obwieszczenia."""
    flat = re.sub(r"\s+", " ", re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", "", raw[:6000]))
    m = STATE_DATE.search(flat)
    if m:
        return f"stan prawny na dzień {m.group(1)} r."
    n = NOTICE_DATE.search(flat)
    return f"stan prawny wg obwieszczenia z dnia {n.group(1)} r." if n else "stan prawny: nieustalony"


def body_lines(raw: str) -> list[str]:
    """Linie treści załącznika: bez nagłówków stron, przypisów i wycentrowanych nagłówków."""
    lines = raw.split("\n")
    start = next(i for i, ln in enumerate(lines) if ART_HEAD.match(ln) and ART_HEAD.match(ln).group(1) == "1")
    out, in_footnote = [], False
    for ln in lines[start:]:
        if PAGE_HEADER.match(ln):
            in_footnote = False
            continue
        if FOOTNOTE_START.match(ln):
            in_footnote = True
        if in_footnote or not ln.strip():
            continue
        if len(ln) - len(ln.lstrip()) >= CENTERED:
            continue
        out.append(ln)
    return out


def articles(lines: list[str]) -> Iterator[tuple[str, list[str]]]:
    """(numer artykułu, linie artykułu) w kolejności tekstu."""
    num, buf = None, []
    for ln in lines:
        m = ART_HEAD.match(ln)
        if m:
            if num is not None:
                yield num, buf
            num, buf = m.group(1), [m.group(2)]
        elif num is not None:
            buf.append(ln)
    if num is not None:
        yield num, buf


def join_lines(lines: list[str]) -> str:
    """Skleja linie: dzielenie wyrazów, punkty, § i wcięte ustępy od nowej linii, reszta spacją."""
    text = ""
    for raw in lines:
        ln = re.sub(r"\s+", " ", raw).strip()
        if not ln:
            continue
        indented_ust = raw[:1].isspace() and UST_HEAD.match(ln)
        if text.endswith("-") and re.match(r"[a-ząćęłńóśźż]", ln) and re.search(r"\w-$", text):
            text = text[:-1] + ln
        elif indented_ust or re.match(r"^(§\s*\d|\d+[a-z]?(?:\[\d+[a-h]?\])?\)|[a-z]\)|–\s)", ln):
            text += "\n" + ln
        else:
            text += (" " if text else "") + ln
    return sup(FOOTNOTE_MARK.sub("", text)).strip()


def split_paragraphs(text: str) -> list[tuple[str | None, str]]:
    """[(oznaczenie, tekst)]: "§ 1" (kodeksy) albo "ust. 1" (ustawy); bez podziału ->
    [(None, cały tekst)]. Ustępy tylko gdy artykuł zaczyna się od "1." i każda część jest ustępem."""
    parts = [p.strip() for p in re.split(r"(?:^|\n)(?=§\s*\d)", text) if p.strip()]
    paras = [PARA_HEAD.match(p) for p in parts]
    if paras and all(paras):
        nums = resolve_flat([m.group(1) for m in paras])
        return [(f"§ {n}", m.group(2).strip()) for n, m in zip(nums, paras, strict=True)]
    parts = [p.strip() for p in re.split(r"\n(?=\d+[a-z]?(?:\[\d+[a-h]?\])?\.\s)", text) if p.strip()]
    usts = [UST_HEAD.match(p) for p in parts]
    if len(usts) > 1 and all(usts) and usts[0].group(1) == "1":
        nums = resolve_flat([m.group(1) for m in usts])
        return [(f"ust. {n}", m.group(2).strip()) for n, m in zip(nums, usts, strict=True)]
    return [(None, text)]


def is_repealed(text: str) -> bool:
    return bool(re.fullmatch(r"\(?(uchylony|uchylona|pominięty|utracił moc)\)?\.?", text.strip(),
                             flags=re.I))


def units_for_article(num: str, lines: list[str], meta: dict) -> list[dict]:
    text = join_lines(lines)
    art = sup(num)
    if is_repealed(text):
        return []
    article_text = f"Art. {art}.\n{text}"[:6000]
    out = []
    for para, ptext in split_paragraphs(text):
        if is_repealed(ptext) or len(ptext) < 15 or LEAK.search(ptext):
            continue
        cite = f"art. {art}" + (f" {para}" if para else "") + f" {meta['act']}"
        out.append({"id": re.sub(r"[^0-9a-z¹²³⁴⁵⁶⁷⁸⁹⁰ᵃᵇᶜᵈᵉᶠᵍʰ]+", "_", cite.lower()).strip("_"),
                    "act": meta["act"], "article": art, "para": para and para.split()[-1], "cite": cite,
                    "text": ptext, "article_text": article_text, "eli": meta["eli"],
                    "state": meta["state"], "prefix": meta["prefix"]})
    return out


def build(pdf: str, act: str, eli: str, prefix: str) -> tuple[list[dict], dict]:
    raw = pdf_text(pdf)
    meta = {"act": act, "eli": eli, "prefix": prefix,
            "state": f"tekst jednolity {eli} ({legal_state(raw)})"}
    arts = list(articles(body_lines(raw)))
    arts = list(zip(resolve_flat([n for n, _ in arts]), [ls for _, ls in arts], strict=True))
    units, seen_art, seen_cite, future = [], set(), set(), 0
    for num, lines in arts:
        # Tekst jednolity bywa z dwiema wersjami przepisu ("W tym brzmieniu obowiązuje do wejścia
        # w życie zmiany…"): pierwsze wystąpienie = obecne brzmienie, kolejne = przyszłe — pomijamy
        # cały powtórzony artykuł oraz powtórzony § w obrębie artykułu.
        if num in seen_art:
            future += 1
            continue
        seen_art.add(num)
        for u in units_for_article(num, lines, meta):
            if u["cite"] in seen_cite:
                future += 1
                continue
            seen_cite.add(u["cite"])
            units.append(u)
    missing = missing_articles(raw, units)
    return units, {"articles": len(arts), "units": len(units),
                   "skipped_later_versions": future, "missing_live_articles": missing,
                   "state": meta["state"]}


def missing_articles(raw: str, units: list[dict]) -> list[str]:
    """Kontrola pokrycia: obowiązujące nagłówki `Art. N.` w treści bez żadnej jednostki."""
    body = raw[raw.find("Załącznik do obwieszczenia"):]
    heads = re.findall(r"^\s{0,12}Art\.\s+(\d+[a-z]?(?:\[\d+[a-h]?\])?)\.(?:\d{1,3}\))?\s*(.*)$", body,
                       flags=re.M)
    nums = resolve_flat([n for n, _ in heads])
    live = {n for n, (_, rest) in zip(nums, heads, strict=True)
            if not re.match(r"\((uchylon|utraci|pominię)", rest)}
    got = {u["article"] for u in units}
    return sorted(live - got, key=lambda x: (int(re.match(r"\d+", x).group()), x))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("pdf")
    ap.add_argument("--act", required=True)
    ap.add_argument("--eli", required=True)
    ap.add_argument("--prefix", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    units, info = build(a.pdf, a.act, a.eli, a.prefix)
    with open(a.out, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(u, ensure_ascii=False) + "\n" for u in units)
    print(json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    main()
