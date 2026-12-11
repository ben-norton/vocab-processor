# Quick Reference — Building TTL Vocabularies, Glossaries & Classification Schemes

Cheat-sheet for the `vocab-processor` pipeline. Three independent flows produce
SKOS Turtle:

- **Vocabularies** — authored in Excel (`sources/xlsx/*.xlsx`) → `data/vocabs/*.ttl`
- **Glossaries** — authored as a 4-file set (`sources/glossaries/<slug>/`) → `data/glossaries/<slug>/`
- **Classification schemes** — authored in Excel (`sources/classification-systems/<system>/*.xlsx`) → CSVs → XKOS `data/vocabs/*.ttl`
- **Classification schemas** — the structure of a classification system (`sources/classification-schemas/<id>/`) → XKOS-AP-NO `data/classification-schemas/<id>-classification-schema.ttl`

> Scripts live in **`src/`**. All scripts resolve paths from the project root
> via `Path(__file__).resolve().parents[1]`, so they run from any working
> directory — but the venv must be active.

---

## 0. One-time setup

```bat
cd vocab-processor
init.bat                 :: activates .venv-geospecimens-process-vocabularies
```

PowerShell equivalent:

```powershell
.\.venv-geospecimens-process-vocabularies\Scripts\Activate.ps1
```

Required packages (install into the venv; no `requirements.txt`):

```
pip install openpyxl rdflib
```

---

## 1. Vocabularies (Excel → TTL)

### TL;DR

```bash
python src/xlsx-to-ttl.py                 # all workbooks → data/vocabs/*.ttl
python src/build_agents_ttl.py            # Agents.xlsx  → data/vocabs/agents.ttl
python src/build_mappings_ttl.py          # *-mappings.ttl for workbooks w/ a Mappings sheet
python src/build_sssom_ttl.py             # *_sssom_mappings.ttl for workbooks w/ an SSSOM sheet
python src/validate-ttl.py                # 15-group SKOS check on data/vocabs/*.ttl
python src/publish_to_vocab_publisher.py  # mirror data/ → vocab-publisher/data
```

### Steps

| # | Command | Input → Output |
|---|---------|----------------|
| 1 | `python src/xlsx-to-ttl.py [VOCAB]` | `sources/xlsx/*.xlsx` → `data/vocabs/{slug}.ttl` (workbook checks; exit 1 on any error) |
| 2 | `python src/build_agents_ttl.py [--init-map]` | `sources/xlsx/Agents.xlsx` → `data/vocabs/agents.ttl` |
| 3 | `python src/build_mappings_ttl.py` | workbooks with a `Mappings` sheet → `data/vocabs/{slug}-mappings.ttl` |
| 3b | `python src/build_sssom_ttl.py [VOCAB ...]` | workbooks with an `SSSOM` sheet → `data/vocabs/{slug}_sssom_mappings.ttl` (SSSOM RDF) |
| 4 | `python src/validate-ttl.py [path ...]` | validates `data/vocabs/*.ttl` (exit 1 on any error; report in `docs/validation_results/`) |
| 5 | `python src/publish_to_vocab_publisher.py [--dry-run] [--target DIR]` | `data/` → `vocab-publisher/data` |

Notes:

- **`xlsx-to-ttl.py`** processes **every** `*.xlsx` in `sources/xlsx/` except
  `Agents.xlsx` and Excel lock files (`~$*.xlsx`). Pass a workbook name
  (`HazardTypes` or `HazardTypes.xlsx`) to build just one. It also strips unused
  `@prefix` lines and, if `rdflib` is importable, prints a scheme/concept sanity count.
- **`build_agents_ttl.py --init-map`** first populates the `map` sheet in
  `Agents.xlsx` with the default agent↔vocab role mappings — run once before the
  first generation.
- **`publish_to_vocab_publisher.py`** default target is
  `G:\repos\vocabularies\vocab-publisher\data`; pass `--target` on other machines.
  Files present only in the target (`manifest.ttl`, `content/`, `glossaries/`, …)
  are never touched. Use `--dry-run` to preview. Before overwriting, it backs the
  target up to `temp/publisher-data-backup-<timestamp>/`, then runs `npm run index`
  and `verify-static.js` in the publisher. If they pass, the backup is deleted; if
  they fail, it is kept (exit 1). Other options:
  - `--restore [NAME]` rolls back to a backup (the newest by default).
  - `--no-verify` skips the checks and keeps the backup.
  - `--clean-backups` deletes all backups.

Helper: `python src/cleanup_ttl_prefixes.py [--dry-run]` — idempotent prefix
scrub of `data/vocabs/*.ttl`.

---

## 2. Glossaries (4-file set → JSON + TTL)

### The standard 4-file source set — `sources/glossaries/<slug>/`

| File | Required | Purpose |
|------|:--------:|---------|
| `glossary-config-entry.jsonc` | ✅ | top-level metadata (`id`, `title`, `uri`, notes, version, license, externalLinks) |
| `glossary-terms.csv`          | ✅ | the term rows |
| `glossary-meta.csv`           | ⬜ | creator / publisher / namespace prefix / rights + term URI base |
| `glossary-sources.csv`        | ⬜ | bibliographic source rows |

> Filenames are **folder-based and unprefixed** — the folder name (`<slug>`)
> identifies the glossary; files inside are plain `glossary-*.csv`. (Legacy
> acronym-prefixed names like `gcdm-glossary-terms.csv` are still accepted as a
> fallback.)

### TL;DR

```bash
# (optional) verbatim authoring CSVs → canonical CSVs
python src/build_glossary_csvs.py <slug>

python src/build_glossary_json.py <slug>          # → data/glossaries/<slug>/glossary.json
python src/build_glossary_ttl.py  <slug>          # → data/glossaries/<slug>/<slug>.ttl
python src/validate-ttl.py data/glossaries/<slug>/<slug>.ttl
```

Process every glossary at once with `--all`:

```bash
python src/build_glossary_json.py --all
python src/build_glossary_ttl.py  --all
```

### Steps

| # | Command | Input → Output |
|---|---------|----------------|
| 1 *(opt.)* | `python src/build_glossary_csvs.py <slug> [--date YYYYMMDD] [--dry-run]` | `<slug>/verbatim/glossary-*.csv` → canonical `<slug>/glossary-*.csv` |
| 2 | `python src/build_glossary_json.py <slug>\|--all [--output PATH] [--include-term-uris]` | 4-file set → `data/glossaries/<slug>/glossary.json` |
| 3 | `python src/build_glossary_ttl.py <slug>\|--all [--output PATH] [--status STATUS]` | 4-file set → `data/glossaries/<slug>/<slug>.ttl` |
| 4 | `python src/validate-ttl.py data/glossaries/<slug>/<slug>.ttl` | validates the generated TTL |

Notes:

- Step 1 is only for glossaries authored in a `verbatim/` subfolder; glossaries
  authored directly in canonical CSVs skip it (the script says so and exits).
- **`build_glossary_json.py`** feeds the vocab-publisher web app (JSON).
  **`build_glossary_ttl.py`** emits the RDF serialization (both read the same
  4-file set via a shared parser).
- **TTL shape:** one `skos:ConceptScheme` at the glossary `uri`; one
  `skos:Concept` per term at `<uri>/term/<id>` (flat → every term is a top
  concept); one `skos:Collection` per category at `<uri>/collection/<cat-id>`.
- **`reg:status`** defaults to `stable`; override with `--status <slug|IRI>` or a
  `status` key in the config JSONC.
- Publish glossaries the same way as vocabs — `publish_to_vocab_publisher.py`
  mirrors all of `data/`, including `data/glossaries/`.

---

## 3. Classification schemes (Excel → CSV → XKOS TTL)

Hierarchical classifications with ranked levels (SKOS + XKOS, profiled by
XKOS-AP-NO). Each system has its own folder, and its **workbook is the source
of truth**. Both build scripts take the folder name or `--all`; nothing about a
system is hard-coded.

| System (`<system>`) | Stem | Workbook | Output `<slug>.ttl` | Ranks |
|---|---|---|---|---|
| `meteorites` | `meteorite_` | `meteorite-classification.xlsx` | `meteorite-classification` | division, class, clan, group, subgroup |
| `dana` | `dana_` | `dana-classification.xlsx` | `dana-classification` | class, subclass, group, mineral |
| `strunz` | `strunz_` | `nickel-strunz-classification.xlsx` | `nickel-strunz-classification` | class, division, subdivision, group, species |

`python src/build_xkos_ap_no.py --list` prints this mapping from the sources.
The `dana` and `strunz` workbooks are generated by `geospecimens-db-utils`
(see their `README` sheet); fix the generator, not the workbook.

```
sources/classification-systems/<system>/
  <system-name>.xlsx                ← edit this (one workbook per folder)
  <stem>_classification_scheme.csv  ← built from the workbook; don't hand-edit
  <stem>_classification.csv
  <stem>_ranks.csv
  <stem>_sources.csv
  <stem>_data_dictionary.csv
  <stem>_closure.csv                ← derived
  <slug>.ttl                        ← copy of the built TTL, kept next to its sources
```

### TL;DR

```bash
python src/build_classification_csvs.py <system>     # <system>'s workbook → *.csv   (or --all)
python src/build_xkos_ap_no.py <system>              # *.csv → data/vocabs/<slug>.ttl (or --all)
python src/validate-ttl.py data/vocabs/<slug>.ttl
python src/publish_to_vocab_publisher.py              # data/ → vocab-publisher (backup + verify)
```

### Steps

| # | Command | Input → Output |
|---|---------|----------------|
| 1 | Edit `sources/classification-systems/<system>/*.xlsx` | — |
| 2 | `python src/build_classification_csvs.py <system>\|--all` | every sheet except `README` → `<sheet name>.csv`, plus the derived `<stem>_closure.csv` |
| 3 | `python src/build_xkos_ap_no.py <system>\|--all` | the system's CSVs → `data/vocabs/<slug>.ttl` (+ a copy next to the CSVs); `<slug>` is the last segment of `base_iri` |
| 4 | `python src/validate-ttl.py data/vocabs/<slug>.ttl` | the same checks as vocabularies |
| 5 | `python src/publish_to_vocab_publisher.py` | as for vocabularies (ids in `unpublished-vocabs.json` are skipped) |

### Workbook sheets (every system; `<stem>` = `meteorite`, `dana`, `strunz`)

| Sheet → CSV | Holds | Read by `build_xkos_ap_no.py` |
|---|---|:--:|
| `<stem>_classification_scheme` | scheme metadata as `key,value,notes` rows: base IRI, namespaces and prefixes, titles, publisher, language, status, dates, KOS type, rank scheme. A value can reference another key as `{key}` (e.g. `{base_iri}/level/`). Optional: `modified` (also `dcat:version`; blank = build date), `version` (source edition → `owl:versionInfo`), `value_set_uri` (→ `prov:wasDerivedFrom`), `notation_pattern` (regex checked against every non-root code) | ✅ |
| `<stem>_classification` | one row per concept: `id`, `parent_id`, `rank`, `code`, `name`, `description`, `source`, `notes`, plus derivable `depth`, `materialized_path`, `path_labels`; any other column (`uuid`, `formula`, …) is reported as not serialised | ✅ |
| `<stem>_ranks` | the ranks, highest first: `rank`, `order`, `depth`, `name`, `definition`, `notation_pattern`, `notation_note`, `concept_count` | ✅ |
| `<stem>_sources` | bibliography (`cite_key`, `short_form`, `full_citation`, `identifier`) | ✅ |
| `<stem>_data_dictionary` | column definitions | — |
| `additional_classifications` (meteorites only) | candidate subgroup rows not yet merged in | — |
| *(derived)* `<stem>_closure.csv` | ancestor/descendant pairs, generated from `<stem>_classification` | — |

Notes:

- **Build checks:** `build_classification_csvs.py` checks every `id`/`parent_id` sheet against the parent chain before writing anything. Every `parent_id` must resolve, ids must be unique, and `depth` / `materialized_path` must match the chain. `path_labels` is authored. `build_xkos_ap_no.py` then stops a system on a missing CSV or scheme key, a non-ISO date, a `rank` not in `<stem>_ranks`, rank `order` not running 1..n, several root rows or duplicate concept slugs, and warns when a rank's `concept_count` disagrees with the rows, a child is not below its parent in rank order, or a code misses a `notation_pattern`. Reports go to `docs/validation_results/build_xkos_ap_no-*.md`.
- **Concept IRIs** are `{base_iri}/<slug of name>`, so renaming a row changes its IRI.
- **`rank`** must be `root` (the single parentless row) or a rank named in `<stem>_ranks`. Any other value stops the build.
- **Ranks** are concepts in their own scheme at `{base_iri}/rank/{rank}`, labelled by `name` and defined by `definition`. They carry `skos:notation` = `order` (1 = highest) and are chained by `xkos:next` / `xkos:previous`. The level for rank *n* (`xkos:depth` = `depth`) is `xkos:organizedBy` that rank and carries `xkos:notationPattern` and an `rdfs:comment` from `notation_pattern` / `notation_note`.
- **vocab-publisher** serves ranks at `/def/{scheme}/rank/{rank}`.
- **Adding a system:** create a new folder holding one workbook with the five sheets above (any stem), run steps 2–3, validate. Nothing in the scripts needs editing. Publishing registers its URIs: vocab-publisher regenerates `src/config/uris.json` from the TTLs on `npm run index` (never hand-edit it). List its slug in `unpublished-vocabs.json` to hold it back.

---

## 3b. Classification schemas (dataset copy + answers → XKOS-AP-NO TTL)

A classification schema describes how a classification system is built (levels,
ranks, notation patterns) and holds none of its items.

```bash
python src/build_classification_schema.py nickel-strunz --from-system strunz   # new schema: copy the dataset, answer the prompts
python src/build_classification_schema.py nickel-strunz                        # rebuild from the saved answers
python src/build_classification_schema.py --all | --list
```

| In `sources/classification-schemas/<id>/` | Holds |
|---|---|
| `dataset/` | A copy of the classification system's CSVs (`--from-system` makes or refreshes it) |
| `schema-fields.json` | Where each field the items cannot supply comes from |

- **Derived from the items:** the levels (distinct `rank` values, ordered by usual depth), their depth, an example code.
- **Asked for, then saved:** everything else. At a prompt, type the text (for a level field it is shared by all levels), or `=name` to map a column of the ranks table (level fields) or a key of the metadata table (schema fields); Enter takes the suggestion or leaves an optional field empty.
- **In `schema-fields.json`:** `{"value": "text"}`, `{"column": "name"}`, or `null` (optional field left empty). Delete an entry to be asked again.
- **No terminal?** Missing required fields are listed as an error with their suggestions; add them to the file by hand, or use `--prompt` and pipe the answers.
- **The build fails unless the output conforms to XKOS-AP-NO.** Report: `docs/validation_results/build_classification_schema-*.md`.
- **Publish:** `python src/sync_to_publisher.py --only classification-schemas`, then `npm run index` in the publisher. The schema IRI is `/schema/<id>-classification-schema`; its page is `/classification-schema/<id>-classification-schema`.

---

## 4. Validation — the 15 check groups (`validate-ttl.py`)

Runs on `data/vocabs/*.ttl` by default, except `agents.ttl` and `*-mappings.ttl` (no ConceptScheme), or on any path(s) you pass. **Errors fail
the run (exit 1); warnings don't.** A summary report goes to `docs/validation_results/validate-ttl-<timestamp>.md`. Files under a `glossaries` folder use the `glossary` profile (rules marked † become warnings). Full rule table: `docs/specifications/vocabulary-validation.md`.

1. **Turtle syntax** — parses under `rdflib`
2. **ConceptScheme** — at least one `skos:ConceptScheme`. With several (e.g. a classification plus its rank scheme), the one with the most concepts is primary, and the per-scheme checks run over its own concepts.
3. **Scheme props** — `dcterms:title`, `dcterms:description`, `dcterms:created`, `dcterms:modified`, `dcterms:publisher`, `dcterms:creator`, `reg:status`
4. **Concept props** — every `skos:Concept` has `skos:prefLabel`, `skos:definition`, `skos:inScheme`, `reg:status`, `skos:notation`
5. **inScheme** — each concept's `skos:inScheme` points at a scheme declared in the file
6. **Top concepts** — `hasTopConcept` / `topConceptOf` are bidirectionally consistent (error)
7. **IRI prefix** — concept IRIs share the scheme's base (warning)
8. **Labels** — no two concepts share a `prefLabel` in the same language; no `altLabel` equals a `prefLabel`
9. **Dates** — `YYYY-MM-DD` text; created ≤ modified; version = modified†; no concept modified after the scheme†
10. **Registry status** — reg-statuses IRIs; an accepted scheme has no submitted/experimental concepts and vice versa
11. **Supersession** — superseded concepts have `dcterms:isReplacedBy` pointing at a current concept in the file
12. **Hierarchy** — broader/narrower/related targets exist; no top concept with a broader; no orphan current concept; no cycles
13. **Text** — definitions are complete sentences†; language tags; no stray whitespace; no text repeated across scheme notes; no concept count in the description; no `http://kos.geospecimens.org`
14. **Scheme conventions** — no scheme `prefLabel`/`definition`†; `bartoc:kos-type` present† and no `dcterms:type`; agents are described IRIs†; derivation mode agrees with `prov:wasDerivedFrom`; citation names the title (warning)
15. **Duplicate blocks** — no subject declared twice in the Turtle text

```bash
python src/validate-ttl.py                          # data/vocabs/*.ttl (minus agents / mappings)
python src/validate-ttl.py data/vocabs/hazard-type.ttl
python src/validate-ttl.py data/glossaries/kos-terms/kos-terms.ttl
```

---

## 5. Downstream — vocab-publisher web app

Run from `vocab-publisher/`:

```bash
npm run index      # re-parse TTL → public/data/*.json (after editing .ttl)
npm run dev        # index + Vite dev server (http://localhost:5173)
npm run build      # index + production build → dist/
```

`predev`/`prebuild` hooks run `index` automatically; you only need `npm run
index` manually when the dev server is already running and you've changed a `.ttl`.

---

## ⚠️ Generated output — don't hand-edit

| Path | Regenerated by | Fix upstream in |
|------|----------------|-----------------|
| `data/vocabs/*.ttl` | `xlsx-to-ttl.py` | `sources/xlsx/*.xlsx` |
| `data/glossaries/<slug>/glossary.json` | `build_glossary_json.py` | the 4-file set |
| `data/glossaries/<slug>/<slug>.ttl` | `build_glossary_ttl.py` | the 4-file set |
| `sources/classification-systems/<system>/*.csv` | `build_classification_csvs.py` | the system's `.xlsx` |
| `data/vocabs/<slug>.ttl` for a classification (`meteorite-classification`, `dana-classification`, `nickel-strunz-classification`) | `build_xkos_ap_no.py <system>` | the system's `.xlsx` (then rebuild the CSVs) |
| `data/classification-schemas/<id>-classification-schema.ttl` | `build_classification_schema.py <id>` | `sources/classification-schemas/<id>/schema-fields.json`, or the classification system (then `--from-system` to refresh the copy) |
| `vocab-publisher/public/data/*.json` | `npm run index` | the upstream `.ttl` |

Hand-edits to any of these are overwritten on the next build.
