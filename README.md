# Web Page Classifier

Turns a pile of saved links into a sorted, searchable library. The pipeline reads each page's title and description, a local LLM (Ollama) picks one category from a fixed list, and a web UI lets you browse, search and correct the result.

Everything runs on your own computer: no API keys, no cloud, the data stays in one SQLite file.

## The problem

Thousands of saved articles, repositories and videos soon become a list nobody can use. Sorting them by hand doesn't scale, and letting a model invent its own categories gives you hundreds of near-duplicates.

So the model here gets a closed list. It must choose one category from it, domain rules skip the model where the answer is obvious, and a category you corrected by hand is never overwritten.

## How it works

```mermaid
flowchart LR
    A(["data/raw_links.txt"]) --> B[Step 1<br/>import links]
    B --> C[Step 2<br/>fetch title and description]
    C --> D[Step 3<br/>choose a category with the LLM]
    D --> E[("data/urls.db")]
    E <--> F[Web UI<br/>browse, search, correct]
    E --> G[Export and train<br/>a small classifier]
```

| Step | File | What it does |
|---|---|---|
| 1. Import | `pipeline/step1.py` | Finds links in any text, removes duplicates |
| 2. Fetch | `pipeline/step2.py` | Reads `<title>` and the meta description, with pauses between requests and different domains in parallel |
| 3. Classify | `pipeline/step3.py` | Applies domain rules, sends title and description to Ollama, checks the answer against the category list |

Every step can be repeated safely: links that are already processed are skipped. More detail is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Choosing the model

Seven Ollama models classified the same 250 articles from one Russian-language tech site. Agreement is the share of articles where a model gave the answer most models gave. It isn't accuracy: there was no hand-checked answer key.

| Model | Agreement | Seconds per link |
|---|:---:|:---:|
| **mistral-small3.2:24b** | **54.8%** | 1.2 |
| qwen3-coder-next | 51.6% | 6.1 |
| gemma2:9b | 49.2% | 0.16 |
| qwen2.5-coder:7b | 45.6% | 0.13 |
| aya-expanse-8b | 43.6% | 0.14 |
| mistral | 29.6% | 0.23 |
| phi4:14b | 27.2% | 0.51 |

Two lessons came out of it:

- **Small samples mislead.** On the first 30 articles `aya-expanse` was the leader. On 250 it came fifth.
- **Free-form answers hurt.** Models lost points on letter case, underscores and mixed languages, not only on meaning. That is why the category list is now closed.

You can run the same comparison on your own links, from the command line or on the Benchmark page of the web UI.

## Quick start

You need Python 3.10 or newer and [Ollama](https://ollama.com).

**1. Get a model**

```bash
ollama pull mistral-small3.2:24b
```

It needs a strong graphics card. `gemma2:9b` is a lighter choice.

**2. Install the pipeline**

```bash
python -m venv pipeline/venv
pipeline/venv/bin/pip install -r pipeline/requirements.txt          # Linux, macOS
pipeline\venv\Scripts\pip install -r pipeline\requirements.txt      # Windows
```

**3. Install the web UI** (it has its own environment)

```bash
python -m venv web/venv
web/venv/bin/pip install -r web/requirements.txt                    # Linux, macOS
web\venv\Scripts\pip install -r web\requirements.txt                # Windows
```

**4. Run**

Put your links into `data/raw_links.txt` (any text will do), then:

```bat
:: Windows
pipeline.bat --model mistral-small3.2:24b
web.bat
```

```bash
# Linux, macOS
pipeline/venv/bin/python pipeline/main.py --model mistral-small3.2:24b
cd web && venv/bin/python -m uvicorn app:app --port 8000
```

Open http://localhost:8000. You can also paste links straight into the **Add** page and run the pipeline from there.

## Everyday commands

Shown for `pipeline.bat`; elsewhere use `pipeline/venv/bin/python pipeline/main.py`.

```bat
pipeline.bat --only-import                                  :: one step at a time
pipeline.bat --only-parse --workers 4
pipeline.bat --only-classify --model gemma2:9b --workers 4

pipeline.bat --url https://example.com --dry-run            :: try one link, save nothing
pipeline.bat --only-classify --dry-run --limit 20           :: try the prompt on 20 links
pipeline.bat --retry-transient                              :: retry timeouts and 5xx, skip 404
pipeline.bat --stats                                        :: what is in the database

pipeline.bat --compare-models gemma2:9b mistral-small3.2:24b --limit 100
pipeline.bat --compare --export-xlsx result.xlsx            :: disagreements are highlighted
pipeline.bat --accept-model gemma2:9b                       :: make one model's answers final
```

`pipeline.bat --help` lists all options.

For speed, use `--workers 4` and start Ollama with `OLLAMA_NUM_PARALLEL=4`. `--batch` is faster still, but the links in one request influence each other, so the quality drops.

## Web UI

- Browse by category, see recent links and those still without a category, search by title, description or address.
- Correct a category by dragging the card or from a dialog. Corrected links are protected from the model.
- Add links, run the pipeline and watch its progress.
- Edit the category list, compare models, back up the database.

The interface, the categories and the command-line messages are in Russian, because the original collection is. The categories are yours to change.

**Sign-in.** Set `WEB_PASSWORD` in `.env` to ask for a name and password (the name is `admin` unless you set `WEB_USER`). `web.bat` reads `.env` itself; if you start the server by hand, add `--env-file ../.env`. Without a password the UI is open to anyone who can reach it, so keep it on localhost. Basic Auth does not encrypt anything: use HTTPS if you open the UI to a network.

## Make it yours

| File | What to change |
|---|---|
| `pipeline/config/taxonomy.py` | Sections and categories, used to fill a new database |
| `pipeline/config/domain_rules.py` | Sites that always get one category or one section |
| `pipeline/config/prompts.py` | The text sent to the model |
| `pipeline/config/settings.py` | Pauses, timeouts, the Ollama address |

## Training a small classifier (experimental)

The labels can train a compact model (`xlm-roberta-base`) that needs no Ollama:

```bash
pip install -r pipeline/requirements-ml.txt
python pipeline/export_dataset.py
python pipeline/train_classifier.py
```

The scripts save the model, its metrics and a confusion matrix to `data/models/url_classifier/`. The pipeline itself still classifies with the LLM: the trained model is not connected to it.

## License

[MIT](LICENSE)
