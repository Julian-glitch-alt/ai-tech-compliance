"""Write Evidence Check results into the customer's own XLSX questionnaire.

The browser keeps the uploaded questionnaire and posts it back with the results, so the
API stays stateless and stores nothing. The workbook is untrusted input: the same size and
zip checks as extraction apply, existing cells and sheets are never rewritten, and every
string this module writes is neutralised against spreadsheet formula injection.
"""

import io
from pathlib import Path

from src import extract

STATUS_ANSWER = "Answer"
STATUS_REVIEW = "Needs review"
STATUS_CANNOT_CLAIM = "Cannot claim"
HEADERS = ["Status", "Answer", "Evidence", "Ask"]
MODES = {"all", "approved"}
MAX_QUOTE_CHARS = 300
MAX_CELL_CHARS = 32_767  # Excel's per-cell limit

XLSX_MEDIA = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
XLSM_MEDIA = "application/vnd.ms-excel.sheet.macroEnabled.12"

# Characters Excel treats as the start of a formula (or as a control prefix).
_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


class ExportError(ValueError):
    """A user-facing export problem (maps to HTTP 422)."""


def safe_text(value) -> str:
    """Return text that Excel will never run as a formula."""
    text = "" if value is None else str(value)
    text = text[:MAX_CELL_CHARS]
    if text[:1] in _FORMULA_START:
        return "'" + text
    return text


def filled_filename(filename: str) -> str:
    """Download name for the filled workbook, e.g. 'Security questionnaire - Evidence Check.xlsx'."""
    clean = Path(filename or "").name.strip() or "questionnaire.xlsx"
    path = Path(clean)
    return f"{path.stem} - Evidence Check{path.suffix.lower()}"


def _evidence(citations) -> str:
    lines = []
    for citation in citations or []:
        if not isinstance(citation, dict):
            continue
        doc = str(citation.get("doc_id") or "").strip()
        section = str(citation.get("section_id") or "").strip()
        quote = " ".join(str(citation.get("quote") or "").split())
        if len(quote) > MAX_QUOTE_CHARS:
            quote = quote[: MAX_QUOTE_CHARS - 1].rstrip() + "…"
        head = " ".join(part for part in (doc, section) if part)
        if not head and not quote:
            continue
        lines.append(f'{head}: "{quote}"' if quote else head)
    return "\n".join(lines)


def _ask(whom, what) -> str:
    who = str(whom or "").strip()
    thing = str(what or "").strip()
    if who and thing:
        return f"{who}: {thing}"
    return who or thing


def row_values(result: dict, mode: str) -> tuple[str, str, str, str]:
    """Return (Status, Answer, Evidence, Ask) for one result row.

    A human review always wins over the model verdict, using the same rule as the CSV
    export: only an approved (ACCEPT) item is ready to send. Rejected rows get no answer.
    An edited but not yet approved item keeps its wording as 'Needs review' in the full
    working file and stays blank in approved-only mode. Without a review, mode 'all'
    writes drafts (with 'Needs review' beside them) and mode 'approved' leaves unreviewed
    answers blank.
    """
    level = result.get("level")
    draft = str(result.get("draft_answer") or "").strip()
    evidence = _evidence(result.get("citations"))
    ask = _ask(result.get("ask_whom"), result.get("ask_what"))
    review = result.get("review") if isinstance(result.get("review"), dict) else None
    action = (review or {}).get("action")

    if action == "ACCEPT":
        answer = str(review.get("final_answer") or draft).strip()
        return STATUS_ANSWER, answer, evidence, ""
    if action == "EDIT":
        if mode == "approved":
            return STATUS_REVIEW, "", evidence, "Reviewer: approve the edited answer before sending"
        return STATUS_REVIEW, str(review.get("final_answer") or draft).strip(), evidence, ask
    if action == "REJECT":
        return STATUS_CANNOT_CLAIM, "", evidence, ask
    if level == "ANSWER":
        if mode == "approved":
            return STATUS_REVIEW, "", evidence, "Reviewer: approve the draft answer before sending"
        return STATUS_ANSWER, draft, evidence, ""
    if level == "REVIEW":
        return STATUS_REVIEW, (draft if mode == "all" else ""), evidence, ask
    return STATUS_CANNOT_CLAIM, "", evidence, ask


def build_filled_workbook(filename: str, data: bytes, results: list[dict], mode: str = "all") -> bytes:
    """Return the customer's workbook with Status/Answer/Evidence/Ask columns added.

    New columns go in the question sheet to the right of its last used column, so no
    existing cell, column, sheet or formula moves. Rows without a matching result are
    left exactly as they were.
    """
    clean_name = Path(filename or "").name.strip()
    if not clean_name:
        raise ExportError("Questionnaire is missing a file name.")
    ext = Path(clean_name).suffix.lower()
    if ext not in {".xlsx", ".xlsm"}:
        raise ExportError(f"{clean_name}: filling in a questionnaire needs an XLSX or XLSM file.")
    if mode not in MODES:
        raise ExportError("mode must be 'all' or 'approved'.")
    if len(data) > extract.MAX_FILE_BYTES:
        raise ExportError(f"{clean_name}: file is larger than {extract.MAX_FILE_BYTES // (1024 * 1024)} MB.")
    try:
        location = extract.questionnaire_location_from_bytes(clean_name, data)
    except extract.ExtractError as exc:
        raise ExportError(str(exc)) from exc

    by_id: dict[str, dict] = {}
    for result in results:
        if isinstance(result, dict) and result.get("id") is not None:
            by_id[str(result["id"])] = result

    try:
        from openpyxl import load_workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError as exc:  # pragma: no cover - dependency is in requirements.txt
        raise ExportError("Excel support is not installed on the server.") from exc
    try:
        workbook = load_workbook(io.BytesIO(data), keep_vba=(ext == ".xlsm"), data_only=False)
    except Exception as exc:
        raise ExportError(f"{clean_name}: could not read Excel file.") from exc

    try:
        sheet = workbook[location["sheet"]]
        header_row = location["header_row"]
        row_by_id = dict(location["rows"])
        if header_row is None:
            # No header row in the file: add one on top so the new columns are labelled.
            sheet.insert_rows(1)
            header_row = 1
            row_by_id = {item_id: row + 1 for item_id, row in row_by_id.items()}
        # Right after the last used column: never moves or overwrites the customer's columns.
        if sheet.max_column + len(HEADERS) > 16384:
            raise ExportError(f"{clean_name}: the question sheet has no free columns on the right for the results.")
        start_col = max(location["question_col"], sheet.max_column) + 1

        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill("solid", fgColor="5B1A3A")
        wrap = Alignment(wrap_text=True, vertical="top")
        for offset, label in enumerate(HEADERS):
            cell = sheet.cell(row=header_row, column=start_col + offset, value=label)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(vertical="center")
        for offset, width in enumerate((16, 52, 60, 34)):
            sheet.column_dimensions[get_column_letter(start_col + offset)].width = width

        for item_id, row_number in row_by_id.items():
            result = by_id.get(item_id)
            if result is None:
                continue
            for offset, value in enumerate(row_values(result, mode)):
                cell = sheet.cell(row=row_number, column=start_col + offset)
                text = safe_text(value)
                if text:
                    cell.value = text
                    cell.data_type = "s"  # belt and braces: stored as a string, never a formula
                    cell.alignment = wrap
                else:
                    cell.value = None

        out = io.BytesIO()
        workbook.save(out)
        return out.getvalue()
    except Exception as exc:
        raise ExportError(f"{clean_name}: could not write results into the workbook.") from exc
    finally:
        workbook.close()
