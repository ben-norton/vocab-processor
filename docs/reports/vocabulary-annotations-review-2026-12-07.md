# VocabularyAnnotations.xlsx Review

**Date:** 2026-12-07
**File:** `sources/templates/VocabularyAnnotations.xlsx`
**Purpose:** Findings about the annotations template, split out of the vocabulary metadata review on 2026-12-07 so that the vocabulary report covers only the workbooks in `sources/xlsx/`. Most of the gaps and errors recorded on 2026-12-06 were fixed the same day; this lists what remains and what the converter changes of 2026-12-06 and 2026-12-07 have made stale.

## Stale usage notes

| Location | Issue |
|---|---|
| Concept tab, usage notes | `modified`, `example`, `hiddenLabel`, `isDefinedBy`, `isMaterialAggregate` and `isReplacedBy` still say "Not yet emitted by the converter". The converter has emitted all of them since 2026-12-06. |
| Concept tab, Scope Note | Usage note says the bare header `skos:scopeNote` "is not recognised by the converter and the values are dropped". The converter accepts the bare header. |
| ConceptScheme tab, KOS Type | Updated 2026-12-07: the row now defines `bartoc:kos-type` (`http://bartoc.org/kos-type`) as the only KOS-type key and predicate, with NKOS KOS Types IRIs as values; `dcterms:type` and `nkostype:` were removed from every workbook and are rejected by the converter and validator. The `bartoc` namespace was added to the Namespaces tab. |
| ConceptScheme tab, Change Note | Emitted at scheme level since 2026-12-07 and displayed by the publisher. The usage note should say it records status changes and other scheme-level modifications, one dated sentence per change. |
| ConceptScheme tab, History Note | Should state that it holds the scheme's history (restructurings, additions of concepts), not provenance or derivation sources, which belong in `dcterms:provenance` and `prov:wasDerivedFrom`. The workbooks were corrected on 2026-12-07. |
| ConceptScheme tab, Publisher / Creator / Contributor | Should state that the published values come from the `map` sheet of `Agents.xlsx` (publisher `geospecimens.org`; creator the Task Group or Ben Norton), and that the workbook literal is only a fallback. Contributor is unused since 2026-12-07. |
| ConceptScheme tab, Preferred Label / Definition | Both rows were removed from every workbook on 2026-12-07. Mark them as not used at scheme level (title and description replace them). |
| Concept tab, Provenance / Source | On 2026-12-07 the convention was adopted that concept-level `dcterms:provenance` may hold a bare bibliographic citation of the source of the definition. Record this so that `dcterms:source` is understood as optional. |
| Concept tab, Notation / Hidden Label | On 2026-12-07 the convention was adopted that `skos:notation` is the lower-camel-case form of the concept IRI's last segment and that `skos:hiddenLabel` may duplicate it. Record this. |

## Definitions and structure

| Location | Issue |
|---|---|
| ConceptScheme tab, Purpose | `tdwgutility:purpose` with term IRI "pending". Resolve or remove. |
| Concept tab, isRequired / isUnique | No namespace. Either assign one (e.g. `kosmeta:`) or mark as project-local. |
| ValueLists tab | "Subsetting & Extension" appears twice (under Extension and under Subsetting) with the same IRI. |
| Meta tab | "Last Modified" is 2026-02-22; the file was substantially edited on 2026-12-06. |
