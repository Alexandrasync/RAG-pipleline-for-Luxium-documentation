# Luxium RAG Assistant

🇷🇺 [Читать на русском](README.md)

An AI assistant for fast, accurate answers about **Luxium** paint products — powered by official documentation, FAQ, a glossary and a defects database.

The system retrieves relevant fragments from the knowledge base and generates an answer grounded in those sources, instead of making things up.

---

## Who this assistant is for

| Role | How it helps |
|------|--------------|
| **Sales consultants** | Paint specs, coverage, dilution, application conditions, differences between product lines |
| **Hotline operators** | Fast answers to customers about products, application and common questions |
| **Sales managers** | Product comparisons, negotiation arguments, technical data for proposals |
| **Product managers** | Line overviews, material properties, defects and their causes |
| **Community managers** | Wording for posts and social media replies, glossary terms |

---

## Example questions

```
How do I dilute Luxium Diamond Max Protect?
What is the coverage rate of Luxium Bindo 40?
What is adhesion?
Why do bubbles appear during application?
What is the difference between Diamond Matt and Diamond Extra Matt?
Can Luxium Vinyl be applied over old wallpaper?
```

The assistant answers in Russian. If there's no data in the knowledge base, it says so explicitly.

---

## How it works

```
Employee's question
      ↓
Knowledge base search (ChromaDB + OpenAI Embeddings)
      ↓
Top relevant fragments (PDF, FAQ, glossary, defects)
      ↓
Answer generation (GPT-4o-mini)
      ↓
Answer + links to the sources used
```

Answers to repeated questions are cached locally — a repeat query doesn't spend API tokens.

---

## Knowledge base

Documents live in the `data/` folder:

| Type | Files | Content |
|------|-------|---------|
| PDF | 20 technical data sheets | Luxium Bindo, Diamond, Easy, UR, Vinyl, Wethershield, etc. |
| TXT | `FAQ_RAG.txt` | Frequently asked questions: rebranding, application, storage, warranties |
| TXT | `glossary_RAG.txt` | Paint industry terminology with definitions |
| JSON | `defects.json` | Coating defects: causes, solutions, prevention |

After adding or changing files in `data/`, the knowledge base needs to be reindexed (see below).

---

## Quick start

### Requirements

- Python 3.11+
- An [OpenAI API](https://platform.openai.com/api-keys) key

### Installation

```powershell
# Clone the repository
git clone <repository-url>
cd module-5-final

# Virtual environment
py -3.11 -m venv venv
.\venv\Scripts\activate

# Dependencies
pip install -r requirements.txt

# Environment variables
copy .env.example .env
# Open .env and set OPENAI_API_KEY
```

### Indexing documents

Before the first run (or after updating `data/`):

```powershell
python ingest.py --rebuild
```

The script processes all PDF, JSON and TXT files, creates embeddings and stores them in `chroma_db/`.

### Running the assistant

```powershell
python app.py
```

Type your questions freely in the console.

### Chat commands

| Command | Action |
|---------|--------|
| `stats` | Statistics: number of documents in the knowledge base, cache entries |
| `clear` | Clear the answer cache (useful when the knowledge base has been updated and old answers get in the way) |
| `exit` / `quit` | Exit |

---

## Project structure

```
├── app.py              # Console chat interface
├── rag_pipeline.py     # RAG: search → prompt → answer → cache
├── vector_store.py     # ChromaDB + OpenAI embeddings
├── ingest.py           # Indexes the data/ folder
├── cache.py            # Local answer cache (SQLite)
├── evaluate_ragas.py   # Quality evaluation via RAGAS
├── pdf_prepro.py       # View chunks from a single PDF (debugging)
├── loader/             # PDF, TXT, JSON loaders and chunking
├── data/               # Source documents
├── .env.example        # Environment variable template
└── requirements.txt
```

---

## UI mockup (GitHub Pages)

The `docs/` folder contains a static, interactive mockup of the assistant's chat interface (a single HTML file, no backend, demo data) — RU/EN language switch, question scenarios in the sidebar, answers with sources from the knowledge base.

Open locally: open `docs/index.html` in a browser.

Publish on GitHub Pages: Settings → Pages → Source → Deploy from a branch → select the branch and the `/docs` folder.

---

## Quality evaluation (for developers)

The `evaluate_ragas.py` script runs 30 test questions from `data/eval_questions.json` and computes RAGAS metrics (faithfulness, context precision).

```powershell
python evaluate_ragas.py
```

The run takes 15–40 minutes and consumes OpenAI tokens.

---

## Adding new documents

1. Put the file in `data/` (`.pdf`, `.txt`, `.json` are supported)
2. Reindex: `python ingest.py --rebuild`
3. Clear the cache in `app.py`: the `clear` command

**TXT format (FAQ / glossary):** entries are separated by a `---` line. Each entry becomes a separate chunk.

**JSON format (defects):** tables with defect, cause and solution fields — one defect = one chunk.

---

## Limitations

- Answers are based only on the documents indexed in `data/`
- Requires internet access and a valid OpenAI API key
- On first run without an index, the system will try to index `data/` automatically
- The assistant does not replace the manufacturer's technical support for non-standard situations — use it as a reference tool

---

## Environment variables

| Variable | Description |
|----------|-------------|
| `OPENAI_API_KEY` | OpenAI key (required) |

The `.env` file is not committed to the repository — use `.env.example` as a template.

---

## License and data

The Luxium documentation in `data/` belongs to the rights holder of the products. Before publishing this repository, make sure you have the right to distribute these materials.
