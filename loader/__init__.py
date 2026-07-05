"""
Пакет loader содержит модули для загрузки и обработки документов.
"""

from .txt_loader import load_txt, clean_text
from .html_loader import load_html, clean_html_text, extract_metadata_from_html
from .pdf_loader import (
    load_pdf,
    load_pdf_by_pages,
    extract_pdf_metadata,
    clean_pdf_text,
    process_pdf,
    parse_technical_table,
)
from .json_loader import load_json, load_json_raw, load_json_records, json_to_text, extract_json_metadata
from .chunker import chunk_text, chunk_text_smart, create_chunks_with_metadata, chunk_pdf_blocks

__all__ = [
    # txt
    'load_txt',
    'clean_text',
    # html
    'load_html',
    'clean_html_text',
    'extract_metadata_from_html',
    # pdf — плоский текст
    'load_pdf',
    'load_pdf_by_pages',
    'extract_pdf_metadata',
    'clean_pdf_text',
    # pdf — структурированный
    'process_pdf',
    'parse_technical_table',
    # json
    'load_json',
    'load_json_raw',
    'load_json_records',
    'json_to_text',
    'extract_json_metadata',
    # chunker — обычный
    'chunk_text',
    'chunk_text_smart',
    'create_chunks_with_metadata',
    # chunker — для PDF-блоков
    'chunk_pdf_blocks',
]

