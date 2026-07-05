"""
Загрузчик для JSON-файлов из папки data.

Поддерживает структурированные документы с таблицами (например, defects.json):
каждая строка таблицы преобразуется в текстовый блок с полями defect, cause, solution.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Union


def load_json_raw(file_path: str) -> dict:
    """
    Загружает JSON-файл и возвращает его как словарь.

    Args:
        file_path: Путь к JSON-файлу.

    Returns:
        Распарсенный JSON-объект.

    Raises:
        FileNotFoundError: Если файл не найден.
        ValueError: Если файл не является валидным JSON.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Файл не найден: {file_path}")

    if path.suffix.lower() != ".json":
        raise ValueError(f"Ожидается JSON-файл, получен: {path.suffix}")

    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"Невалидный JSON в '{file_path}': {e}") from e


def _format_list(items: Union[List[str], str, None], prefix: str = "- ") -> str:
    """Форматирует список строк в текст с маркерами."""
    if not items:
        return ""
    if isinstance(items, str):
        return f"{prefix}{items.strip()}"
    return "\n".join(f"{prefix}{item.strip()}" for item in items if str(item).strip())


def _format_row(row: dict, table_name: str = "") -> str:
    """Преобразует одну строку таблицы дефектов в читаемый текстовый блок."""
    parts = []

    if table_name:
        parts.append(f"[{table_name}]")

    defect = row.get("defect", "").strip()
    if defect:
        parts.append(f"Дефект: {defect}")

    cause = _format_list(row.get("cause"))
    if cause:
        parts.append(f"Причины:\n{cause}")

    solution = _format_list(row.get("solution"))
    if solution:
        parts.append(f"Решение:\n{solution}")

    return "\n".join(parts)


def json_to_text(data: dict) -> str:
    """
    Преобразует JSON-документ в плоский текст для передачи в чанкер.

    Поддерживаемые форматы:
    - defects.json: поля title, description, note, tables[].rows[]
    - произвольный JSON: сериализуется в компактную строку

    Args:
        data: Распарсенный JSON-объект.

    Returns:
        Текстовое представление документа.
    """
    if not isinstance(data, dict):
        return json.dumps(data, ensure_ascii=False, indent=2)

    blocks: List[str] = []

    for field in ("title", "description", "note"):
        value = data.get(field)
        if value and str(value).strip():
            blocks.append(str(value).strip())

    tables = data.get("tables")
    if isinstance(tables, list):
        for table in tables:
            if not isinstance(table, dict):
                continue
            table_name = table.get("name", "").strip()
            rows = table.get("rows", [])
            if table_name:
                blocks.append(table_name)
            for row in rows:
                if isinstance(row, dict):
                    blocks.append(_format_row(row, table_name))

    if blocks:
        return "\n\n".join(blocks)

    return json.dumps(data, ensure_ascii=False, indent=2)


def load_json(file_path: str) -> str:
    """
    Загружает JSON-файл и возвращает плоский текст.

    Результат передаётся в чанкер так же, как текст из TXT/HTML/PDF загрузчиков.

    Args:
        file_path: Путь к JSON-файлу.

    Returns:
        Текстовое представление содержимого файла.
    """
    data = load_json_raw(file_path)
    return json_to_text(data)


def load_json_records(file_path: str) -> List[Dict[str, Any]]:
    """
    Загружает JSON и возвращает список записей по строкам таблиц.

    Каждая запись содержит текстовый блок и метаданные для RAG.

    Args:
        file_path: Путь к JSON-файлу.

    Returns:
        Список словарей вида::

            [
                {
                    "text": "[Таблица 1...]\\nДефект: ...\\nПричины: ...",
                    "metadata": {
                        "source": "defects.json",
                        "table": "Таблица 1...",
                        "defect": "Вздутие ЛКП",
                        "type": "json",
                    }
                },
                ...
            ]
    """
    data = load_json_raw(file_path)
    source = Path(file_path).name
    records: List[Dict[str, Any]] = []

    tables = data.get("tables", []) if isinstance(data, dict) else []
    if not isinstance(tables, list):
        return records

    for table in tables:
        if not isinstance(table, dict):
            continue
        table_name = table.get("name", "").strip()
        for row in table.get("rows", []):
            if not isinstance(row, dict):
                continue
            records.append({
                "text": _format_row(row, table_name),
                "metadata": {
                    "source": source,
                    "table": table_name,
                    "defect": row.get("defect", ""),
                    "type": "json",
                },
            })

    return records


def extract_json_metadata(file_path: str) -> dict:
    """
    Извлекает метаданные из JSON-документа (title, description, note, статистика).

    Args:
        file_path: Путь к JSON-файлу.

    Returns:
        Словарь с метаданными.
    """
    data = load_json_raw(file_path)
    metadata: dict = {"source": Path(file_path).name}

    if not isinstance(data, dict):
        return metadata

    for field in ("title", "description", "note"):
        value = data.get(field)
        if value and str(value).strip():
            metadata[field] = str(value).strip()

    tables = data.get("tables", [])
    if isinstance(tables, list):
        metadata["table_count"] = len(tables)
        metadata["row_count"] = sum(
            len(t.get("rows", []))
            for t in tables
            if isinstance(t, dict)
        )

    return metadata


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Использование: python json_loader.py <путь_к_json>")
        sys.exit(1)

    json_path = sys.argv[1]

    print(f"Загружаем: {json_path}")
    text = load_json(json_path)
    print(f"Извлечено символов: {len(text)}")
    print("\nПервые 500 символов:")
    print(text[:500])

    print("\n\nМетаданные:")
    meta = extract_json_metadata(json_path)
    for k, v in meta.items():
        print(f"  {k}: {v}")

    records = load_json_records(json_path)
    print(f"\nЗаписей (строк таблиц): {len(records)}")
    if records:
        print("\nПример первой записи:")
        print(records[0]["text"][:300])
