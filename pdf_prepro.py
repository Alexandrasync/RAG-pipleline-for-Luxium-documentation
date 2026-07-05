"""
Скрипт предобработки PDF для проверки пайплайна структурированного парсинга.

Запускайте напрямую, чтобы увидеть, как PDF разбивается на блоки и чанки:

    python pdf_prepro.py

Результат также сохраняется в output.txt.
"""

import sys
from pathlib import Path

from loader.pdf_loader import process_pdf
from loader.chunker import chunk_pdf_blocks

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PDF_PATH = "data/Luxium_3D_white.pdf"


if __name__ == "__main__":
    blocks = process_pdf(PDF_PATH)
    source_name = Path(PDF_PATH).name
    chunks = chunk_pdf_blocks(blocks, chunk_size=800, overlap=100, source=source_name)

    lines = ["=== BLOCKS ==="]
    for b in blocks:
        lines.append(f"section: {b['section']}")
        lines.append(b["content"])
        lines.append("")

    lines.append("=== CHUNKS ===")
    for c in chunks:
        lines.append(f"section: {c['metadata']['section']}")
        lines.append(c["text"])
        lines.append("")

    lines.append(f"Всего блоков: {len(blocks)}, чанков: {len(chunks)}")
    report = "\n".join(lines)

    out_path = Path("output.txt")
    out_path.write_text(report, encoding="utf-8")
    print(report)
    print(f"\nСохранено в {out_path.resolve()}")
