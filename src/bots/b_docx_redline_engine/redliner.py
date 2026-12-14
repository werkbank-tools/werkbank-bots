#!/usr/bin/env python3
"""
Werkbank Engine #51 — Deterministic .docx Redline & Contract Diff Engine.
Pure-Python zero-dependency word-level diff & native OOXML tracked-changes (.docx)
compiler emitting real <w:ins> and <w:del> XML revisions that open cleanly in
Microsoft Word, Google Docs, and Apple Pages.
"""
from __future__ import annotations

import base64
import difflib
import hashlib
import html
import io
import re
import zipfile
from datetime import datetime, timezone
from typing import Any
from xml.sax.saxutils import escape as xml_esc


SAMPLE_ORIGINAL = (
    "1. Payment Terms. Client shall pay all undisputed invoices within thirty (30) calendar days of receipt. "
    "Late balances accrue interest at 1.5% per month.\n"
    "2. Liability Cap. Vendor's aggregate liability under this Agreement shall not exceed the total fees paid "
    "by Client during the twelve (12) months preceding the claim.\n"
    "3. Termination. Either party may terminate this Agreement for convenience upon thirty (30) days written notice."
)

SAMPLE_REVISED = (
    "1. Payment Terms. Client shall pay all undisputed invoices within forty-five (45) calendar days of receipt. "
    "Late balances accrue interest at 1.0% per month after a ten (10) day cure period.\n"
    "2. Liability Cap. Vendor's aggregate liability under this Agreement shall not exceed two times (2x) the total fees paid "
    "by Client during the twelve (12) months preceding the claim, excluding gross negligence or data breach.\n"
    "3. Termination. Client may terminate this Agreement for convenience upon fifteen (15) days written notice; "
    "Vendor may terminate only for uncured material breach."
)


def _tokenize(text: str) -> list[str]:
    return re.findall(r"\S+|\s+", text)


def _zip_write_deterministic(zf: zipfile.ZipFile, filename: str, data: str | bytes) -> None:
    """Write a ZIP entry with a fixed timestamp so identical inputs yield byte-identical .docx files."""
    zi = zipfile.ZipInfo(filename=filename, date_time=(2027, 1, 1, 0, 0, 0))
    zi.compress_type = zipfile.ZIP_DEFLATED
    zi.external_attr = 0o644 << 16
    zf.writestr(zi, data.encode("utf-8") if isinstance(data, str) else data)


def diff_paragraphs(
    orig_text: str,
    rev_text: str,
    author: str = "Werkbank Redline Engine",
    timestamp_utc: str = "2027-01-01T00:00:00Z",
) -> dict[str, Any]:
    """Compute word-level deterministic redline operations per paragraph."""
    orig_paras = orig_text.splitlines() if orig_text else []
    rev_paras = rev_text.splitlines() if rev_text else []
    max_len = max(len(orig_paras), len(rev_paras), 1)
    while len(orig_paras) < max_len:
        orig_paras.append("")
    while len(rev_paras) < max_len:
        rev_paras.append("")

    ts = timestamp_utc
    rev_id = 1
    insertions = 0
    deletions = 0
    html_parts: list[str] = []
    docx_paras: list[str] = []
    changes_log: list[dict[str, Any]] = []

    for idx, (op, rp) in enumerate(zip(orig_paras, rev_paras), 1):
        a = _tokenize(op)
        b = _tokenize(rp)
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
        runs_xml: list[str] = []
        html_runs: list[str] = []

        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                chunk = "".join(a[i1:i2])
                if chunk:
                    runs_xml.append(f'<w:r><w:t xml:space="preserve">{xml_esc(chunk)}</w:t></w:r>')
                    html_runs.append(html.escape(chunk))
            elif tag in ("delete", "replace"):
                del_chunk = "".join(a[i1:i2])
                if del_chunk:
                    deletions += len([t for t in a[i1:i2] if t.strip()])
                    runs_xml.append(
                        f'<w:del w:id="{rev_id}" w:author="{xml_esc(author)}" w:date="{ts}">'
                        f'<w:r><w:rPr><w:color w:val="B91C1C"/><w:strike/></w:rPr>'
                        f'<w:delText xml:space="preserve">{xml_esc(del_chunk)}</w:delText></w:r></w:del>'
                    )
                    rev_id += 1
                    html_runs.append(f'<del class="rd-del">{html.escape(del_chunk)}</del>')
                    changes_log.append({"paragraph": idx, "type": "delete", "text": del_chunk.strip()})
                if tag == "replace":
                    ins_chunk = "".join(b[j1:j2])
                    if ins_chunk:
                        insertions += len([t for t in b[j1:j2] if t.strip()])
                        runs_xml.append(
                            f'<w:ins w:id="{rev_id}" w:author="{xml_esc(author)}" w:date="{ts}">'
                            f'<w:r><w:rPr><w:color w:val="15803D"/><w:u w:val="single"/></w:rPr>'
                            f'<w:t xml:space="preserve">{xml_esc(ins_chunk)}</w:t></w:r></w:ins>'
                        )
                        rev_id += 1
                        html_runs.append(f'<ins class="rd-ins">{html.escape(ins_chunk)}</ins>')
                        changes_log.append({"paragraph": idx, "type": "insert", "text": ins_chunk.strip()})
            elif tag == "insert":
                ins_chunk = "".join(b[j1:j2])
                if ins_chunk:
                    insertions += len([t for t in b[j1:j2] if t.strip()])
                    runs_xml.append(
                        f'<w:ins w:id="{rev_id}" w:author="{xml_esc(author)}" w:date="{ts}">'
                        f'<w:r><w:rPr><w:color w:val="15803D"/><w:u w:val="single"/></w:rPr>'
                        f'<w:t xml:space="preserve">{xml_esc(ins_chunk)}</w:t></w:r></w:ins>'
                    )
                    rev_id += 1
                    html_runs.append(f'<ins class="rd-ins">{html.escape(ins_chunk)}</ins>')
                    changes_log.append({"paragraph": idx, "type": "insert", "text": ins_chunk.strip()})

        docx_paras.append(f'<w:p>{"".join(runs_xml)}</w:p>')
        html_parts.append(f'<p>{"".join(html_runs)}</p>')

    return {
        "timestamp_utc": ts,
        "author": author,
        "paragraphs_compared": max_len,
        "words_inserted": insertions,
        "words_deleted": deletions,
        "revision_tags_count": rev_id - 1,
        "identical": (insertions == 0 and deletions == 0),
        "changes_log": [c for c in changes_log if c["text"]],
        "html_preview": "\n".join(html_parts),
        "docx_body_xml": "\n".join(docx_paras),
    }


def compile_redline_docx(payload: dict[str, Any]) -> dict[str, Any]:
    """Compile original + revised text into a real Word .docx with native tracked changes."""
    orig = str(payload.get("original_text") if payload.get("original_text") is not None else SAMPLE_ORIGINAL)
    rev = str(payload.get("revised_text") if payload.get("revised_text") is not None else SAMPLE_REVISED)
    title = str(payload.get("title") or "Werkbank Deterministic Contract Redline (2026/2027)")
    author = str(payload.get("author") or "Werkbank Redline Engine")
    timestamp_utc = str(payload.get("timestamp_utc") or "2027-01-01T00:00:00Z")

    diff = diff_paragraphs(orig, rev, author=author, timestamp_utc=timestamp_utc)

    header_p = (
        '<w:p><w:r><w:rPr><w:b/><w:sz w:val="28"/><w:color w:val="121417"/></w:rPr>'
        f'<w:t>{xml_esc(title)}</w:t></w:r></w:p>'
        '<w:p><w:r><w:rPr><w:i/><w:sz w:val="18"/><w:color w:val="64748B"/></w:rPr>'
        f'<w:t>Generated {diff["timestamp_utc"]} | Author: {xml_esc(author)} | '
        f'Inserted words: {diff["words_inserted"]} | Deleted words: {diff["words_deleted"]} | '
        'Native OOXML Tracked Changes (&lt;w:ins&gt; / &lt;w:del&gt;)</w:t></w:r></w:p>'
    )

    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f'<w:body>{header_p}{diff["docx_body_xml"]}'
        '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/>'
        '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/></w:sectPr>'
        '</w:body></w:document>'
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        _zip_write_deterministic(
            zf,
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>'
            '</Types>',
        )
        _zip_write_deterministic(
            zf,
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            '</Relationships>',
        )
        _zip_write_deterministic(
            zf,
            "word/_rels/document.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>'
            '</Relationships>',
        )
        _zip_write_deterministic(
            zf,
            "word/settings.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:trackRevisions/>'
            '</w:settings>',
        )
        _zip_write_deterministic(zf, "word/document.xml", doc_xml)

    docx_bytes = buf.getvalue()
    sha256 = hashlib.sha256(docx_bytes).hexdigest()
    return {
        "ok": True,
        "schema_version": "2.0.0",
        "engine": "docx_redline_engine",
        "version": "1.1.0",
        "year_basis": 2027,
        "title": title,
        "summary": {
            "paragraphs_compared": diff["paragraphs_compared"],
            "words_inserted": diff["words_inserted"],
            "words_deleted": diff["words_deleted"],
            "revision_tags_count": diff["revision_tags_count"],
            "identical": diff["identical"],
        },
        "changes_log": diff["changes_log"],
        "html_preview": diff["html_preview"],
        "docx_size_bytes": len(docx_bytes),
        "sha256": sha256,
        "proof_hash": sha256,
        "docx_base64": base64.b64encode(docx_bytes).decode("ascii"),
        "disclaimer": "Informational automated document comparison; not legal advice. Have qualified counsel review contract changes.",
    }
