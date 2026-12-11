# Specification: Vocabulary Validation

The checks run against vocabulary files, from source workbook to published site. Most of the rules in stages 1 and 2 were added on 2026-12-07 so that the problems found in the [2026-12-06 metadata review](../reports/vocabulary-metadata-review-2026-12-06.md) fail validation instead of waiting for a reviewer; [section 6](#6-review-findings-and-the-rules-that-cover-them) maps each finding to its rule.

| Stage | Process | Runs against | Fails the run? | Report |
|---|---|---|---|---|
| 1 | [Conformance checks](#1-conformance-checks-validate-ttlpy) — `src/validate-ttl.py` | `data/vocabs/*.ttl`, glossary TTLs | Yes, on any error | `docs/validation_results/validate-ttl-*.md` |
| 2 | [Workbook checks](#2-workbook-checks-xlsx-to-ttlpy) — `src/xlsx-to-ttl.py` | `sources/xlsx/*.xlsx` → generated TTL | Yes, on any error (TTL still written) | `docs/validation_results/xlsx-to-ttl-*.md` |
| 3 | [Classification integrity](#3-classification-integrity-build_classification_csvspy) — `src/build_classification_csvs.py`, then [XKOS build checks](#3b-xkos-build-checks-build_xkos_ap_nopy) — `src/build_xkos_ap_no.py` | `sources/classification-systems/<system>/*.xlsx`, then its CSVs | Yes; nothing is written | `docs/validation_results/build_classification_csvs-*.md`, `build_xkos_ap_no-*.md` |
| 4 | [SSSOM checks](#4-sssom-checks-build_sssom_ttlpy) — `src/build_sssom_ttl.py` | SSSOM sheets → `*_sssom_mappings.ttl` | Yes, on any error (TTL still written) | `docs/validation_results/build_sssom_ttl-*.md` |
| 5 | [Publication checks](#5-publication-checks-verify-staticjs) — `vocab-publisher/scripts/verify-static.js` | Published resource files | Yes | console |

Severity: **Error** fails the run (exit 1); **Warning** is reported but passes; **Note** is informational.

## Summary reports

Every stage 1–4 run writes a Markdown summary to `docs/validation_results/` (created on first use) named `<process>-YYYY-MM-DD-HHMMSS.md`, for example `docs/validation_results/validate-ttl-2026-12-07-164945.md`. If two runs share a second, `-2`, `-3`, … is appended. The writer is `src/validation_report.py`; each report has a per-file PASS/FAIL table with error, warning and note counts, then every finding in full. Pass `--no-report` to any of the scripts to skip it. The reports are run artefacts; keep or prune them as you prefer (they are not git-ignored).

---

## 1. Conformance checks (`validate-ttl.py`)

```bash
python src/validate-ttl.py                               # all vocabularies
python src/validate-ttl.py <path.ttl> ...                # named files
python src/validate-ttl.py --profile glossary <path.ttl> # force a profile
```

**Scope:** `data/vocabs/*.ttl` by default, excluding `agents.ttl`, `*-mappings.ttl` and `*_sssom_mappings.ttl` (none declares a ConceptScheme).

**Profiles.** The `vocab` profile applies every check at full severity. Files under a `glossaries` folder get the `glossary` profile automatically: the glossary builder emits literal agents and scheme-level `skos:prefLabel`/`skos:definition` by design, glossary definitions are not always sentences, and glossary versions are not date-based, so the rules marked *strict* below become warnings there. Everything else is identical.

| # | Check | Rule | Severity |
|---|---|---|---|
| 1 | Turtle syntax | File parses with rdflib. Failure stops all further checks. | Error |
| 2 | ConceptScheme | At least one `skos:ConceptScheme`. Failure stops all further checks. With several, the one with most member concepts is primary (tie-break: has `xkos:numberOfLevels`); checks 3 and 6–13 run per scheme over its members; check 14 runs on the primary scheme. | Error |
| 3 | Scheme metadata | Each scheme has every [required scheme property](#required-scheme-properties). | Error |
| 4 | Concept metadata | Every `skos:Concept` has every [required concept property](#required-concept-properties), `skos:notation` included. | Error |
| | | File has no `skos:Concept` at all. | Warning |
| 5 | Scheme membership | Each concept's `skos:inScheme` names a scheme declared in the file. | Error |
| 6 | Top concepts | `skos:hasTopConcept` and `skos:topConceptOf` agree in both directions. | Error |
| | | Every `skos:hasTopConcept` target is typed `skos:Concept`. | Error |
| 7 | IRI base | Concept IRIs begin with the scheme IRI. | Warning |
| | | Differ only by `http`/`https`. | Warning |
| 8 | Labels | No two concepts in a scheme share a `skos:prefLabel` in the same language (case-insensitive). | Error |
| | | No `skos:altLabel` equals any concept's `skos:prefLabel` in the same language. | Error |
| | | The same `skos:altLabel` on two concepts. | Warning |
| 9 | Dates | `dcterms:created`, `dcterms:modified`, `dcat:version` on the scheme and `dcterms:created`/`modified` on concepts are ISO 8601 text, `YYYY-MM-DD`. | Error |
| | | Scheme `dcterms:created` is not later than `dcterms:modified`. | Error |
| | | `dcat:version` equals `dcterms:modified` (date-based versioning). | Error (strict) |
| | | No concept `dcterms:modified` is later than the scheme's `dcterms:modified`. | Error (strict) |
| 10 | Registry status | Every `reg:status` on the scheme and concepts is an IRI under `https://linked.data.gov.au/def/reg-statuses/` with a known local name. | Error |
| | | An accepted/stable/valid scheme has no submitted/experimental/reserved/addition concepts. | Error |
| | | A submitted/experimental scheme has no accepted/stable/valid concepts. | Error |
| 11 | Supersession | A superseded concept has `dcterms:isReplacedBy`. | Error |
| | | The replacement is a `skos:Concept` in the file and is not the concept itself. | Error |
| | | The replacement is itself deprecated/superseded/invalid/retired. | Warning |
| | | `dcterms:isReplacedBy` on a concept that is not superseded. | Warning |
| 12 | Hierarchy | `skos:broader`, `skos:narrower`, `skos:related` targets are concepts in the file and not the subject itself. | Error |
| | | No concept is both `skos:topConceptOf` the scheme and has `skos:broader`. | Error |
| | | Every current concept (not deprecated/superseded/invalid/retired/notAccepted) has `skos:broader` or `skos:topConceptOf`. | Error |
| | | No `skos:broader` cycle. | Error |
| 13 | Text | Every `skos:definition` is a complete sentence: starts with a capital letter or digit, ends with `.`, `!` or `?` (a closing quote or bracket may follow). | Error (strict) |
| | | No literal on the scheme or a concept has leading or trailing whitespace. | Error |
| | | `skos:prefLabel`, `skos:altLabel`, `skos:definition`, `dcterms:title`, `dcterms:description` carry a language tag. | Error |
| | | No two of `dcterms:description`, `dcterms:provenance`, `skos:historyNote`, `skos:scopeNote`, `vann:usageNote`, `skos:note`, `skos:changeNote` on the scheme hold the same text. | Error |
| | | `dcterms:description` does not state a concept count ("17 concepts"). | Error |
| | | No IRI or literal in the file uses `http://kos.geospecimens.org`. | Error |
| 14 | Scheme conventions | The scheme has no `skos:prefLabel` or `skos:definition` (title and description replace them). | Error (strict) |
| | | The scheme has `bartoc:kos-type` (KOS type). | Error (strict) |
| | | The scheme has no `dcterms:type` (retired 2026-12-07; the KOS type is `bartoc:kos-type` only). | Error |
| | | Every `bartoc:kos-type` value is in a KOS-type value domain (`http://w3id.org/nkos/nkostype#…` or `http://bartoc.org/kos-type/…`). | Warning |
| | | `dcterms:publisher`, `dcterms:creator`, `dcterms:contributor` are IRIs, not literals. | Error (strict) |
| | | Each agent IRI is described in the file (has at least one triple). | Error |
| | | A `reg:derivationMode` other than `none`/`original` has at least one `prov:wasDerivedFrom`. | Error |
| | | `reg:derivationMode` `none` with `prov:wasDerivedFrom` present. | Warning |
| | | No `prov:wasDerivedFrom` IRI is a namespace stub (ends in `_`, `#` or `:`); no literal shorter than 8 characters. | Error |
| | | `schema:citation` contains the `dcterms:title` text. | Warning |
| 15 | Duplicate blocks | No subject is declared twice in the Turtle text (a duplicated source row; the triples merge silently in RDF). | Error |

### Required scheme properties

| Property | Purpose |
|---|---|
| `dcterms:title` | Scheme name |
| `dcterms:description` | Scheme summary |
| `dcterms:created` | Creation date |
| `dcterms:modified` | Last-change date |
| `dcterms:publisher` | Publishing agent |
| `dcterms:creator` | Creating agent |
| `reg:status` | Registry status |

### Required concept properties

| Property | Purpose |
|---|---|
| `skos:prefLabel` | Preferred label |
| `skos:definition` | Definition |
| `skos:inScheme` | Owning scheme |
| `reg:status` | Registry status |
| `skos:notation` | Code (by convention the lower-camel-case form of the IRI slug for xlsx vocabularies; classification codes for XKOS schemes) |
| `bartoc:kos-type` | KOS type (strict): `http://bartoc.org/kos-type`, with NKOS KOS Types or BARTOC KOS type IRIs as values. The only KOS-type predicate since 2026-12-07. |

---

## 2. Workbook checks (`xlsx-to-ttl.py`)

Run during conversion. Each finding is written with its severity to the header comment of the generated TTL (`# Data issues / transformation notes`), printed to the console, and collected in the summary report. The TTL files are always written so the result can be inspected, but any error makes the script exit 1; do not publish until the workbook is fixed.

| Check | Rule | Severity |
|---|---|---|
| Scheme keys | Every Concept Scheme key is a known key (alias table) or an informative key (`scheme namespace`, `concept namespace`, `rdf:type`). | Error |
| | `skos:prefLabel` / `skos:definition` rows with a value at scheme level (use `dcterms:title` / `dcterms:description`). | Error |
| | Retired KOS-type keys `nkostype:` and `dcterms:type` (the KOS type is recorded only under `bartoc:kos-type`). | Error |
| | Legacy spellings: `regstatus:derivationMode`, `keyword`, `wasDerivedFrom` (use `reg:derivationMode`, `dcat:keyword`, `prov:wasDerivedFrom`). | Warning |
| Dates | Scheme `created`/`modified`/`version` and concept `created`/`modified` are ISO 8601 text `YYYY-MM-DD` (legacy integers and Excel dates are still converted). | Error |
| Concept rows | No `conceptIRI` appears on more than one row. | Error |
| Concept columns | Every Concepts-sheet header is a known column or a language-tag variant of one; anything else would not be emitted. | Error |
| Scheme membership | `skos:inScheme` names an IRI other than `vocabularyIRI`. | Error |
| Top concepts | The scheme-level `skos:hasTopConcept` cell agrees with the concept-level `skos:topConceptOf` column: no truncated IRIs, no IRI without a concept row, no listed concept whose `topConceptOf` is empty, no `topConceptOf` concept missing from the cell. The emitted triples always come from the concept column. | Error |
| Broader links | `skos:broader` targets a concept not in the workbook. | Error |
| Supersession | A `superseded` concept has `dcterms:isReplacedBy`, and the target is a concept row. | Error |
| Sheet name typo | Namespaces sheet named `Namespeces`. | Warning |
| Scheme IRI scheme | `vocabularyIRI` is `http://` while concepts use `https://`. | Warning |
| Concept IRI base | Concept IRIs sit under a parent other than `vocabularyIRI`. | Warning |
| Agents in workbook | Vocabulary workbook has an `Agents` sheet (ignored; agents come from `Agents.xlsx`). | Note |
| Agent map | `Agents.xlsx` `map` sheet names a scheme with no workbook (full runs only). | Warning (run note) |
| IRI normalisation | `http://kos.geospecimens.org` IRIs are rewritten to `https://`. | Silent |
| Unused prefixes | `@prefix` lines not used in the body are removed. | Silent |
| Sanity count | Generated file has exactly one ConceptScheme and ≥ 1 Concept (needs rdflib). | Error |

---

## 3. Classification integrity (`build_classification_csvs.py`)

```bash
python src/build_classification_csvs.py <system>|--all
```

Applies to every sheet with `id`/`parent_id` columns. Any failure aborts before any CSV is written. The report lists the sheets verified.

| Check | Rule | Severity |
|---|---|---|
| Row id | Every row has an `id` | Error |
| Unique ids | No `id` repeats within a sheet | Error |
| Parent chain | Every `parent_id` resolves, without cycles | Error |
| Depth | `depth` equals the parent-chain length | Error |
| Path | `materialized_path` equals the parent-chain ids | Error |
| Path labels | `path_labels` | Not checked (authored) |

### 3b. XKOS build checks (`build_xkos_ap_no.py`)

```bash
python src/build_xkos_ap_no.py <system>|--all
```

Runs on the CSVs of one system (`meteorites`, `dana`, `strunz`, …) before the Turtle is serialised. An error stops that system (no TTL is written for it, the run exits 1); other systems in an `--all` run still build.

| Check | Rule | Severity |
|---|---|---|
| CSV set | `<stem>_classification_scheme.csv`, `<stem>_classification.csv`, `<stem>_ranks.csv` and `<stem>_sources.csv` exist, with their required columns | Error |
| Scheme keys | Every key in `REQUIRED_META` has a value; every `{key}` reference resolves; `created` / `modified` are `YYYY-MM-DD` | Error |
| Source reference | `source_reference` is a `cite_key` in `<stem>_sources.csv` | Error |
| Rank table | `order` runs 1..n without gaps; rank names unique; every rank has a `definition` | Error |
| Rank values | Every item `rank` is `root` or a rank in `<stem>_ranks.csv` | Error |
| Root | Exactly one row has an empty `parent_id`, and only that row has rank `root` | Error |
| Concept slugs | Slugs minted from `name` are unique (they become the concept IRIs) | Error |
| Rank counts | `concept_count` in the rank table equals the number of rows at that rank | Warning |
| Rank order | A child's rank is below its parent's rank (parent `root` excepted) | Warning |
| Notation pattern | Codes match the rank's `notation_pattern`, and all non-root codes match the scheme's `notation_pattern` | Warning |
| Unused input | Scheme keys and item columns the serialiser does not read are listed | Note |

Generated XKOS TTL is then checked with stage 1. The scheme sheet's `kos_type` key supplies the `bartoc:kos-type` that stage 1 requires; `modified` also becomes `dcat:version`, satisfying the date-based versioning rule.

### 3c. Classification schema checks (`build_classification_schema.py`)

```
python src/build_classification_schema.py <id>|--all
```

Builds `data/classification-schemas/<id>-classification-schema.ttl` from the dataset copy and `schema-fields.json` in `sources/classification-schemas/<id>/`. An error stops that schema and nothing is written for it. Report: `docs/validation_results/build_classification_schema-*.md`. Stage 1 does not run on these files.

| Check | Rule | Severity |
|---|---|---|
| Dataset | `dataset/` exists and has one `*_classification.csv` with columns `id`, `parent_id`, `rank`, `code` | Error |
| Root | Exactly one row has an empty `parent_id`; every other row has a rank, and not the root's | Error |
| Parent chain | Every `parent_id` is an `id`, without cycles | Error |
| Required fields | Every required schema and level field has an answer in `schema-fields.json` (or is given at the prompt) | Error |
| Mappings | A mapped column exists in the ranks table, a mapped key in the metadata table, and every level gets a value for a required field | Error |
| Dates | `created` and `modified` are ISO 8601 (`YYYY-MM-DD`) | Error |
| Schema IRI | Ends in `/<id>-classification-schema` (the folder name plus the suffix), in the `/schema/` namespace by default | Error |
| KOS type | `kos_type` is an NKOS KOS Types IRI (`http://w3id.org/nkos/nkostype#…`), emitted as `bartoc:kos-type` | Error |
| XKOS-AP-NO | The output meets the profile's constraints for `skos:ConceptScheme`, `xkos:ClassificationLevel`, `skos:Concept` and `rdf:List` (cardinalities, value classes, datatypes, EU language IRI) | Error |
| Rank depth | All items of a rank sit at one depth below the root | Warning |
| Notation pattern | Codes at a level match its `notation_pattern` | Warning |
| Unused ranks | Every row of the ranks table names a rank some item carries | Warning |

---

## 4. SSSOM checks (`build_sssom_ttl.py`)

```bash
python src/build_sssom_ttl.py [Workbook ...]
```

| Check | Rule | Outcome |
|---|---|---|
| Sheet present | `SSSOM` sheet has at least one data row | Workbook skipped; note |
| Vocabulary IRI | Concept Scheme sheet has `vocabularyIRI` | Error; exit 1 |
| Required columns | `subject_id`, `predicate_id`, `object_id` headers present | Error; exit 1 |
| Required values | Row has all three triple values | Row omitted; **Error**; exit 1 |
| CURIE prefixes | Every CURIE uses a built-in or Namespaces-sheet prefix | Row omitted; **Error**; exit 1 |
| Known slots | Columns are SSSOM slot names | Others ignored; note |
| Licence | Concept Scheme sheet has `schema:license` | Note (SSSOM requires one) |
| Parse check | Output parses with rdflib (if installed) | Error; exit 1 |

A row that cannot be emitted was previously a note. It is now an error because an omitted mapping is lost data: the 2026-12-06 review found a stray malformed row that had been skipped silently.

---

## 5. Publication checks (`verify-static.js`)

Run in `vocab-publisher/` after `npm run index`; also run by `publish_to_vocab_publisher.py`.

```bash
node scripts/verify-static.js
```

| Check | Rule | Severity |
|---|---|---|
| URI registry | Every scheme/concept URI in `src/config/uris.json` has a manifest entry, with none missing or extra | Error |
| Manifest keys | Each entry has `html`, `spa`, `turtle`, `json-ld`, `rdf-xml`, `json`, `label`, `kind`, `vocabId` | Error |
| Files exist | Each manifest URL resolves to a non-empty file (except `spa`) | Error |
| HTML | Has doctype, `rel="canonical"` and Turtle `rel="alternate"` links | Error |
| Turtle | Contains the canonical URI | Error |
| JSON-LD | Parses; `@id` matches; scheme node present | Error |
| RDF/XML | Starts with `<?xml`; has `rdf:about` for the canonical URI | Error |
| JSON | Parses; `uri` matches; no `ttlContent` leak | Error |

On failure, `publish_to_vocab_publisher.py` keeps its backup and exits 1; roll back with `--restore`.

---

## 6. Review findings and the rules that cover them

The [2026-12-06 review](../reports/vocabulary-metadata-review-2026-12-06.md) found the problems below. Those that a program can decide are now rules; the rest need a reader.

### Covered by a rule

| Review finding | Rule |
|---|---|
| KOS type recorded under undefined keys and published in none (1.1) | Stage 1 #14 requires `bartoc:kos-type` and rejects `dcterms:type`; stage 2 rejects unknown keys and the retired `nkostype:` / `dcterms:type` keys |
| Scheme-level `skos:prefLabel` / `skos:definition` still present (1.1, 3.1) | Stage 1 #14; stage 2 scheme keys |
| `regstatus:` is not a namespace (1.1) | Stage 2 legacy keys |
| Dates mixed `20260506`, `2026-09-11`, Excel datetimes (1.1, 3.1) | Stage 1 #9; stage 2 dates |
| Eight concept columns silently dropped (1.2) | Stage 2 concept columns (any unknown header is an error) |
| `isReplacedBy` missing from the TTL; superseded concepts without a pointer (1.2, 2.2) | Stage 1 #11; stage 2 supersession |
| Luster `waxy` duplicated as a row and in `hasTopConcept` (2.1) | Stage 2 concept rows; stage 1 #15 |
| `hasTopConcept` lists a concept with no row; stale `hasTopConcept` lists (2.1) | Stage 2 top concepts; stage 1 #6 (now an error) |
| Part Proportions concepts without `skos:notation` (2.1) | Stage 1 #4 |
| `explosive` definition with leading/trailing spaces (2.1) | Stage 1 #13 whitespace (the converter also strips cells) |
| Citation title copied from another vocabulary (2.1, 3.1) | Stage 1 #14 citation contains the title (warning) |
| `foliated-lamellar` / `micaceous` hierarchy, concept both top and with a broader (2.2) | Stage 1 #12 (structure only) |
| Scheme `submitted` with an `accepted` concept; accepted scheme with submitted concepts (2.3) | Stage 1 #10 |
| Workbook literals for publisher/creator contradicting the Agents map; literals dropped by the publisher (2.4) | Stage 1 #14 agents are IRIs and described |
| `skos:historyNote` holding a copy of the provenance (3.1) | Stage 1 #13 same text in two properties |
| `wasDerivedFrom` empty although `derivationMode` is `subsetting-and-extension`; namespace stubs ending in `_` (3.1) | Stage 1 #14 derivation |
| Scheme `modified` older than every concept's `modified` (3.1) | Stage 1 #9 |
| "It currently contains 17 concepts" (3.1) | Stage 1 #13 concept count |
| `http://kos.geospecimens.org/def/luster` link in a usage note (3.2) | Stage 1 #13 legacy host |
| Definitions as fragments with inconsistent punctuation (3.2) | Stage 1 #13 sentence check |
| Alternative labels equal to another concept's preferred label (Name Types restoration, 2026-12-07) | Stage 1 #8 |
| Stray malformed SSSOM row skipped with only a note (2026-12-07 fix) | Stage 4 skipped rows are errors |

### Not suitable for a rule

| Review finding | Why |
|---|---|
| Typos and garbled text ("catagorization", "to covers approval", "nepherite") | Needs a spell-checker with a domain dictionary; false positives on mineral names |
| Wrong supersession target (`sample-return` → `interstellar-material`), wrong broader (`banded` under `fibrous`), definitions that contradict the hierarchy (`gemstone`) | Semantic judgement about the domain |
| Property misuse by content: usage notes in `skos:editorialNote`, provenance in `skos:historyNote` (other than verbatim copies), bibliographic citations in `dcterms:provenance` | The text itself decides; the verbatim-copy case is covered |
| Scope and usage notes referring to superseded concepts by label | Label mentions in prose cannot be resolved reliably |
| "Proposed" Darwin Core wording; naming drift across title, description and scope note | Editorial |
| Notation disagreeing with the slug (`maxCrystalDimensionInMillimeters`) | The lower-camel-case convention holds for xlsx vocabularies but classification schemes use codes, so a global rule would be noise |
| Label style ("Acicular Parallel" vs "Fibrous, Parallel"), German label casing | Style |
| Boundary ambiguity in Part Proportions definitions | Domain decision |
| Which agent holds which role in `Agents.xlsx` | Governance decision; the rule only requires the result to be IRIs |
| An empty `isMaterialAggregate` column | An empty column is legal |
