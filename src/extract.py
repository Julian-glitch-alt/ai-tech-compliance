"""Turn uploaded policy documents and questionnaires into Section/Item objects.

Supported documents: PDF (.pdf), Word (.docx), Markdown/plain text (.md, .markdown, .txt),
JSON (.json: prior answers as [{question, answer, ...}], anything else as a config export).
Supported questionnaires: Excel (.xlsx, .xlsm), CSV/TSV (.csv, .tsv).

Section ids are reviewer-friendly: PDF sections are per page (`§p3`), Word sections are
per heading (`§2-encryption`), plain text keeps the existing `## §` / single-section rules.
"""

import csv
import io
import re
import unicodedata
import zipfile
from collections import Counter
from datetime import date, datetime
from pathlib import Path

from src import corpus
from src.schema import Item, Section

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024
MAX_PDF_PAGES = 200
MAX_QUESTION_ROWS = 300

DOCUMENT_EXTS = {".pdf", ".docx", ".md", ".markdown", ".txt", ".json"}
QUESTIONNAIRE_EXTS = {".xlsx", ".xlsm", ".csv", ".tsv"}


class ExtractError(ValueError):
    """A user-facing extraction problem (maps to HTTP 422)."""


def _doc_id(name: str) -> str:
    return corpus.doc_id_for(name)


def _slug(text: str, limit: int = 32) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    return slug[:limit].strip("-")


def _decode_text(data: bytes) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def _as_date(value) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return None


def _merge_dates(created, modified) -> tuple[date | None, date | None]:
    """Map file metadata to (doc_date, last_reviewed)."""
    created_date, modified_date = _as_date(created), _as_date(modified)
    doc_date = created_date or modified_date
    last_reviewed = modified_date or created_date
    return doc_date, last_reviewed


def _check_zip(data: bytes, label: str) -> None:
    """Reject archives that would expand to an unreasonable size (zip bombs)."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            total = sum(info.file_size for info in zf.infolist())
    except zipfile.BadZipFile as exc:
        raise ExtractError(f"{label}: file is not a valid Office document.") from exc
    if total > MAX_UNCOMPRESSED_BYTES:
        raise ExtractError(f"{label}: document expands to too much content.")


# --- PDF ---------------------------------------------------------------------

_PAGE_NUMBER = re.compile(r"^(?:page\s*)?\d+(?:\s*(?:of|/)\s*\d+)?$", re.IGNORECASE)


def _edge_key(line: str) -> str:
    """Normalize a header/footer candidate so 'Page 1 of 3' and 'Page 2 of 3' match."""
    text = unicodedata.normalize("NFKC", line).casefold()
    text = re.sub(r"\d+", "#", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text if any(ch.isalpha() for ch in text) else ""


def _clean_pdf_text(text: str) -> str:
    text = text.replace("\u00ad", "")
    text = text.replace("\ufb00", "ff").replace("\ufb01", "fi").replace("\ufb02", "fl").replace("\ufb03", "ffi").replace("\ufb04", "ffl")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Re-join words broken across a line: "encryp-\nted" -> "encrypted".
    text = re.sub(r"(\w)-[ \t]*\n[ \t]*(\w)", r"\1\2", text)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    cleaned = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", cleaned).strip()


def _strip_repeated_edges(pages: list[list[str]]) -> list[list[str]]:
    """Drop page numbers and headers/footers repeated on most pages."""
    if not pages:
        return pages
    repeated: set[str] = set()
    if len(pages) >= 2:
        counts: Counter[str] = Counter()
        for lines in pages:
            keys = {_edge_key(line) for line in lines[:2] + lines[-2:]}
            keys.discard("")
            counts.update(keys)
        threshold = max(2, (len(pages) + 1) // 2)
        repeated = {key for key, count in counts.items() if count >= threshold}
    result = []
    for lines in pages:
        if len(lines) <= 4:
            kept = [line for line in lines if not _PAGE_NUMBER.match(line) and _edge_key(line) not in repeated]
        else:
            head = [line for line in lines[:2] if not _PAGE_NUMBER.match(line) and _edge_key(line) not in repeated]
            middle = lines[2:-2]
            tail = [line for line in lines[-2:] if not _PAGE_NUMBER.match(line) and _edge_key(line) not in repeated]
            kept = head + middle + tail
        result.append([line for line in kept if line])
    return result


def _extract_pdf(name: str, data: bytes) -> list[Section]:
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover - dependency is in requirements.txt
        raise ExtractError("PDF support is not installed on the server.") from exc
    if not data.startswith(b"%PDF"):
        raise ExtractError(f"{name}: file is not a valid PDF.")
    try:
        reader = PdfReader(io.BytesIO(data))
    except Exception as exc:
        raise ExtractError(f"{name}: could not read PDF.") from exc
    if reader.is_encrypted:
        try:
            ok = reader.decrypt("")
        except Exception:
            ok = 0
        if not ok:
            raise ExtractError(f"{name}: PDF is password-protected; remove the password and upload again.")
    try:
        page_count = len(reader.pages)
    except Exception as exc:
        raise ExtractError(f"{name}: could not read PDF.") from exc
    if page_count > MAX_PDF_PAGES:
        raise ExtractError(f"{name}: PDF has too many pages (max {MAX_PDF_PAGES}).")
    raw_pages: list[list[str]] = []
    for page in reader.pages:
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        cleaned = _clean_pdf_text(text)
        raw_pages.append([line for line in cleaned.split("\n") if line.strip()] if cleaned else [])
    pages = _strip_repeated_edges(raw_pages)
    stem = Path(name).stem.strip() or name.strip() or "DOC"
    doc_id = _doc_id(name)
    created = modified = None
    meta = reader.metadata
    if meta is not None:
        try:
            created = meta.creation_date
        except Exception:
            created = None
        try:
            modified = meta.modification_date
        except Exception:
            modified = None
    doc_date, last_reviewed = _merge_dates(created, modified)
    sections = []
    for number, lines in enumerate(pages, 1):
        text = "\n".join(lines).strip()
        if not text:
            continue
        sections.append(
            Section(
                doc_id=doc_id,
                section_id=f"§p{number}",
                title=f"{stem} — page {number}",
                text=text,
                doc_date=doc_date,
                last_reviewed=last_reviewed,
            )
        )
    if not sections:
        raise ExtractError(
            f"{name}: no extractable text found (a scanned PDF needs OCR before upload)."
        )
    return sections


# --- DOCX --------------------------------------------------------------------


def _is_heading(paragraph) -> bool:
    style = getattr(paragraph, "style", None)
    if style is None:
        return False
    style_name = (getattr(style, "name", "") or "").strip().lower()
    if style_name == "title" or style_name.startswith("heading"):
        return True
    try:
        return style.paragraph_format.outline_level is not None
    except Exception:
        return False


def _docx_table_text(table) -> str:
    rows = []
    for row in table.rows:
        cells = [re.sub(r"\s+", " ", cell.text).strip() for cell in row.cells]
        if any(cells):
            rows.append(" | ".join(cells))
    return "\n".join(rows)


def _extract_docx(name: str, data: bytes) -> list[Section]:
    _check_zip(data, name)
    try:
        from docx import Document as DocxDocument
        from docx.table import Table
        from docx.text.paragraph import Paragraph
    except ImportError as exc:  # pragma: no cover - dependency is in requirements.txt
        raise ExtractError("Word support is not installed on the server.") from exc
    try:
        document = DocxDocument(io.BytesIO(data))
    except Exception as exc:
        raise ExtractError(f"{name}: could not read Word document.") from exc

    stem = Path(name).stem.strip() or name.strip() or "DOC"
    doc_id = _doc_id(name)
    try:
        core = document.core_properties
        doc_date, last_reviewed = _merge_dates(core.created, core.modified)
    except Exception:
        doc_date = last_reviewed = None
    blocks: list[tuple[str | None, str]] = []  # (heading or None, text)
    current: list[str] = []
    heading_count = 0

    def flush(heading: str | None) -> None:
        text = "\n".join(line for line in current if line.strip()).strip()
        if heading is not None or text:
            blocks.append((heading, text))

    pending_heading: str | None = None
    for child in document.element.body.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            paragraph = Paragraph(child, document)
            text = re.sub(r"[ \t]+", " ", paragraph.text).strip()
            if _is_heading(paragraph):
                flush(pending_heading)
                current = []
                pending_heading = text or "Section"
                heading_count += 1
            elif text:
                current.append(text)
        elif tag == "tbl":
            table_text = _docx_table_text(Table(child, document))
            if table_text:
                current.append(table_text)
    flush(pending_heading)

    if heading_count == 0:
        text = "\n\n".join(block[1] for block in blocks if block[1]).strip()
        if not text:
            raise ExtractError(f"{name}: no text found in Word document.")
        return [Section(doc_id=doc_id, section_id="§1", title=stem, text=text,
                        doc_date=doc_date, last_reviewed=last_reviewed)]

    sections = []
    ordinal = 0
    for heading, text in blocks:
        if heading is None:
            if not text:
                continue
            sections.append(
                Section(doc_id=doc_id, section_id="§0-preamble", title=f"{stem} — Preamble", text=text,
                        doc_date=doc_date, last_reviewed=last_reviewed)
            )
            continue
        ordinal += 1
        slug = _slug(heading)
        section_id = f"§{ordinal}-{slug}" if slug else f"§{ordinal}"
        sections.append(
            Section(
                doc_id=doc_id,
                section_id=section_id,
                title=f"{stem} — {heading}",
                text=text or heading,
                doc_date=doc_date,
                last_reviewed=last_reviewed,
            )
        )
    return sections


# --- Entry point -------------------------------------------------------------


def document_from_bytes(name: str, data: bytes) -> list[Section]:
    """Extract one uploaded document into Sections. Raises ExtractError on bad input."""
    clean_name = Path(name or "").name.strip()
    if not clean_name:
        raise ExtractError("Document is missing a file name.")
    if len(data) > MAX_FILE_BYTES:
        raise ExtractError(f"{clean_name}: file is larger than {MAX_FILE_BYTES // (1024 * 1024)} MB.")
    ext = Path(clean_name).suffix.lower()
    if ext not in DOCUMENT_EXTS:
        raise ExtractError(
            f"{clean_name}: unsupported document type '{ext or 'none'}'. "
            "Upload PDF, DOCX, Markdown (.md), plain text (.txt) or JSON (.json)."
        )
    if ext == ".pdf":
        return _extract_pdf(clean_name, data)
    if ext == ".docx":
        return _extract_docx(clean_name, data)
    text = _decode_text(data)
    if not text.strip():
        raise ExtractError(f"{clean_name}: document is empty.")
    return corpus.parse_document(clean_name, text)


# --- Questionnaires ----------------------------------------------------------

_ID_HEADERS = {"id", "qid", "question id", "item id", "ref", "ref no", "no", "no.", "number", "#", "code", "index"}
_QUESTION_HEADERS = {
    "question", "questions", "question text", "question / requirement", "control", "controls",
    "requirement", "requirements", "item", "items", "query", "prompt", "ask", "security question",
    "compliance question", "control question", "control requirement", "description", "text",
}
_TOPIC_HEADERS = {"topic", "category", "domain", "section", "area", "theme", "group", "framework", "control area"}


def _norm_header(value) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip().lower()
    return text.strip(":*").strip()


_QUESTION_WORD = re.compile(r"\b(question|questions|requirement|requirements|control|controls)\b")
_ID_WORD = re.compile(r"\b(id|ids|no|no\.|number|ref|ref no|code|index)\b")


def _is_question_header(cell: str) -> bool:
    """True for short header-like cells such as 'Question', 'Control requirement', 'Q. text'."""
    if not cell or len(cell) > 40 or cell.endswith((".", "?", "!")):
        return False
    if _ID_WORD.search(cell):
        return False
    return cell in _QUESTION_HEADERS or bool(_QUESTION_WORD.search(cell))


def _is_id_header(cell: str) -> bool:
    return cell in _ID_HEADERS or (bool(_ID_WORD.search(cell)) and len(cell) <= 30 and not cell.endswith("?"))


def _cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return re.sub(r"\s+", " ", str(value)).strip()


def _pick_columns(rows: list[list[str]]) -> tuple[int, int | None, int | None, int, int | None]:
    """Return (question_col, id_col, topic_col, first_data_row, header_row).

    `header_row` is the index of the header row, or None when the sheet has no header.
    """
    if not rows:
        raise ExtractError("Questionnaire is empty.")
    header_index = None
    for index, row in enumerate(rows[:5]):
        normalized = [_norm_header(cell) for cell in row]
        if any(_is_question_header(cell) for cell in normalized):
            header_index = index
            break

    if header_index is not None:
        header = [_norm_header(cell) for cell in rows[header_index]]
        question_col = next((col for col, cell in enumerate(header) if _is_question_header(cell)), None)
        id_col = next((col for col, cell in enumerate(header) if _is_id_header(cell)), None)
        topic_col = next((col for col, cell in enumerate(header) if cell in _TOPIC_HEADERS), None)
        if question_col is None:
            question_col = _widest_column(rows[header_index + 1 :])
        return question_col, id_col, topic_col, header_index + 1, header_index

    # No recognisable header: guess whether row 0 is a header, then take the text-heaviest column.
    first = rows[0]
    looks_like_header = (
        len(rows) > 1
        and any(cell for cell in first)
        and all(len(cell) <= 40 and not cell.endswith("?") for cell in first if cell)
        and any(
            cell and len(cell) > len(first[col] if col < len(first) else "")
            for col, cell in enumerate(rows[1])
        )
    )
    data_start = 1 if looks_like_header else 0
    if data_start >= len(rows):
        raise ExtractError("Questionnaire has a header row but no questions.")
    return _widest_column(rows[data_start:]), None, None, data_start, (0 if data_start == 1 else None)


def _widest_column(rows: list[list[str]]) -> int:
    if not rows:
        raise ExtractError("Questionnaire has no question rows.")
    width = max(len(row) for row in rows)
    best_col, best_score = 0, -1.0
    for col in range(width):
        values = [row[col] for row in rows if col < len(row) and row[col]]
        if not values:
            continue
        score = sum(len(value) for value in values) / len(values)
        if any(value.endswith("?") for value in values):
            score += 20
        if score > best_score:
            best_col, best_score = col, score
    if best_score < 0:
        raise ExtractError("Questionnaire has no question rows.")
    return best_col


def _rows_to_items_located(numbered: list[tuple[int | None, list[str]]]) -> tuple[list[Item], dict]:
    """Build Items and record where each came from.

    `numbered` is [(row number in the sheet or None, cells)]. Returns (items, location) where
    location has the 1-based question column, the 1-based header row (or None), and a map of
    item id -> 1-based row number.
    """
    numbered = [(number, row) for number, row in numbered if any(cell for cell in row)]
    if len(numbered) > MAX_QUESTION_ROWS + 5:
        raise ExtractError(f"Questionnaire has too many rows (max {MAX_QUESTION_ROWS}).")
    rows = [row for _, row in numbered]
    question_col, id_col, topic_col, start, header_index = _pick_columns(rows)
    # Never drop questions silently: count the rows that actually carry a question first.
    question_offsets = [
        offset
        for offset in range(start, len(rows))
        if question_col < len(rows[offset]) and rows[offset][question_col]
    ]
    if len(question_offsets) > MAX_QUESTION_ROWS:
        raise ExtractError(f"Questionnaire has too many rows (max {MAX_QUESTION_ROWS}).")
    items: list[Item] = []
    row_by_id: dict[str, int] = {}
    seen_ids: set[str] = set()
    for offset in question_offsets:
        row = rows[offset]
        text = row[question_col]
        n = len(items) + 1
        raw_id = row[id_col] if id_col is not None and id_col < len(row) else ""
        item_id = raw_id or f"Q{n:02d}"
        if item_id in seen_ids:
            item_id = f"Q{n:02d}"
            while item_id in seen_ids:
                item_id += "x"
        seen_ids.add(item_id)
        topic = (row[topic_col] if topic_col is not None and topic_col < len(row) else "") or "general"
        items.append(Item(id=item_id, text=text, topic=topic))
        number = numbered[offset][0]
        if number is not None:
            row_by_id[item_id] = number
    if not items:
        raise ExtractError("Questionnaire has no questions.")
    header_row = numbered[header_index][0] if header_index is not None else None
    location = {
        "question_col": question_col + 1,
        "header_row": header_row,
        "rows": row_by_id,
    }
    return items, location


def _rows_to_items(rows: list[list[str]]) -> list[Item]:
    items, _ = _rows_to_items_located([(None, row) for row in rows])
    return items


def _csv_rows(data: bytes) -> list[list[str]]:
    text = _decode_text(data)
    if not text.strip():
        raise ExtractError("Questionnaire is empty.")
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    reader = csv.reader(io.StringIO(text), dialect)
    return [[_cell(cell) for cell in row] for row in reader]


def _xlsx_sheet(data: bytes) -> tuple[str, list[tuple[int, list[str]]]]:
    """Pick the question sheet and return (sheet title, [(1-based row number, cells)])."""
    _check_zip(data, "questionnaire.xlsx")
    try:
        from openpyxl import load_workbook
    except ImportError as exc:  # pragma: no cover - dependency is in requirements.txt
        raise ExtractError("Excel support is not installed on the server.") from exc
    try:
        workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:
        raise ExtractError("questionnaire: could not read Excel file.") from exc
    try:
        best: tuple[str, list[tuple[int, list[str]]]] | None = None
        for sheet in workbook.worksheets:
            rows: list[tuple[int, list[str]]] = []
            for index, row in enumerate(sheet.iter_rows(values_only=True)):
                if index > MAX_QUESTION_ROWS + 5:
                    raise ExtractError(f"Questionnaire has too many rows (max {MAX_QUESTION_ROWS}).")
                rows.append((index + 1, [_cell(value) for value in row]))
            if any(any(cell for cell in row) for _, row in rows):
                best = (sheet.title, rows)
                # Prefer the first sheet whose header names a question column.
                header_cells = [_norm_header(cell) for _, row in rows[:5] for cell in row if cell]
                if any(_is_question_header(cell) for cell in header_cells):
                    return best
        if best:
            return best
    finally:
        workbook.close()
    raise ExtractError("Questionnaire is empty.")


def _xlsx_rows(data: bytes) -> list[list[str]]:
    return [row for _, row in _xlsx_sheet(data)[1]]


def questionnaire_location_from_bytes(name: str, data: bytes) -> dict:
    """Locate each question of an XLSX/XLSM questionnaire so results can be written back in.

    Returns {"sheet", "question_col" (1-based), "header_row" (1-based or None),
    "rows": {item_id: 1-based row number}}. Raises ExtractError on bad input.
    """
    clean_name = Path(name or "").name.strip()
    if not clean_name:
        raise ExtractError("Questionnaire is missing a file name.")
    if len(data) > MAX_FILE_BYTES:
        raise ExtractError(f"{clean_name}: file is larger than {MAX_FILE_BYTES // (1024 * 1024)} MB.")
    ext = Path(clean_name).suffix.lower()
    if ext not in {".xlsx", ".xlsm"}:
        raise ExtractError(f"{clean_name}: filling in a questionnaire needs an XLSX or XLSM file.")
    try:
        sheet_title, rows = _xlsx_sheet(data)
        _, location = _rows_to_items_located(rows)
    except ExtractError:
        raise
    except Exception as exc:
        raise ExtractError(f"{clean_name}: could not read questionnaire.") from exc
    location["sheet"] = sheet_title
    return location


def questionnaire_from_bytes(name: str, data: bytes) -> list[Item]:
    """Extract uploaded XLSX/CSV questionnaire into Items. Raises ExtractError on bad input."""
    clean_name = Path(name or "").name.strip()
    if not clean_name:
        raise ExtractError("Questionnaire is missing a file name.")
    if len(data) > MAX_FILE_BYTES:
        raise ExtractError(f"{clean_name}: file is larger than {MAX_FILE_BYTES // (1024 * 1024)} MB.")
    ext = Path(clean_name).suffix.lower()
    if ext not in QUESTIONNAIRE_EXTS:
        raise ExtractError(
            f"{clean_name}: unsupported questionnaire type '{ext or 'none'}'. Upload XLSX or CSV."
        )
    try:
        if ext in {".xlsx", ".xlsm"}:
            return _rows_to_items(_xlsx_rows(data))
        return _rows_to_items(_csv_rows(data))
    except ExtractError:
        raise
    except Exception as exc:
        raise ExtractError(f"{clean_name}: could not read questionnaire.") from exc
