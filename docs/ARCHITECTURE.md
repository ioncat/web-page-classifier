# Architecture

Two programs share one SQLite file. The **pipeline** collects and classifies links from the command line. The **web UI** shows the result, takes corrections, and can start the pipeline as a separate process.

```mermaid
flowchart LR
    subgraph P ["pipeline/"]
        M["main.py"] --> S1["step1.py"] & S2["step2.py"] & S3["step3.py"]
    end
    subgraph W ["web/"]
        R["routers/"] --> D["database.py"]
    end
    S1 & S2 & S3 --> DB[("data/urls.db")]
    D <--> DB
    S2 -->|HTTP| Sites((web pages))
    S3 -->|HTTP| O((Ollama))
    R -->|starts| M
```

They have separate virtual environments, so the UI stays light and the pipeline can carry its own packages. The UI looks for the pipeline's Python in `pipeline/venv`; set `PIPELINE_PYTHON` to use another one.

## Code map

```
pipeline/
  main.py               command line, runs the steps in order
  step1.py              import links from text
  step2.py              fetch titles and descriptions
  step3.py              classify with Ollama
  compare.py            compare several models
  db.py                 tables and queries of the pipeline
  config/               categories, domain rules, prompts, settings
  benchmark/            find the fastest batch and worker settings
  export_dataset.py     labelled links to JSONL
  train_classifier.py   fine-tune xlm-roberta-base
web/
  app.py, auth.py       FastAPI application, optional sign-in
  routers/pages.py      HTML pages
  routers/api.py        JSON API, starts the pipeline
  database.py           queries of the web UI
  templates/, static/   Jinja2 pages, plain JavaScript, two skins
```

## Life of a link

```mermaid
stateDiagram-v2
    direction LR
    [*] --> pending: imported
    pending --> done: title fetched
    pending --> error: fetch failed
    error --> pending: --retry-failed, --retry-transient
    error --> deferred: --defer-errors
    deferred --> error: --undefer
```

A link is classified when it is `done` and has no category yet. This is why every step can be repeated: it takes only the links that still need it.

## Data

| Table | Holds |
|---|---|
| `urls` | One row per link: address, status, title, description, error, category, the model that chose it (`tagged_by`), and `manual_override` |
| `categories` | Names, sections and order. Filled from `taxonomy.py` once, when the database is new; edited in the UI after that |
| `model_results` | Answers collected by `--compare-models`, one per link and model |

## Decisions

**A closed list of categories.** The prompt names the allowed categories and the answer is checked against them. An answer outside the list is an error, not a new category.

**Rules before the model.** `domain_rules.py` can fix the category of a site, so the model isn't called, or fix only the section, so the model chooses from a shorter list. In batch mode the model always sees the full list.

**Your correction wins.** A category set in the UI gets `manual_override = 1`. Classification, `--re-tag`, `--accept-model` and the benchmark all leave such links alone.

**Comparing models is separate from using them.** `--compare-models` writes only to `model_results`. Nothing reaches the library until you choose a winner with `--accept-model`.

**Polite fetching.** Pauses between requests, and parallel workers are spread over different domains so that one site isn't hit by all of them. Some sites answer the first request with a small page that sets a cookie; step 2 sets that cookie and asks once more.

**Plain HTTP only.** Pages are not rendered in a browser. It is fast, but pages that build their title with JavaScript may come back empty.
