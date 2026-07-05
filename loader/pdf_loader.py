"""
Загрузчик для PDF-файлов.
Извлекает текст из PDF с помощью pdfplumber с сохранением структуры страниц.

pdfplumber точнее обрабатывает сложные макеты (таблицы, колонки),
чем PyPDF2, и возвращает координаты символов, что позволяет получить
более чистый текст.

Основные режимы загрузки:
- load_pdf()          — плоский текст для передачи в стандартный чанкер
- load_pdf_by_pages() — список страниц с метаданными
- process_pdf()       — структурированные блоки по разделам (колонки + заголовки)
"""

import re
from collections import defaultdict
from pathlib import Path
from typing import List, Dict, Optional

try:
    import pdfplumber
except ImportError:
    raise ImportError(
        "Библиотека pdfplumber не установлена. "
        "Установите её командой: pip install pdfplumber"
    )


# ---------------------------------------------------------------------------
# Заголовки разделов, которые выделяются в PDF как структурные секции
# ---------------------------------------------------------------------------
_SECTION_HEADINGS = {
    "Описание",
    "Область применения",
    "Особенности применения",
    "Технические данные",
    "Разбавление",
    "Распыление",
}

# Строки-«мусор», которые не несут смысла
_NOISE_PATTERNS = [
    "PROFESSIONAL",
]


def _split_columns(words: list, page_width: float) -> tuple[list, list]:
    """Делит слова страницы на левую и правую колонки по середине."""
    left, right = [], []
    mid = page_width / 2
    for w in words:
        (left if w["x0"] < mid else right).append(w)
    return left, right


def _reconstruct_lines(words: list, y_tolerance: int = 3) -> List[str]:
    """Группирует слова в строки по вертикальной позиции (top)."""
    buckets: dict = defaultdict(list)
    for w in words:
        key = round(w["top"] / y_tolerance)
        buckets[key].append(w)

    lines = []
    for _, line_words in sorted(buckets.items()):
        line_words = sorted(line_words, key=lambda x: x["x0"])
        lines.append(" ".join(w["text"] for w in line_words))
    return lines


def _clean_line(text: str) -> Optional[str]:
    """
    Очищает одну строку: убирает мусор, нормализует пробелы.
    Возвращает None, если строку нужно пропустить.
    """
    text = re.sub(r"\s+", " ", text).strip()

    if len(text) < 2:
        return None
    if text.isdigit():
        return None
    if any(noise in text for noise in _NOISE_PATTERNS):
        return None

    # Исправление конкретных артефактов OCR
    text = text.replace("ДляП врноучтнрыенен", "Для внутренних")

    return text


def _is_heading(line: str) -> bool:
    return line.strip() in _SECTION_HEADINGS


def _is_bullet(line: str) -> bool:
    return line.strip().startswith("•")


def parse_technical_table(lines: List[str]) -> Dict[str, str]:
    """
    Парсит строки раздела «Технические данные» в словарь ключ→значение.

    Предполагает формат «Ключ Значение» (разделитель — первый пробел).
    Ключи короче 25 символов считаются валидными полями таблицы.

    Args:
        lines: Список строк раздела.

    Returns:
        Словарь вида {"Плотность": "≈1,37 кг/л (база BW)", ...}
    """
    table: Dict[str, str] = {}
    for line in lines:
        parts = line.split(" ", 1)
        if len(parts) == 2:
            key, value = parts
            if len(key) < 25:
                table[key.strip()] = value.strip()
    return table


def process_pdf(file_path: str) -> List[Dict[str, str]]:
    """
    Структурированное извлечение текста из PDF с учётом колонок и разделов.

    Анализирует расположение слов на странице, разделяет левую и правую
    колонки, восстанавливает строки и группирует их по именованным секциям
    (Описание, Технические данные и т.д.).

    Args:
        file_path: Путь к PDF-файлу.

    Returns:
        Список блоков вида::

            [
                {"section": "Технические данные", "content": "Плотность ..."},
                {"section": "Описание",            "content": "Особо прочная ..."},
                ...
            ]

    Raises:
        FileNotFoundError: Если файл не найден.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Файл не найден: {file_path}")

    structured: List[Dict[str, str]] = []

    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            words = page.extract_words()
            left, right = _split_columns(words, page.width)

            lines = _reconstruct_lines(left) + _reconstruct_lines(right)

            current_section = "general"
            buffer: List[str] = []

            for raw_line in lines:
                line = _clean_line(raw_line)
                if not line:
                    continue

                if _is_heading(line):
                    if buffer:
                        structured.append({
                            "section": current_section,
                            "content": "\n".join(buffer),
                        })
                        buffer = []
                    current_section = line
                    continue

                if _is_bullet(line):
                    line = "- " + line.replace("•", "").strip()

                buffer.append(line)

            if buffer:
                structured.append({
                    "section": current_section,
                    "content": "\n".join(buffer),
                })

    return structured


def load_pdf(file_path: str, page_separator: str = "\n\n") -> str:
    """
    Загружает PDF-файл и извлекает из него весь текст.

    Текст каждой страницы объединяется в единую строку.
    Номера страниц не добавляются — результат передаётся в чанкер
    так же, как текст из TXT/HTML загрузчиков.

    Args:
        file_path: Путь к PDF-файлу.
        page_separator: Разделитель между страницами (по умолчанию двойной перенос).

    Returns:
        Очищенный объединённый текст всех страниц.

    Raises:
        FileNotFoundError: Если файл не найден.
        ValueError: Если файл не является PDF или повреждён.
        Exception: При других ошибках чтения.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Файл не найден: {file_path}")

    if path.suffix.lower() != ".pdf":
        raise ValueError(f"Ожидается PDF-файл, получен: {path.suffix}")

    try:
        page_texts = []

        with pdfplumber.open(file_path) as pdf:
            if len(pdf.pages) == 0:
                raise ValueError(f"PDF-файл не содержит страниц: {file_path}")

            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    page_texts.append(text)

        if not page_texts:
            raise ValueError(
                f"Не удалось извлечь текст из PDF: {file_path}. "
                "Возможно, документ содержит только изображения (сканы)."
            )

        combined = page_separator.join(page_texts)
        return clean_pdf_text(combined)

    except pdfplumber.exceptions.PDFSyntaxError as e:
        raise ValueError(f"Повреждённый или невалидный PDF: {file_path}. Детали: {e}")
    except Exception as e:
        raise Exception(f"Ошибка при чтении PDF '{file_path}': {e}")


def load_pdf_by_pages(file_path: str) -> list[dict]:
    """
    Загружает PDF постранично и возвращает список словарей.

    Полезно, когда нужно сохранить номер страницы в метаданных
    каждого чанка (например, для ссылок на источник в RAG-ответе).

    Args:
        file_path: Путь к PDF-файлу.

    Returns:
        Список словарей вида::

            [
                {"page": 1, "text": "...", "char_count": 342},
                {"page": 2, "text": "...", "char_count": 512},
                ...
            ]

    Raises:
        FileNotFoundError: Если файл не найден.
        ValueError: Если текст не удалось извлечь.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Файл не найден: {file_path}")

    pages = []

    try:
        with pdfplumber.open(file_path) as pdf:
            for i, page in enumerate(pdf.pages, start=1):
                text = page.extract_text()
                if text:
                    cleaned = clean_pdf_text(text)
                    if cleaned:
                        pages.append({
                            "page": i,
                            "text": cleaned,
                            "char_count": len(cleaned),
                        })
    except Exception as e:
        raise Exception(f"Ошибка при чтении PDF '{file_path}': {e}")

    if not pages:
        raise ValueError(
            f"Не удалось извлечь текст из PDF: {file_path}. "
            "Возможно, документ содержит только изображения (сканы)."
        )

    return pages


def extract_pdf_metadata(file_path: str) -> dict:
    """
    Извлекает метаданные из PDF (автор, заголовок, дата создания и др.).

    Args:
        file_path: Путь к PDF-файлу.

    Returns:
        Словарь с метаданными. Отсутствующие поля не включаются.
    """
    metadata: dict = {}

    try:
        with pdfplumber.open(file_path) as pdf:
            raw_meta = pdf.metadata or {}
            page_count = len(pdf.pages)

        metadata["page_count"] = page_count

        field_map = {
            "Title": "title",
            "Author": "author",
            "Subject": "subject",
            "Creator": "creator",
            "Producer": "producer",
            "CreationDate": "creation_date",
            "ModDate": "mod_date",
        }

        for pdf_key, meta_key in field_map.items():
            value = raw_meta.get(pdf_key)
            if value and str(value).strip():
                metadata[meta_key] = str(value).strip()

    except Exception as e:
        print(f"Предупреждение: не удалось извлечь метаданные из '{file_path}': {e}")

    return metadata


def clean_pdf_text(text: str) -> str:
    """
    Очищает текст, извлечённый из PDF.

    Устраняет типичные артефакты PDF-парсинга: дефисы переноса слов,
    лишние пробелы, повторяющиеся пустые строки.

    Args:
        text: Сырой текст из pdfplumber.

    Returns:
        Очищенный текст.
    """
    # Убираем дефисы переноса слов (foo-\nbar → foobar)
    text = re.sub(r"-\s*\n\s*", "", text)

    # Нормализуем пробелы внутри строк
    text = re.sub(r" +", " ", text)

    # Убираем лишние пустые строки (оставляем не более двух подряд)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Обрезаем пробелы на концах строк
    lines = [line.strip() for line in text.split("\n")]
    lines = [line for line in lines if line]

    return "\n".join(lines).strip()


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Использование: python pdf_loader.py <путь_к_pdf>")
        sys.exit(1)

    pdf_path = sys.argv[1]

    print(f"Загружаем: {pdf_path}")
    text = load_pdf(pdf_path)
    print(f"Извлечено символов: {len(text)}")
    print("\nПервые 500 символов:")
    print(text[:500])

    print("\n\nМетаданные:")
    meta = extract_pdf_metadata(pdf_path)
    for k, v in meta.items():
        print(f"  {k}: {v}")
