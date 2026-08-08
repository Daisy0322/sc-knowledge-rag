"""Generate Excel / PDF samples for multi-format ingest demos."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"


def write_excel() -> None:
    frame = pd.DataFrame(
        [
            {"物料类别": "标准件", "标准交期天": 14, "缓冲天": 3, "备注": "通用电子料"},
            {"物料类别": "长交期定制件", "标准交期天": 35, "缓冲天": 7, "备注": "模具/定制IC"},
            {"物料类别": "唯一来源关键料", "标准交期天": 42, "缓冲天": 10, "备注": "需启动双来源"},
        ]
    )
    path = RAW / "lead_time_tiers.xlsx"
    frame.to_excel(path, index=False)
    print(f"wrote {path}")


def write_pdf() -> None:
    """Write a minimal one-page PDF (English text for reliable extraction)."""
    stream = (
        "BT /F1 12 Tf 50 750 Td (Supplier Annual Score Policy) Tj T* "
        "(Score below 70 triggers review or exit evaluation.) Tj T* "
        "(Dimensions: OTIF, quality PPM, response, cost.) Tj ET"
    )
    parts = [
        b"1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n",
        b"2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj\n",
        (
            b"3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Contents 4 0 R /Resources<< /Font<< /F1 5 0 R >> >> >>endobj\n"
        ),
        (
            b"4 0 obj<< /Length "
            + str(len(stream)).encode()
            + b" >>stream\n"
            + stream.encode()
            + b"\nendstream\nendobj\n"
        ),
        b"5 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>endobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for part in parts:
        offsets.append(len(out))
        out.extend(part)
    xref_start = len(out)
    out.extend(f"xref\n0 {len(parts) + 1}\n".encode())
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode())
    out.extend(f"trailer<< /Size {len(parts) + 1} /Root 1 0 R >>\n".encode())
    out.extend(b"startxref\n")
    out.extend(str(xref_start).encode())
    out.extend(b"\n%%EOF\n")
    path = RAW / "supplier_score_policy.pdf"
    path.write_bytes(bytes(out))
    print(f"wrote {path}")


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    write_excel()
    write_pdf()
