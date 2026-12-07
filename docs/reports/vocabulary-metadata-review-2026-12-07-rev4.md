# Vocabulary Metadata Review

**Date:** 2026-12-07 (fourth revision, after the KOS-type change to `bartoc:kos-type`)
**Supersedes:** `vocabulary-metadata-review-2026-12-07.md` (third revision)
**Scope:** Every sheet of the nine vocabulary workbooks in `sources/xlsx/` (Meta, Namespaces, Concept Scheme, Concepts, Mappings, SSSOM and any extra sheet), plus the `agents` and `map` sheets of `Agents.xlsx`
**Related:** the annotations template is reviewed in `vocabulary-annotations-review-2026-12-07.md`; validation rules are specified in `docs/specifications/vocabulary-validation.md`
**Method:** Each workbook was dumped cell by cell and read in full. Mechanical checks (whitespace, terminal punctuation, notation convention, Meta-sheet dates, Namespaces-sheet contents, shared alternate labels) were run across all nine. Then the full pipeline was run: `xlsx-to-ttl.py`, `build_sssom_ttl.py`, `validate-ttl.py`, `sync_to_publisher.py`, and the publisher's `npm run index`, `verify-static.js` and test suite.

## Summary

All nine workbooks pass every validation stage. The converter reports no workbook findings, all ten vocabulary TTLs pass the fifteen validation groups, the publisher index rebuilds without warnings, `verify-static` reports no failures and the 112 publisher tests pass. One validator warning remains (section 3.9, Type Status). The published state is unchanged from the third revision except that the KOS type is now emitted as `bartoc:kos-type` on every scheme.

What this review found is below the threshold the validator enforces. In order of importance:

1. **Factual errors in two concepts.** The Material Categories `meteorite` provenance cites Rubin & Grossman as 2014 (the paper is 2010, as the scheme-level source correctly says), and the `rock` provenance has its source name pasted twice. The Hazard Types SSSOM sheet still carries the carcinogen definition as the object definition of `radioactive`.
2. **Meta sheets are stale in every workbook.** Created or Modified dates disagree with the Concept Scheme sheet in eight of nine workbooks; the Material Categories Meta title is misspelled; the Type Status Meta note says agents still need `map` rows, which they have.
3. **Namespaces sheets have drifted.** Six workbooks do not declare their own `concept namespace` prefix; two carry the retired `vocab.geospecimens.org` host; seven have a duplicate `reg` row and three namespace IRIs without a terminating `#`. The converter does not depend on these rows, so the output is unaffected.
4. **Scheme-level notes without terminal punctuation** in six workbooks, and seven of eight Part Proportions usage notes. The sentence rule applies only to definitions, so the validator does not catch these.
5. **Convention differences between workbooks**: Luster removed its deprecated concepts from the top concepts, Type Status keeps 44 non-current concepts as top concepts; Luster records `modified` only on its two deprecated concepts while the other workbooks that have the column fill it on every row; the `unapproved` notation in Name Types does not follow the lower-camel-case slug convention.
6. **Open questions carried forward** unchanged from the third revision (section 5).

## 1. Resolved since the third revision

- **KOS type.** The `nkostype:` row was deleted from eight workbooks and the Type Status `dcterms:type` row became `bartoc:kos-type`. Every workbook now records the KOS type once, under `bartoc:kos-type`, with the value `http://w3id.org/nkos/nkostype#terminology, http://www.w3.org/2004/02/skos/core#ConceptScheme`. The converter emits `bartoc:kos-type <http://w3id.org/nkos/nkostype#terminology>` (the `skos:ConceptScheme` value is the `rdf:type` and is dropped) and rejects the retired keys. No scheme carries `dcterms:type`.
- **Hazard Types SSSOM `comment` column.** The `comment` cells are now empty; the misplaced carcinogen text is in `object_definition` instead (section 3.5).
- **Part Proportions usage notes.** `present` now ends with a period. The other seven do not (section 3.8).

## 2. Scheme-level findings

### 2.1 Meta sheet

The Meta sheet is informational (the converter does not read it), but it is the first thing an author sees and it is wrong in eight of nine workbooks.

| Workbook | Meta Created | Scheme created | Meta Modified | Scheme modified | Other |
|---|---|---|---|---|---|
| AggregateForm | 2026-10-01 | 2026-05-06 | 2026-12-07 | 2026-12-07 | |
| Assertion Types | 2026-08-14 | 2026-09-11 | 2026-08-14 | 2026-12-07 | Meta Created precedes the scheme's `dcterms:created`; one of the two is wrong |
| Material Categories | 2026-04-09 | 2026-04-09 | 2026-05-04 | 2026-12-07 | Title cell reads "Geological Specimen Material Categorys" |
| Name Types | 2026-04-18 | 2026-04-17 | 2026-12-07 | 2026-12-07 | |
| Hazard Types | 2026-04-09 | 2026-04-09 | 2026-12-07 | 2026-12-07 | |
| KOS Meta | 2026-09-11 | 2026-09-11 | 2026-09-11 | 2026-12-07 | |
| Luster | 2026-04-29 | 2026-04-28 | 2026-12-07 | 2026-12-07 | |
| Part Proportions | 2026-04-18 | 2026-04-17 | 2026-12-07 | 2026-12-07 | |
| Type Status | 2026-10-28 | 2026-10-28 | 2026-10-28 | 2026-12-07 | Note still says "Agents for this scheme still need rows in Agents.xlsx 'map'"; the rows exist. Also "Source workbook in sources/drafts until reviewed" |

The `Status` row is `Complete` in four workbooks, `Accepted` in Luster and absent in four. The `Submitted` row is empty in Material Categories, Luster and Type Status. Decide whether the Meta sheet is to be maintained; if it is, align it with the Concept Scheme sheet and pick one vocabulary for `Status`. If it is not, say so in the template so the stale values stop misleading.

### 2.2 Namespaces sheet

The converter reads this sheet for workbook-specific prefixes but emits only the prefixes a TTL actually uses, so none of the following reaches the output. They are maintenance debt.

| Finding | Workbooks |
|---|---|
| `concept namespace` prefix declared in the Concept Scheme sheet but absent from the Namespaces sheet (`afs`, `gsmts`, `gsnts`, `hztyps`, `kosmeta`, `lutrs`, `cpps`) | AggregateForm (also `scheme namespace` `afs`), Material Categories, Name Types, Hazard Types, KOS Meta (both), Luster, Part Proportions |
| Retired host `vocab.geospecimens.org` | KOS Meta (`gsmt`, also `https`), Part Proportions (`cpp`, and `http`; it is the scheme's own prefix and disagrees with the scheme IRI) |
| Leftover `gsmt` row pointing at `geological-specimen-material-type`, unrelated to the workbook | AggregateForm, KOS Meta |
| Duplicate `reg` row | all except Hazard Types and Part Proportions |
| `owl`, `skos`, `vann` namespaces without the terminating `#` or `/` | all except Hazard Types and Part Proportions (Part Proportions has them right) |
| `nkostype` prefix row retained | all nine. Still correct: the `bartoc:kos-type` values come from that namespace. A `bartoc` row is not needed because the converter declares the prefix itself |

### 2.3 Scheme text

Validation requires complete sentences for definitions only. These scheme notes are fragments or lack terminal punctuation:

- **AggregateForm.** `skos:scopeNote` has a trailing space. `vann:usageNote` begins "Term from this vocabulary should be applied" (should be "Terms") and has no final period. `dcterms:provenance` is one sentence that ends in a quoted citation with the closing quote after the period, and reads awkwardly: "Most values represent aggregations of multiple resources except for values with the specific source '…'". Consider "Definitions were compiled from several sources; concepts with a `dcterms:provenance` are taken from Chesterman (1978)."
- **Assertion Types.** `vann:usageNote` and `skos:historyNote` lack a final period. The history note writes the review date as "08/2026"; the project convention is ISO (`2026-08`). `dcterms:provenance` is six sentences that repeat most of `dcterms:description` and `skos:note` (DwC-DP, Material Assertion table, MeasurementOrFact). The validator checks only exact repeats, so this passes, but one statement of the Darwin Core context would do.
- **Material Categories.** `vann:usageNote` has a trailing space.
- **Name Types.** `skos:scopeNote`, `vann:usageNote` and `dcterms:provenance` lack a final period.
- **Hazard Types.** `skos:scopeNote` says "Although published by the Mineralogy Extension Task Group". Since the third revision the publisher is geospecimens.org and the Task Group is the creator; reword to "Although created by".
- **KOS Meta.** `dcterms:description`, `skos:scopeNote` and `vann:usageNote` all lack a final period. `vann:usageNote` writes "skos and dcterms" in lower case where the description uses "SKOS and Dublin Core Terms".
- **Change notes.** No scheme's `skos:changeNote` mentions today's change of the KOS-type predicate from `dcterms:type` to `bartoc:kos-type`. Every scheme is `accepted` and already carries `dcterms:modified` / `dcat:version` 2026-12-07, so no version bump is due, but a sentence in each change note would record why the published RDF changed.

### 2.4 Attribution (unchanged)

The `map` sheet is consistent: geospecimens.org is publisher of all nine; the Task Group is author, editor and custodian of seven; Ben Norton is author and custodian of KOS Meta and Type Status and point of contact for Type Status. Two things to note:

- KOS Meta has no editor or point of contact, the only scheme without either.
- The literal `dcterms:creator` fallback in the workbooks is "TDWG Mineralogy Extension Task Group"; the registry agent's name is "Mineralogy Extension Task Group". The converter uses the agent IRI, so the literal is never emitted, but the two should agree in case the fallback is ever used.

## 3. Concept-level findings

### 3.1 AggregateForm (26 concepts, all accepted)

- Clean. All definitions are complete sentences; labels follow the "Acicular, Parallel" convention; `modified` is filled on every row.
- Deferred: German labels on 14 of 26 concepts; "Wirfaserig" (`fibrous-random`) should be "wirrfaserig".
- Open: `fibrous-parallel` says "as often exhibited by asbestos in veins"; the original said "asbestos clefts". Confirm the intended sense.

### 3.2 Geological Material Assertion Types (17 concepts, all accepted)

Examples (`skos:example`) are the weak point:

- `aggregate-form`: "oolithic" should be "oolitic", the spelling used by the Aggregate Form vocabulary this field is meant to draw on.
- `inclusions`: "blue quarz" should be "blue quartz".
- `cleavage`: "Extraordinary well developed rectangular cleavage" should be "Extraordinarily well-developed".
- `color`: "Blue | green | red | iridescent" mixes capitalised and lower-case items; `luster` and `exsolution-texture` capitalise every item, `associated-minerals` and `crystal-habit` none.
- `exsolution-texture` is the only example list ending in a period.
- `twinning-law`: "Dauphine" should be "Dauphiné" (twice).
- The numeric examples 30, 10, 5 and 2 are emitted as `@en` literals (unchanged from the third revision).

Also unchanged: the three `measured-*` usage notes are identical and could move to the scheme. The `measured-*` definitions ("Measured width of specimen reported numerically in millimeters.") lack an article but are accepted as sentences by the validator.

### 3.3 Geological Specimen Material Category (16 concepts: 12 accepted, 2 deprecated, 2 superseded)

- **`meteorite` provenance is wrong.** "Rubin AE, Grossman JN (2014) Meteorite and meteoroid: a new comprehensive definition. Meteorit Planet Sci 45:114–122". The paper is 2010 (volume 45 is the 2010 volume), as the scheme-level `prov:wasDerivedFrom` correctly states.
- **`rock` provenance is doubled.** "Geoscience Ontology, Rock TypesGeoscience Ontology, Rock Types (https://w3id.org/gso/1.0/rockmaterial/ontology)".
- `rock` definition: "or of solid organic material" and "organic material such a coal" (should be "such as"). The definition is three sentences, the last two beginning "Includes" and "Excludes", which the sentence rule accepts.
- `rock-core` `skos:changeNote` has a double space ("scope  of") and no final period.
- `interstellar-material` `skos:historyNote` is a fragment: "Term superseded sample return".
- `synthetic-mineral` definition: "intended to representative of natural occurring" should be "intended to be representative of naturally occurring". The concept is deprecated, but the text is still published.
- `geological-material` definition is two independent clauses joined by a comma ("…some geologic process, includes synthetic material…"). The `skos:editorialNote` on the same concept ("Can include minor parts that are not of geologic origin…") is scope information, not an editorial remark; `skos:scopeNote` fits better, and the column exists in this workbook.
- `fossil` has no provenance although its definition is the Glossary of Geology wording quoted elsewhere in the workbook.
- The `Change Log` sheet (dated 2026-07-01, three items) duplicates what the concept change notes now say and is not read by the pipeline. Either delete it or keep it current; it does not record the 2026-12-07 changes.
- `isMaterialAggregate` is filled on all 12 current concepts and on `interstellar-material`, but not on `rock-core`, `synthetic-mineral` or `sample-return`. Harmless, but if the property is meant for every concept the three gaps should be filled or the one superseded value removed.

### 3.4 Geological Specimen Name Type (19 concepts: 15 accepted, 3 superseded, 1 deprecated)

- `unapproved` has `skos:notation` `unapprovedName`; the convention adopted on 2026-12-07 (Assertion Types revision list, item 3.1.5) is the lower-camel-case slug, which would be `unapproved`. Either rename the notation or rename the concept slug. Since the IRI is published, change the notation.
- `alternate-name` `dcterms:provenance` is a bare IRI reference without a final period: "Adopted from https://…/hasCommonName".
- `authoritative-name` `skos:changeNote` ("Changed from Formal Name to Authoritative Name…") carries no date, unlike every other change note in the workbook.
- `group` `skos:historyNote` ("Initially organized under Authoritative Name; moved under Classification.") carries no date.
- Otherwise clean. The restored superseded concepts, the deprecated original top concept and the rewritten description are as described in the third revision. The concept-level `modified` dates on the restored concepts remain the restore date.

### 3.5 Hazard Types (6 concepts, all accepted)

- **SSSOM `object_definition` of `radioactive` is the carcinogen definition.** "Any chemical, biological or physical agents that increase the risk of neoplasms in humans or animals. Carcinog…" is NCIt's definition of *Carcinogen*, not of *Radioactive* (NCIT_C347). The `comment` column noted in the third revision is now empty; the error moved columns. `object_definition` is not an SSSOM column and is ignored by `build_sssom_ttl.py`, so nothing is published, but the row is wrong.
- `corrosive` provenance ("Definition is based on the US Code of Federal Regulations. Occupational Health and Safety Standards.") omits the section number that `explosive` gives ("Section 1910."), and the two are worded differently ("Definition based on" / "Definition is based on").
- `flammable` has no provenance although its SSSOM row maps it exactly to `sample-condition/flammable`, whose definition it quotes almost verbatim. Add a provenance in the "Definition adopted from" form used by the other three.
- `explosive` and `corrosive` have no mapping; both have obvious targets in the same `sample-condition` vocabulary, which is already a derivation source.
- Open: `vann:usageNote` still says "the proposed Darwin Core term hazardType" (section 5).

### 3.6 Knowledge Organization System Resources Metadata Vocabulary (1 concept, accepted)

- The single concept `is-material-aggregate` is well formed. Its usage note is the only text in any workbook that uses an em dash ("compositional aggregation only — it does not identify"); the house style elsewhere is a semicolon or a new sentence.
- The workbook has no `modified` column, so `is-material-aggregate` carries no concept-level date.

### 3.7 Luster (12 concepts: 10 accepted, 2 deprecated)

- `modified` is filled only on the two deprecated concepts (2026-12-07) and empty on the ten current ones. Every other workbook with a `modified` column fills it on every row. Either fill the ten or treat the column as "last substantive change", in which case the convention should be written down.
- `waxy`, `dull`, `submetallic`, `silky` and `resinous` have no provenance while the other five cite Wenk & Bulakh (2016). If the five are the author's own wording that is fine, but the scheme provenance says the vocabulary was "compiled by members of the Task Group", so a reader cannot tell.
- Open: `vann:usageNote` still says "the proposed Darwin Core term luster" (section 5).
- The `Claude Log` sheet (three rows recording an earlier assisted edit) is not read by the pipeline and is the only such sheet in the set; delete it or move its content to the change note.

### 3.8 Specimen Part Proportion (8 concepts, all accepted)

- Seven of the eight `vann:usageNote` values lack a final period (`all`, `major`, `minor`, `rare`, `trace`, `variable`, `absent`); `present` has one. Three are fragments ("Component material is readily observable but not abundant").
- `cpp` in the Namespaces sheet is `http://vocab.geospecimens.org/def/specimen-part-proportion`, the old host and scheme; the concept IRIs use `https://kos.geospecimens.org/…` and are unaffected.
- The bounds rule is stated consistently in the scheme note and the four definitions (upper bound inclusive, lower bound exclusive). The question from the third revision, whether that is the intended reading, stands.

### 3.9 Type Status (75 concepts: 24 accepted, 9 superseded, 32 deprecated, 10 invalid)

Work in progress by decision; the editorial-note question is parked. Findings that do not depend on that decision:

- **Validator warning.** `plesiotype` (superseded) is replaced by `hypotype`, which is itself deprecated. The replacement should be a current concept, or `plesiotype` should be deprecated rather than superseded.
- **44 non-current concepts are top concepts.** Every superseded, deprecated and invalid concept except the `ex-*` and `plasto*` narrower concepts carries `skos:topConceptOf`, so the published scheme lists 62 top concepts of which only 18 are current. Luster was changed on 2026-12-07 to remove its deprecated concepts from the top concepts; Type Status was not. Adopt one convention. (The validator forbids a top concept having a broader, not a non-current top concept.)
- **"Petersen n.d.."** appears in 29 provenance cells (the abbreviation's period followed by the sentence period). Also "IAPT n.d.." in eight. Write "Petersen (n.d.)." or drop the second period.
- `locotype`, `neoparatype`, `sortotype`, `sustaining-specimen` and `standard-specimen` have definitions of the form "Synonym of X." or "Former synonym of Neotype.", which are cross-references, not definitions. The sentence rule accepts them. Consider the form used by `representative-specimen` ("Former synonym of Neotype; also …") or copying the target's definition.
- `type-genus` and `type-species` have identical usage notes ("Valid; applies to a genus-group or family-group name rather than to a specimen."); the note is precise for neither (type genus applies to family-group names, type species to genus-group names).
- The seven `plasto*` scope notes and six `ex-*` scope notes are identical boilerplate; the validator checks repeated text across scheme properties only.
- `skos:scopeNote@en` is the only language-tagged column header in the nine workbooks; the others use bare `skos:scopeNote`. Both work; one style should be chosen for the template.
- `agrotype` `skos:altLabel` "Conculta" and `notatype` `skos:altLabel` "Not a type" are fine; no alternate label in this workbook collides with another concept's preferred label.

## 4. Cross-vocabulary consistency

| Convention | State |
|---|---|
| `skos:notation` = lower-camel-case slug | All concepts except Name Types `unapproved` (`unapprovedName`) |
| Concept-level `modified` column | Present and full in AggregateForm, Assertion Types, Name Types, Hazard Types, Part Proportions; present but empty on current concepts in Luster; absent in Material Categories, KOS Meta, Type Status |
| Non-current concepts as top concepts | Removed in Luster; retained in Type Status (44); Material Categories and Name Types have none because their non-current concepts have a broader or were never top concepts |
| `skos:scopeNote` column | Bare header in Material Categories, Name Types; `@en`-tagged header in Type Status; absent elsewhere |
| Terminal punctuation on scheme notes | Complete in Material Categories, Hazard Types, Luster, Part Proportions, Type Status; missing on one or more notes in AggregateForm, Assertion Types, Name Types, KOS Meta |
| Provenance phrasing | "Definition adopted from … (IRI)." in Hazard Types and Assertion Types; bare citations in AggregateForm and Luster; "Definition derived from …" / "Definition is adopted from …" / "Term based on …" / "Term defined by …" in Material Categories |
| Extra sheets not read by the pipeline | `Change Log` (Material Categories), `Claude Log` (Luster) |

## 5. Open questions carried forward

Unchanged from the third revision; none has been decided:

1. Whether `luster` and `hazardType` are still "proposed" Darwin Core terms. The Assertion Types provenance says the Task Group's terms were deferred from the August 2026 review, which suggests the two usage notes should no longer say "proposed".
2. Whether Ben Norton should hold any role (editor, custodian, point of contact) on the seven Task Group vocabularies now that he is not their publisher.
3. Whether the meteorite classification should use the registry agent IRI `https://kos.geospecimens.org/org/geospecimens` instead of minting `{base_iri}/agent/geospecimens`.
4. Whether the Part Proportions bounds (upper inclusive, lower exclusive) are the intended reading.
5. The `fibrous-parallel` "veins" wording.
6. Type Status editorial notes and the AggregateForm German labels (parked).

## 6. Resolution (applied 2026-12-07, after this review)

Every finding in sections 1 to 4 that did not need a decision from the author was fixed in the workbooks the same day, the pipeline was rerun and the publisher rebuilt. Pre-change copies of the nine workbooks are in the session scratchpad (`backup-rev4/`).

**Factual errors.** `meteorite` provenance now cites Rubin & Grossman (2010); `rock` provenance names its source once; `fossil` gained a provenance (Glossary of Geology, 5th ed.). The Hazard Types `radioactive` mapping was wrong at the root, not only in the definition cell: NCIt C347 is *Carcinogen*. NCIt has no concept matching the vocabulary's definition; the row now maps `radioactive` as a `skos:closeMatch` to NCIt *Radioactivity* (C17054), with the NCIt definition and a comment explaining why the match is close, in both the Mappings and SSSOM sheets. The concept's provenance no longer claims an NCIt definition. An SSSOM row for `explosive` (ChEBI 63490) was added to match the Mappings sheet.

**Meta sheets.** Created and Modified now equal the Concept Scheme sheet's dates in all nine workbooks; `Status` is `Accepted` everywhere (added where missing); the Material Categories title is spelled correctly; the Type Status note no longer says agents need `map` rows. `Submitted` was left as it was where empty, since the date is not known.

**Namespaces sheets.** Each workbook now declares its own scheme and concept prefixes; the retired `vocab.geospecimens.org` rows were corrected (`cpp`) or removed (`gsmt` in AggregateForm and KOS Meta); duplicate `reg` rows were removed; `owl`, `skos` and `vann` end in `#` or `/`.

**Scheme text.** Terminal punctuation added where missing; AggregateForm usage note ("Terms") and provenance rewritten; Assertion Types history note dated "August 2026"; Hazard Types scope note says "created by"; KOS Meta usage note capitalises SKOS and Dublin Core Terms. The literal `dcterms:creator` fallback is now "Mineralogy Extension Task Group", matching the agent registry. Every scheme's `skos:changeNote` records the `bartoc:kos-type` change and the corrections made.

**Concepts.** Assertion Types examples corrected (oolitic, quartz, Extraordinarily well-developed, Dauphiné, consistent case and no trailing period). Material Categories: `rock` "such as coal", `rock-core` note, `interstellar-material` history note, `synthetic-mineral` grammar, `geological-material` definition punctuation and its scope statement moved to `skos:scopeNote`. Name Types: `unapproved` notation is `unapproved`; `alternate-name` provenance and `authoritative-name` change note completed. KOS Meta: em dash replaced. Part Proportions: all eight usage notes are complete sentences. Type Status: "n.d.." fixed on 32 rows; `plesiotype` is now deprecated with no replacement (its replacement was itself deprecated), which clears the validator warning; `type-genus` and `type-species` usage notes are specific; the `skos:scopeNote@en` header is bare `skos:scopeNote`; the 44 non-current concepts are no longer top concepts, so the scheme has 18 top concepts, following the Luster convention.

**Left as is, with the convention recorded here.** Luster's `modified` column: the ten current concepts have not changed since creation, so the column is empty for them; the other workbooks' 2026-12-07 values record a real status change on that date. The convention is therefore "`modified` is the date of the last change to the concept after creation; empty if none". The Assertion Types numeric examples, the identical `measured-*` usage notes, the `Change Log` and `Claude Log` sheets, the `isMaterialAggregate` gaps on three non-current concepts, the Type Status "Synonym of" definitions and the Luster provenance gaps are unchanged; they are not errors.

**Verification after the fixes.** `xlsx-to-ttl.py`: all checks passed. `build_mappings_ttl.py` and `build_sssom_ttl.py`: rebuilt (Hazard SSSOM now 5 mappings). `validate-ttl.py`: 10/10 passed, no warnings. Publisher: index rebuilt, `verify-static` PASS 14534 / FAIL 0, 112 tests passed.

## 7. Recommended sequence

Items 1 to 6 of the original sequence were carried out (section 6). What remains:

1. Decide the open questions in section 5.
2. Decide whether to keep the `Change Log` (Material Categories) and `Claude Log` (Luster) sheets.
3. Decide whether the `modified` convention recorded in section 6 should be written into the template and the validator.
4. After each batch: `xlsx-to-ttl.py`, `build_sssom_ttl.py`, `validate-ttl.py`, `sync_to_publisher.py --only vocabs`, then `npm run index` and `node scripts/verify-static.js` in the publisher. Text-only changes to an `accepted` scheme should bump `dcterms:modified` and `dcat:version` and be noted in the change note.

## Appendix: validation state at the time of review

| Workbook | Concepts | Statuses | xlsx-to-ttl | validate-ttl |
|---|---|---|---|---|
| AggregateForm | 26 | 26 accepted | pass | pass |
| GeologicalMaterialAssertionTypes | 17 | 17 accepted | pass | pass |
| GeologicalSpecimenMaterialCategories | 16 | 12 accepted, 2 deprecated, 2 superseded | pass | pass |
| GeologicalSpecimenNameTypes | 19 | 15 accepted, 3 superseded, 1 deprecated | pass | pass |
| HazardTypes | 6 | 6 accepted | pass | pass |
| KOSMetadataVocabulary | 1 | 1 accepted | pass | pass |
| Luster | 12 | 10 accepted, 2 deprecated | pass | pass |
| SpecimenPartProportions | 8 | 8 accepted | pass | pass |
| TypeStatusTerms | 75 | 24 accepted, 9 superseded, 32 deprecated, 10 invalid | pass | pass, 1 warning (plesiotype) |

Reports: `docs/validation_results/xlsx-to-ttl-2026-12-07-171551.md`, `build_sssom_ttl-2026-12-07-171557.md`, `validate-ttl-2026-12-07-171558.md`. Publisher: index rebuilt, `verify-static` FAIL 0, 112 tests passed.
