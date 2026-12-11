# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project purpose

Vocabulary processor for the **GeoSpecimens Platform** and KOS Publishing System (https://kos.geospecimens.org). Authors maintain controlled vocabularies as Excel workbooks under `sources/xlsx/`; the scripts in `src/` transform those workbooks into SKOS Turtle files under `data/vocabs/`, validate them, and publish them to the downstream `vocab-publisher` web app.

The parent directory `G:/repos/vocabularies/` contains several other unrelated vocabulary repos (GSWA-Vocabularies, GeoKOS, bgs-vocabularies, gsq-vocabularies, etc.). Only this project and `vocab-publisher` are in active development.

## Working across into vocab-publisher

`G:\repos\vocabularies\vocab-publisher\` (a separate git repo) is an additional working directory for sessions started here. When a change in this project needs a matching change in the publisher, make it there in the same task rather than stopping at this repo. Typical cases: a new IRI pattern needs a URI resolver route; a new TTL property or structure needs parsing or display support; a vocabulary is added or renamed. Read `vocab-publisher/CLAUDE.md` before editing it. Its key constraints:

- **Four resolver implementations must stay in step:** `public/def/resolver.php` + `public/.htaccess` (production), `scripts/vite-plugin-resolver.js` (dev), and `scripts/test-router.php` / `tests/api/test-server.php` (test routers).
- **Serializers are mirrored:** the PHP serializers in `resolver.php` must match the JS ones in `src/utils/rdf-serializers.js`.
- **`src/config/uris.json` is the hand-maintained registry** of scheme and concept URIs. `public/data/` is generated output; never edit it.

Afterwards, sync the data (`sync_to_publisher.py --vocab <slug>`), run `npm run index` and then `node scripts/verify-static.js` in the publisher. Commit each repo separately.

## Environment

- Python 3 with `openpyxl` (required) and `rdflib` (required by `validate-ttl.py`; optional post-hoc validation in `xlsx-to-ttl.py`).
- Local venv at `.venv-geospecimens-process-vocabularies/`. Activate via `init.bat` (cmd) or `.\.venv-geospecimens-process-vocabularies\Scripts\Activate.ps1` (PowerShell). Without activating, call `.\.venv-geospecimens-process-vocabularies\Scripts\python.exe src/<script>.py` directly.
- No `requirements.txt` is checked in — install `openpyxl` and `rdflib` into the venv when setting it up.
- Most scripts use `Path(__file__).resolve().parents[1]` as ROOT, so they don't require `cd` — but the venv must be active. **Exception**: `build_agents_template.py` uses a cwd-relative path (writes `sources/AgentsTemplate.xlsx`, run from project root).
- `.env` (gitignored; copy from `.env.example`) sets `VOCAB_PUBLISHER_PATH` or `VOCAB_PUBLISHER_DATA_DIR` for `sync_to_publisher.py`. Real environment variables override `.env`.

## Conventions

- **Dates are ISO 8601 text, `YYYY-MM-DD`, everywhere in this project.** This covers `dcterms:created`, `dcterms:modified` and `dcat:version` (date-based versioning) on concept schemes, the concept-level `modified` column, dates quoted inside `skos:changeNote` / `skos:historyNote` text, the `Meta` sheet of every workbook (including `Agents.xlsx`), the `created`/`modified` rows of classification scheme sheets, the `last_modified` column and `version`/`created`/`modified` fields of glossary sources, and timestamps in generated folder names (`temp/publisher-data-backup-YYYY-MM-DD-HHMMSS/`). Enter dates in Excel as text, not as Excel date cells. `xlsx-to-ttl.py` still converts legacy `YYYYMMDD` integers and Excel dates, but reports them under "Data issues" so the workbook gets fixed; new code must not introduce other formats.

## Core pipeline

The end-to-end flow for adding/updating a vocabulary:

1. Edit the source workbook in `sources/xlsx/` (e.g. `HazardTypes.xlsx`). `Agents.xlsx` is a special cross-vocab agent registry.
2. `python src/xlsx-to-ttl.py [VOCAB]` — regenerates **all** `data/vocabs/{slug}.ttl` files from every `*.xlsx` in `sources/xlsx/` except `Agents.xlsx`; pass a workbook name (`HazardTypes` or `HazardTypes.xlsx`) to build just one. Post-pass strips unused `@prefix` lines via `cleanup_ttl_prefixes.analyse()` and (if `rdflib` is importable) prints a per-file scheme/concept count sanity check. It is also **validation stage 2**: workbook findings (unknown scheme keys or concept columns, duplicate concept rows, stale `hasTopConcept` cells, dangling `broader`, superseded concepts without `isReplacedBy`, non-ISO dates, scheme-level `skos:prefLabel`/`skos:definition` rows) are written with a severity tag into the TTL header, printed, summarised in `docs/validation_results/xlsx-to-ttl-<timestamp>.md`, and any ERROR makes the script exit 1 (the TTL is still written for inspection).
3. `python src/build_agents_ttl.py` — regenerates `data/vocabs/agents.ttl` from `Agents.xlsx`: the central agent registry (not a vocabulary). vocab-publisher's `build-vocabs.js` loads it as the agent lookup and excludes it from vocab indexing, and `validate-ttl.py` skips it by default. Use `--init-map` to populate the workbook's `map` sheet with the default agent↔vocab role mappings before first generation.
4. `python src/build_mappings_ttl.py` — emits `{slug}-mappings.ttl` files for each vocab whose workbook has a `Mappings`/`Mapping` sheet (SKOS match triples only).
   - `python src/build_sssom_ttl.py [VOCAB ...]` — emits `{slug}_sssom_mappings.ttl` from each workbook's `SSSOM` sheet: one `sssom:MappingSet` with one `owl:Axiom` per row (SSSOM RDF serialisation). Non-SSSOM columns (e.g. `object_definition`) are ignored and noted in the output header. A row that cannot be emitted (missing triple value, unknown CURIE prefix) is an error and exits 1. Writes `docs/validation_results/build_sssom_ttl-<timestamp>.md`.
5. `python src/validate-ttl.py [--profile vocab|glossary] [--no-report] [path ...]` — runs the 15 SKOS conformance check groups on `data/vocabs/*.ttl`, excluding `agents.ttl`, `*-mappings.ttl` and `*_sssom_mappings.ttl` since none declares a ConceptScheme. Every validation stage, rule and severity is tabulated in `docs/specifications/vocabulary-validation.md`, which also maps the 2026-12-06 review findings to the rules that now catch them. Pass paths explicitly to check other files. Exit code 1 on any failure. Writes `docs/validation_results/validate-ttl-<timestamp>.md`.
6. `python src/publish_to_vocab_publisher.py [--dry-run] [--target DIR]` — mirrors `data/` into the vocab-publisher web app, except vocabularies listed in `unpublished-vocabs.json` at the repo root (currently `type-status`): their `data/vocabs/{id}.ttl` and companion `{id}-mappings.ttl` / `{id}_sssom_mappings.ttl` files are skipped by both publish scripts, so a vocabulary that is not ready for publication stays here without reaching the publisher. Remove the id from that file to publish it. **Default target is the hardcoded Windows path** `G:\repos\vocabularies\vocab-publisher\data`; on other machines pass `--target`. Files present only in the target (manifest.ttl, content/, glossaries/, etc.) are never touched. Before overwriting anything it snapshots the whole target to `temp/publisher-data-backup-YYYYMMDD-HHMMSS/` (gitignored). It then runs `npm run index` and `node scripts/verify-static.js` in the publisher: on success the backup is deleted; on failure it is kept, the exit code is 1, and `--restore [NAME]` rolls the target back (newest backup by default). `--no-verify` skips the checks and keeps the backup; `--clean-backups` deletes all backups.
   - `python src/sync_to_publisher.py` is the `.env`-driven alternative with scoping: `--only vocabs`, `--vocab hazard-type`, `--glossary gcdm`, `--dry-run`, `--force` (recopy identical files), `--delete` (prune target-only files within scope). Exits with an error if no publisher path is configured.

Standalone helpers: `cleanup_ttl_prefixes.py` (idempotent prefix scrub of `data/vocabs/*.ttl`, supports `--dry-run`); `build_agents_template.py` (regenerates the heavily-styled `AgentsTemplate.xlsx` source-of-truth template); `fetch_roles.py` / `fetch_roles_cit2.py` (one-shot scrapers for ISO 19115-3 CI_RoleCode codelist HTML).

## Classification scheme pipeline (xlsx → CSV → XKOS TTL)

Classification systems live in `sources/classification-systems/<system>/`, each authored in the **single `.xlsx` workbook in that folder**; the CSVs beside it are build output. Both scripts take the folder name (`meteorites`, `dana`, `strunz`, ...) or `--all`; nothing about a system is hard-coded. There are three systems: `meteorites` (Weisberg, McCoy & Krot 2006), `dana` (Dana 8th edition) and `strunz` (Nickel-Strunz 10th edition, Strunz-mindat). The `dana` and `strunz` workbooks are generated by `geospecimens-db-utils`; fix the generator, not the workbook.

Every workbook has the same sheets, named with a shared stem (`meteorite_`, `dana_`, `strunz_`): `<stem>_classification_scheme` (`key,value,notes` metadata), `<stem>_classification` (one row per concept), `<stem>_ranks` (the ranks, highest first), `<stem>_sources` (bibliography) and `<stem>_data_dictionary`; `README` is skipped. The stem is discovered from the `*_classification_scheme.csv` file, the output file name from the last segment of `base_iri`.

1. `python src/build_classification_csvs.py <system>|--all` writes every sheet (except `README`) to `<sheet name>.csv`. It also generates `<stem>_closure.csv` from the `<stem>_classification` sheet. Before writing anything, it checks `id`/`parent_id` sheets against the parent chain: parents must resolve and ids be unique, and `depth` / `materialized_path` must match. `path_labels` is authored, since it uses abbreviations, and is not checked. Writes `docs/validation_results/build_classification_csvs-<timestamp>.md`.
2. `python src/build_xkos_ap_no.py <system>|--all` builds the XKOS-AP-NO serialisation from that system's CSVs (rdflib-based; profile shapes in `sources/schemas/xkos/`). It writes identical output next to the CSVs and to `data/vocabs/<slug>.ttl` (`meteorite-classification`, `dana-classification`, `nickel-strunz-classification`). `--list` shows the systems and their output files.
   - Scheme-level metadata (base IRI, namespaces, prefixes, titles, publisher, language, status, dates, KOS type, rank scheme) lives in the `<stem>_classification_scheme` sheet as `key,value,notes` rows; a value can reference another key as `{key}`, e.g. `{base_iri}/level/`. The `kos_type` key supplies the `bartoc:kos-type` that `validate-ttl.py` requires. Optional keys: `modified` (also `dcat:version`, blank = build date), `version` (the source edition, `owl:versionInfo`), `value_set_uri` (`prov:wasDerivedFrom`), `notation_pattern` (a regex every non-root code is checked against). Unknown keys and item columns are listed in the report as not serialised, never dropped silently.
   - Ranks come from `<stem>_ranks.csv` (`rank, order, depth, name, definition, notation_pattern, notation_note, concept_count`): concepts at `{base_iri}/rank/{rank}` in their own scheme, ordered by `skos:notation` = `order` and `xkos:next`/`xkos:previous`; each `xkos:ClassificationLevel` is `xkos:organizedBy` its rank and carries `xkos:notationPattern` / `rdfs:comment` from the pattern columns. Every `rank` value in the items must be `root` (the single parentless row) or a rank in this table.
   - Build checks: errors (missing CSV or key, unknown rank, duplicate slug, bad rank order, several roots) stop that system; warnings (`concept_count` mismatch, child not below its parent in rank order, code not matching a `notation_pattern`) are reported. Writes `docs/validation_results/build_xkos_ap_no-<timestamp>.md`.
3. Validate and publish as for vocabularies. The publisher regenerates its URI registry (`src/config/uris.json`) from the TTLs on `npm run index`, so a new system is registered by publishing it; list its slug in `unpublished-vocabs.json` to hold it back instead.

## Classification schema pipeline (dataset copy + field answers → XKOS-AP-NO TTL)

A **classification schema** describes the structure of a classification system and holds none of its items: the levels, the rank at each level, and the notation pattern of the codes at each level. It is a separate published resource from the classification (publisher section "Classification Schemas", IRI `https://kos.geospecimens.org/schema/<id>-classification-schema`: schemas have their own `/schema/` namespace where the classification systems use `/def/<id>-classification`; ranks, levels and references sit beneath it at `/rank/`, `/level/` and `/reference/`). There are three: `nickel-strunz`, `dana` and `meteorite`.

Sources live in `sources/classification-schemas/<id>/` (the folder name is the schema id):

- `dataset/` holds a **copy** of the classification system's CSVs. `--from-system <system>` copies them from `sources/classification-systems/<system>/` (all but `*_closure.csv`); re-run it to refresh the copy after the system changes. Tables are found by suffix: `*_classification.csv` (items, required), `*_ranks.csv`, `*_classification_scheme.csv`, `*_sources.csv` (optional).
- `schema-fields.json` records where each field that the items cannot supply comes from: `{"value": "text"}` is a single string (for a level field, shared by all levels), `{"column": "name"}` maps a column of the ranks table (level fields) or a key of the key,value metadata table (schema fields), and `null` leaves an optional field empty.

`python src/build_classification_schema.py <id> [--from-system SYSTEM]` (or `--all`, `--list`) writes `data/classification-schemas/<id>-classification-schema.ttl`.

- **Derived from the items, never asked for:** the levels (the distinct `rank` values, ordered by the depth most of their items sit at), each level's depth and an example code.
- **Everything else is asked for.** A field missing from `schema-fields.json` is prompted for on the terminal, with a suggestion when the dataset has a column or key of the same name; the answer (text, or `=name` to map a column) is saved to the file, so the next run asks nothing. Without a terminal, or with `--no-prompt`, a missing required field is an error that names the field and the suggestion; `--prompt` forces the prompts (answers can be piped in).
- **The output must conform to XKOS-AP-NO** or the build fails. The schema is a small XKOS classification whose categories are the ranks: a `skos:ConceptScheme` with `xkos:numberOfLevels` and `xkos:levels`, one `xkos:ClassificationLevel` per rank (`xkos:depth`, `xkos:notationPattern`, `skos:member` and `xkos:organizedBy` the rank concept), rank concepts chained by `xkos:isPartOf` and `xkos:next`/`xkos:previous`, and `dct:subject` naming the classification described. The schema carries `bartoc:kos-type` `nkostype#classification_schema` (the `kos_type` field, mapped from the dataset's `kos_type` key; any other namespace is a build error). `check_ap_no()` applies the constraints of `sources/schemas/xkos/xkos-ap-no-shacl-v1.ttl` for those four classes in Python (`pyshacl` is not a dependency); if you add a property to the output, add its constraint there.
- Warnings: a rank whose items sit at more than one depth, codes that miss their level's `notation_pattern`. Writes `docs/validation_results/build_classification_schema-<timestamp>.md`.
- `validate-ttl.py` does not cover `data/classification-schemas/` (its rules are for vocabularies); the build's own checks are the validation stage.

Publish as for vocabularies (`publish_to_vocab_publisher.py` mirrors all of `data/`; `sync_to_publisher.py --only classification-schemas` scopes to the schemas). The publisher builds the section with `scripts/build-classification-schemas.js`.

## Glossary pipeline (4-file source set → JSON + TTL)

Glossaries are authored not in Excel but as a standard four-file set under `sources/glossaries/<slug>/`: `glossary-config-entry.jsonc` (required metadata), `glossary-terms.csv` (required rows), `glossary-meta.csv` (optional creator/publisher/prefix/rights + term URI base), `glossary-sources.csv` (optional citations). Filenames are folder-based and unprefixed; the folder name is the slug (legacy acronym-prefixed names are still accepted as a fallback).

1. `python src/build_glossary_csvs.py <slug>` — *optional*; only for glossaries authored in a `verbatim/` subfolder. Converts verbatim CSVs → canonical `glossary-*.csv`. Glossaries authored directly in canonical form skip this step.
2. `python src/build_glossary_json.py <slug>|--all` — 4-file set → `data/glossaries/<slug>/glossary.json` (consumed by the vocab-publisher web app).
3. `python src/build_glossary_ttl.py <slug>|--all [--status STATUS]` — 4-file set → `data/glossaries/<slug>/<slug>.ttl` (SKOS RDF; shares the same parser as the JSON builder). Emits one `skos:ConceptScheme`, one `skos:Concept` per term at `<uri>/term/<id>` (flat, so every term is a top concept), and one `skos:Collection` per category. `reg:status` defaults to `stable`.
4. `python src/validate-ttl.py data/glossaries/<slug>/<slug>.ttl` — the same checks apply under the `glossary` profile (chosen automatically for files under a `glossaries` folder), where the rules the glossary builder cannot satisfy — literal agents, scheme `skos:prefLabel`/`skos:definition`, sentence-form definitions, version/modified agreement, KOS type — are warnings instead of errors.

Publish with `publish_to_vocab_publisher.py` as for vocabs (it mirrors all of `data/`, including `data/glossaries/`).

> **See [`QUICK-REFERENCE.md`](QUICK-REFERENCE.md)** for a condensed command cheat-sheet covering both the vocabulary and glossary flows.

## xlsx → TTL conversion: behaviours to know

`src/xlsx-to-ttl.py` is the heart of the pipeline. Several non-obvious behaviours are deliberate:

- **Each workbook is loaded twice** — `data_only=False` for the Concepts sheet (to preserve `="base/"&B2` formula strings in `conceptIRI` cells, resolved via `_eval_formula`); `data_only=True` for everything else, including the Mappings sheet whose `conceptIRI` is typically a formula referring back to the Concepts sheet's cached value.
- **Sheet-name lookup is case-insensitive and accepts a typo**: `Namespeces` is recognised as `Namespaces` (and the typo is reported as a data-quality issue in the output's header comment).
- **Three column-naming conventions** (`bare`, `prefixed`, `mixed`) coexist across workbooks. `CS_KEY_ALIASES`, `CONCEPT_COL_ALIASES`, and `MAPPINGS_COL_ALIASES` normalise them. Language-tag variants like `skos:prefLabel@de` are handled separately by `_normalize_concept_col` (regex strips the namespace prefix while preserving the `@lang` suffix).
- **Top-concept reconciliation**: if the scheme-level `hasTopConcept` cell has truncated/empty-slug URIs (a known authoring quirk), `skos:hasTopConcept` is rebuilt from each concept's `isTopConceptOf` column. The reconciliation is reported in the output's header.
- **Scheme labelling uses `dcterms:title` / `dcterms:description`**; `skos:prefLabel` / `skos:definition` have been dropped from the scheme-level template (`BaseTemplate.xlsx`). The converter still emits them if a workbook has those rows, but the validator no longer requires them.
- **`normalize_iri()` rewrites `http://kos.geospecimens.org` → `https://`** on every concept/scheme IRI silently (`build_agents_ttl.py` applies the same rewrite to `map`-sheet `resourceURI`s). Other http→https mismatches are flagged but not rewritten.
- **Agents come only from `Agents.xlsx`, embedded into each vocabulary TTL.** An `Agents` sheet in a vocabulary workbook is ignored (the output header notes it). `xlsx-to-ttl.py` loads `Agents.xlsx` once (reusing the `build_agents_ttl.py` loaders and `render_agent_block`). For each scheme it looks up the `map` sheet rows whose `resourceURI` equals the scheme IRI, then emits:
  - one `prov:qualifiedAttribution` / `dcat:hadRole` per agent (the pattern `vocab-publisher`'s `profiles.ttl` renders);
  - `dcterms:publisher` / `creator` / `contributor` as agent IRIs by role (`DC_ROLE_MAP`), falling back to the Concept Scheme sheet literal;
  - agent description blocks for the mapped agents plus any agents they reference.

  The publisher's `build-vocabs.js` drops literal creators/publishers, so they need to be IRIs to display. **After editing `Agents.xlsx`, re-run both `build_agents_ttl.py` and `xlsx-to-ttl.py`.** The first rebuilds the central `agents.ttl` registry, which vocab-publisher uses as its agent lookup. The second rebuilds the embedded copies, which keep each vocabulary self-contained when exported.
- **Concept columns are either rendered or reported, never silently dropped.** `CONCEPT_COL_ALIASES` + `KNOWN_CONCEPT_KEYS` define what `render_concept` emits (including `skos:scopeNote`, `skos:example`, `skos:hiddenLabel`, `dcterms:isReplacedBy`, `dcterms:source`, `rdfs:isDefinedBy`, concept-level `dcterms:created`/`modified`, a second `rdf:type`, and `kosmeta:is-material-aggregate`). Any other header is listed under "Data issues / transformation notes" in the TTL header. When adding a column, add it to both tables and to the renderer.
- **The KOS type is recorded only under the `bartoc:kos-type` key** (one or more NKOS KOS Types IRIs, comma-separated; `skos:ConceptScheme` may be listed as BARTOC does but is not emitted) and is emitted as `bartoc:kos-type` (`http://bartoc.org/kos-type`). The `nkostype:` and `dcterms:type` keys were retired on 2026-12-07 and are workbook errors; `dcterms:type` in a TTL fails validation. The publisher reads the same predicate (`P.kosType` in `build-vocabs.js`, mirrored in `rdf-serializers.js` and `resolver.php`) and treats `nkostype#classification_schema` as the XKOS classification marker.
- The output Turtle uses fixed column-aligned formatting (`INDENT=4`, `PROP_W=25`, `BN_INDENT=8`, `BN_PROP_W=17`). When editing renderers, preserve these to avoid noisy diffs in `data/vocabs/`.

## Validation (`src/validate-ttl.py`)

Fifteen check groups per file: turtle syntax; at least one ConceptScheme; required scheme metadata (dcterms:title/description, dcterms:created/modified, dcterms:publisher/creator, reg:status); required concept metadata (skos:prefLabel, skos:definition, skos:inScheme, reg:status, skos:notation); inScheme back-reference; bidirectional hasTopConcept/topConceptOf consistency (error); IRI base-prefix consistency (warning); duplicate prefLabel and altLabel-equals-prefLabel collisions; ISO `YYYY-MM-DD` dates with created ≤ modified, version = modified and no concept modified after the scheme; reg-statuses IRIs with scheme/concept maturity agreement; superseded concepts carry `dcterms:isReplacedBy` to a current concept; hierarchy integrity (targets exist, no top concept with a broader, no orphan current concept, no cycles); text rules (definitions are complete sentences, language tags, no stray whitespace, no text repeated across scheme note properties, no concept count in the description, no `http://kos.geospecimens.org`); scheme conventions (no scheme prefLabel/definition, `bartoc:kos-type` present and no `dcterms:type`, agents are described IRIs, derivation mode agrees with `prov:wasDerivedFrom`, citation names the title); and no subject declared twice in the Turtle text. Errors fail the run; warnings don't. Rules marked *strict* in the spec are warnings under the `glossary` profile.

**When a rule fails, fix the source** (`.xlsx`, classification workbook or glossary CSV), never the generated TTL. When you add a convention to the project, add the rule here and its row to `docs/specifications/vocabulary-validation.md` in the same change.

All four stage-1–4 scripts write a Markdown summary to `docs/validation_results/<process>-YYYY-MM-DD-HHMMSS.md` via `src/validation_report.py` (`--no-report` skips it). The folder holds run artefacts and is not git-ignored.

Run a single file: `python src/validate-ttl.py data/vocabs/hazard-type.ttl`.

## Layout cheat-sheet

- `sources/xlsx/` — authoring workbooks (one per vocab + `Agents.xlsx`). `~$*.xlsx` Excel lock files and `Agents.xlsx` are skipped by `xlsx-to-ttl.py`.
- `sources/templates/` — `BaseTemplate.xlsx` is the starting point for new vocab workbooks; its Concept Scheme sheet defines the expected row keys.
- `sources/schemas/` — third-party reference vocabs (foaf, skos, isoroles, xkos, etc.) used as context, not regenerated.
- `sources/classification-schemas/<id>/` — a classification schema's sources: `dataset/` (a copy of the classification system's CSVs) and `schema-fields.json` (the publisher's answers). Output goes to `data/classification-schemas/<id>-classification-schema.ttl`.
- `sources/drafts/` — work-in-progress workbooks/glossaries not yet picked up by the pipeline.
- `docs/xlsx-to-ttl-process.md` — authoritative documentation of the field-mapping rules and known per-workbook quirks; consult before changing the converter. `docs/generate_glossary.md` covers the glossary flow.
- `data/vocabs/` — generated SKOS TTLs. **Treat as build output**; do not hand-edit unless you also update the upstream xlsx.
- `docs/validation_results/` — timestamped Markdown summary reports from every validation run (`validate-ttl`, `xlsx-to-ttl`, `build_classification_csvs`, `build_xkos_ap_no`, `build_classification_schema`, `build_sssom_ttl`). Generated; created on first run.
- `data/config/` — `profiles.ttl`, `workspaces.ttl` (Prez catalogue config, hand-written).
- `samples/mappings/` — example TTL snippets for the SKOS Mappings format.
- `src/archive/` — superseded converter scripts (`xlsx-to-ttl-prezlite.py`, prior `xlsx-to-ttl.py`); the current `src/xlsx-to-ttl.py` is the merged successor of both.
- `export/` — staging area mirroring `data/` for the vocab-publisher; usually empty in-repo.
