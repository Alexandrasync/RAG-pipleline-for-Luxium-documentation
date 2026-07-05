"""
Пакетная индексация документов из папки data/ для RAG.

Маршрутизация по типу файла:
- *.pdf  → process_pdf() + chunk_pdf_blocks()
- *.json → load_json_records() (1 дефект = 1 чанк)
- *.txt  → load_txt() + create_chunks_with_metadata()
"""

from pathlib import Path
from typing import Any, Dict, List

from loader.txt_loader import load_txt
from loader.pdf_loader import process_pdf
from loader.json_loader import load_json_records
from loader.chunker import chunk_pdf_blocks, create_chunks_with_metadata


def _product_name(file_path: Path) -> str:
    """Имя продукта из имени файла: Luxium_Wethershield.pdf → Luxium Wethershield."""
    return file_path.stem.replace("_", " ")


def _ingest_pdf(
    path: Path,
    chunk_size: int = 800,
    overlap: int = 100,
) -> List[Dict[str, Any]]:
    blocks = process_pdf(str(path))
    product = _product_name(path)
    chunks = chunk_pdf_blocks(
        blocks,
        chunk_size=chunk_size,
        overlap=overlap,
        source=path.name,
    )
    for chunk in chunks:
        chunk["metadata"]["product"] = product
        if product and product not in chunk["text"]:
            chunk["text"] = f"[{product}]\n{chunk['text']}"
    return chunks


def _ingest_json(path: Path) -> List[Dict[str, Any]]:
    return load_json_records(str(path))


def _ingest_txt(
    path: Path,
    chunk_size: int = 500,
    overlap: int = 100,
) -> List[Dict[str, Any]]:
    text = load_txt(str(path))
    source = path.name

    # FAQ и глоссарий разделены на записи через ---
    if "---" in text:
        chunks: List[Dict[str, Any]] = []
        entries = [entry.strip() for entry in text.split("---") if entry.strip()]
        for i, entry in enumerate(entries):
            if len(entry) <= chunk_size:
                chunks.append({
                    "text": entry,
                    "metadata": {
                        "source": source,
                        "type": "txt",
                        "chunk_id": i,
                        "char_count": len(entry),
                    },
                })
            else:
                sub_chunks = create_chunks_with_metadata(
                    entry,
                    chunk_size=chunk_size,
                    overlap=overlap,
                    source=source,
                    doc_type="txt",
                )
                chunks.extend(sub_chunks)
        return chunks

    return create_chunks_with_metadata(
        text,
        chunk_size=chunk_size,
        overlap=overlap,
        source=source,
        doc_type="txt",
    )


def collect_chunks_from_directory(
    data_dir: str = "data",
    pdf_chunk_size: int = 800,
    txt_chunk_size: int = 500,
    overlap: int = 100,
) -> List[Dict[str, Any]]:
    """
    Собирает чанки из всех поддерживаемых файлов в папке data/.

    Args:
        data_dir: Путь к папке с документами.
        pdf_chunk_size: Размер чанка для PDF.
        txt_chunk_size: Размер чанка для TXT.
        overlap: Перекрытие между чанками.

    Returns:
        Список чанков вида {"text": str, "metadata": dict}.
    """
    data_path = Path(data_dir)
    if not data_path.is_dir():
        raise FileNotFoundError(f"Папка не найдена: {data_dir}")

    all_chunks: List[Dict[str, Any]] = []
    stats: Dict[str, int] = {"pdf": 0, "json": 0, "txt": 0}

    for path in sorted(data_path.iterdir()):
        if not path.is_file():
            continue

        suffix = path.suffix.lower()
        try:
            if suffix == ".pdf":
                chunks = _ingest_pdf(path, chunk_size=pdf_chunk_size, overlap=overlap)
                stats["pdf"] += 1
            elif suffix == ".json":
                chunks = _ingest_json(path)
                stats["json"] += 1
            elif suffix == ".txt":
                chunks = _ingest_txt(path, chunk_size=txt_chunk_size, overlap=overlap)
                stats["txt"] += 1
            else:
                continue

            print(f"  {path.name}: {len(chunks)} чанков")
            all_chunks.extend(chunks)
        except Exception as e:
            print(f"  ОШИБКА {path.name}: {e}")

    print(
        f"\nОбработано файлов: PDF={stats['pdf']}, JSON={stats['json']}, "
        f"TXT={stats['txt']}"
    )
    print(f"Всего чанков: {len(all_chunks)}")
    return all_chunks


if __name__ == "__main__":
    import argparse
    import os
    import sys

    from dotenv import load_dotenv
    from vector_store import VectorStore

    load_dotenv()

    parser = argparse.ArgumentParser(description="Индексация документов из data/ в ChromaDB")
    parser.add_argument("--data-dir", default="data", help="Папка с документами")
    parser.add_argument("--rebuild", action="store_true", help="Пересоздать коллекцию")
    parser.add_argument("--collection", default="rag_collection", help="Имя коллекции")
    args = parser.parse_args()

    if not os.getenv("OPENAI_API_KEY"):
        print("Ошибка: установите OPENAI_API_KEY")
        sys.exit(1)

    print(f"Сбор чанков из {args.data_dir}/...")
    chunks = collect_chunks_from_directory(args.data_dir)

    if not chunks:
        print("Нет чанков для индексации.")
        sys.exit(1)

    store = VectorStore(collection_name=args.collection)
    if args.rebuild:
        store.reset_collection()

    store.add_chunks(chunks)
    print(f"\nГотово. В коллекции: {store.collection.count()} документов")
