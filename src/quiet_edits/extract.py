"""Turn framework PDFs into numbered sentences with page and section.

Run:  python -m quiet_edits.extract

Each sentence gets an id such as p07-s03: PDF page 7, third sentence.
The result goes to raw/text/, which stays on your computer, because it
contains the companies' full text.
"""

import csv
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from quiet_edits.sources import DATA, RAW, load_lists, read_csv

TEXT = RAW / "text"
COLUMNS = ["sentence_id", "page", "section", "kind", "text"]
FIX_COLUMNS = ["document_id", "page", "extracted", "correct"]
SMALL_DIGITS = "⁰¹²³⁴⁵⁶⁷⁸⁹"
BULLET = re.compile(r"^\s*(?:[●•○◦▪■–-]|\d{1,2}[.)]|[a-z][.)]|\([a-z0-9]{1,3}\))\s+")
# A full stop after these does not end a sentence.
SHORT_FORMS = r"(?:e\.g|i\.e|etc|vs|cf|al|Dr|Mr|Ms|St|No|Fig|U\.S|U\.K)\.$"


def split_sentences(text):
    """Split a paragraph into sentences, keeping short forms such as "e.g."."""
    sentences, start = [], 0
    for match in re.finditer(r"[.!?][”\"’')\]]*(?:\d|\s?[⁰¹²³⁴⁵⁶⁷⁸⁹]){0,2}\s+(?=[“\"‘(\[]?[A-Z●•○])", text):
        before = text[start:match.start() + 1]
        list_marker = re.fullmatch(r"\(?[A-Za-z0-9]{1,2}\.", before.strip())
        if list_marker or re.search(SHORT_FORMS, before):
            continue
        sentences.append(text[start:match.end()].strip())
        start = match.end()
    sentences.append(text[start:].strip())
    return [sentence for sentence in sentences if sentence]


def tidy(text):
    """Remove control characters, repeated spaces and split footnote numbers."""
    text = re.sub(r"[\u200b\u200c\u200d\ufeff\x00-\x08\x0b-\x1f]", "", text)
    text = re.sub(rf"([{SMALL_DIGITS}]) (?=[{SMALL_DIGITS}])", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def mark_small_digits(chars):
    """Turn raised footnote numbers into ¹²³, so "level 4" + "16" is not "level 416"."""
    normal = None
    for char in chars:
        if normal and char["text"].isdecimal() and char["size"] < 0.8 * normal["size"] \
                and abs(char["top"] - normal["top"]) < normal["size"] / 2 \
                and char["bottom"] < normal["bottom"]:
            char["text"] = SMALL_DIGITS[int(char["text"])]
        elif char["text"].strip():
            normal = char


def load_fixes(document_id):
    """Return corrections for line endings that the PDF stores wrongly.

    A person can check each one by looking at the PDF page.
    """
    rows = read_csv(DATA / "text_fixes.csv", FIX_COLUMNS)
    return [row for row in rows if row["document_id"] == document_id]


def apply_fixes(pages, fixes):
    """Correct line endings. Stop if a correction no longer fits the text."""
    for fix in fixes:
        lines = [line for line in pages[int(fix["page"]) - 1]["lines"]
                 if line["text"].endswith(fix["extracted"])]
        if len(lines) != 1:
            raise ValueError(f"{fix['document_id']} page {fix['page']}: expected one line "
                             f"ending {fix['extracted']!r}, found {len(lines)}")
        lines[0]["text"] = lines[0]["text"][:-len(fix["extracted"])] + fix["correct"]


def edges_between_words(table, words):
    """Return a table's column edges, leaving out edges that cut through words.

    Some PDFs draw boxes that do not line up with their columns.
    """
    x0, top, x1, bottom = table.bbox
    inside = [w for w in words
              if w["x0"] >= x0 - 1 and w["x1"] <= x1 + 1 and top <= w["top"] <= bottom]
    edges = sorted({round(x) for cell in table.cells for x in (cell[0], cell[2])})
    return [edge for edge in edges
            if not any(w["x0"] + 1 < edge < w["x1"] - 1 for w in inside)]


def read_pages(path):
    """Return, for each page, its lines and tables.

    A line is {"text", "size", "bold", "top", "bottom"}. A table is
    {"top", "rows"}. Text inside a table is left out of the lines.
    """
    import pdfplumber  # imported here because it is slow to load

    pages, last_width = [], 0
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            mark_small_digits(page.chars)
            tables, boxes = [], []
            words = page.extract_words(x_tolerance=1.5)
            for table in page.find_tables():
                all_edges = {round(x) for c in table.cells for x in (c[0], c[2])}
                edges = edges_between_words(table, words)
                if 2 <= len(edges) < len(all_edges):
                    better = page.crop(table.bbox, strict=False).find_table({
                        "vertical_strategy": "explicit",
                        "explicit_vertical_lines": edges,
                    })
                    table = better or table
                rows = [[tidy(cell or "") for cell in row]
                        for row in table.extract(x_tolerance=1.5)]
                filled = sum(bool(cell) for row in rows for cell in row)
                width = max(map(len, rows), default=0)
                # A single row counts if it continues the previous page's table.
                continued = len(rows) == 1 and filled == width == last_width
                if width > 1 and (continued or (len(rows) > 1 and filled > 3)):
                    tables.append({"top": table.bbox[1], "rows": rows})
                    boxes.append(table.bbox)

            def outside(item, boxes=boxes):
                middle_y = (item["top"] + item["bottom"]) / 2
                middle_x = (item["x0"] + item["x1"]) / 2
                return not any(x0 <= middle_x <= x1 and top <= middle_y <= bottom
                               for x0, top, x1, bottom in boxes)

            lines = []
            for line in page.filter(outside).extract_text_lines(x_tolerance=1.5):
                chars = [c for c in line["chars"] if c["text"].strip()]
                text = tidy(line["text"])
                if not re.search(r"\w\w|\d", text):  # stray letters from watermarks
                    continue
                sizes = Counter(round(c["size"], 1) for c in chars)
                bold = sum("bold" in c["fontname"].lower() for c in chars)
                lines.append({
                    "text": text, "size": sizes.most_common(1)[0][0],
                    "bold": bold > 0.8 * len(chars),
                    "top": line["top"], "bottom": line["bottom"],
                })
            pages.append({"lines": lines, "tables": tables})
            last_width = len(tables[-1]["rows"][0]) if tables else 0
    return pages


def find_repeated_lines(pages):
    """Return page headers and footers: lines found on many pages."""
    counts = Counter()
    for page in pages:
        edges = page["lines"][:2] + page["lines"][-2:]
        counts.update({re.sub(r"\d+", "#", line["text"]) for line in edges})
    return {text for text, count in counts.items() if count >= max(3, len(pages) * 0.4)}


def number_sentences(pages):
    """Return one row per sentence, with its page and section."""
    repeated = find_repeated_lines(pages)
    sizes = Counter()
    for page in pages:
        for line in page["lines"]:
            sizes[line["size"]] += len(line["text"])
    body_size = sizes.most_common(1)[0][0]

    rows, section = [], ""
    for page_number, page in enumerate(pages, start=1):
        count, paragraph = 0, []

        def add(text, kind):
            nonlocal count
            for sentence in split_sentences(text) if kind != "heading" else [text]:
                count += 1
                rows.append({
                    "sentence_id": f"p{page_number:02}-s{count:02}",
                    "page": page_number, "section": section,
                    "kind": kind, "text": sentence,
                })

        def finish():
            if paragraph:
                add(" ".join(line["text"] for line in paragraph), "text")
                paragraph.clear()

        def add_table(table):
            for row in table["rows"]:
                for cell in row:
                    if cell:
                        add(cell, "table")

        tables = sorted(page["tables"], key=lambda table: table["top"])
        for line in page["lines"]:
            while tables and tables[0]["top"] < line["top"]:
                finish()
                add_table(tables.pop(0))
            if re.sub(r"\d+", "#", line["text"]) in repeated:
                continue
            large = line["size"] >= body_size + 1
            heading = len(line["text"]) < 110 and not line["text"].endswith((".", ",", ";")) \
                and re.search(r"[A-Za-z]{3}", line["text"]) \
                and (large or (line["bold"] and line["size"] >= body_size - 0.5))
            if heading:
                finish()
                section = line["text"]
                add(section, "heading")
                continue
            if paragraph:
                last = paragraph[-1]
                gap = line["top"] - last["bottom"]
                if BULLET.match(line["text"]) or gap > 0.8 * line["size"] \
                        or abs(line["size"] - last["size"]) > 0.9:
                    finish()
            paragraph.append(line)
        finish()
        for table in tables:
            add_table(table)
    return rows


def extract(document_id, raw=RAW):
    """Extract one PDF and save its sentences. Return the number saved."""
    pages = read_pages(raw / f"{document_id}.pdf")
    apply_fixes(pages, load_fixes(document_id))
    rows = number_sentences(pages)
    folder = raw / "text"
    folder.mkdir(exist_ok=True)
    with open(folder / f"{document_id}.csv", "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def documents_in(set_name="core"):
    """Return the document ids used by one set of pairs."""
    pairs = [pair for pair in load_lists()["pairs"] if pair["set"] == set_name]
    return [pair[end] for pair in pairs for end in ("from_document", "to_document")]


def main():
    documents = documents_in()
    missing = [name for name in documents if not (RAW / f"{name}.pdf").exists()]
    if missing:
        print("Missing files:", ", ".join(missing))
        print("Run: python -m quiet_edits.fetch")
        return 1
    with ProcessPoolExecutor(max_workers=3) as pool:
        for name, count in zip(documents, pool.map(extract, documents)):
            print(f"{name}: {count} sentences")
    return 0


if __name__ == "__main__":
    sys.exit(main())
