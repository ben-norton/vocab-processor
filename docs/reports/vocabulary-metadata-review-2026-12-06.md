# Vocabulary Metadata Review

**Date:** 2026-12-06
**Scope:** Concept Scheme and Concepts tabs of every vocabulary workbook in `sources/xlsx/` (nine workbooks; `Agents.xlsx` excluded)
**Reference:** `sources/templates/VocabularyAnnotations.xlsx`
**Purpose:** Pre-publication readiness check before changing registry status to `accepted`

## Summary

All nine workbooks were reviewed for three things: whether every metadata key used is defined in the annotations file, whether the converter (`src/xlsx-to-ttl.py`) actually emits it, and whether the value entered matches the semantics of the property. Scope notes and usage notes are semantically correct throughout. The main problems are elsewhere:

1. **Eight concept-level columns are silently dropped by the converter.** Most seriously, `isReplacedBy` never reaches the TTL, so superseded concepts are published without a replacement pointer. Nineteen concept scope notes in the Name Types workbook are also lost because the column header lacks an `@en` tag.
2. **Several structural errors exist in the workbooks**: a duplicate concept in Luster, two Luster concepts that violate the scheme's own scope, a missing concept referenced by `hasTopConcept` in Hazard Types, stale `hasTopConcept` lists, copy-pasted provenance and citation text in the wrong workbook, and missing notations in Specimen Part Proportions.
3. **Property misuse is concentrated in three places**: `skos:editorialNote` holding usage notes (Part Proportions) and user-facing validity statements (Type Status), `skos:historyNote` holding provenance (Luster, Material Categories, Part Proportions), and `dcterms:provenance` holding bibliographic sources at concept level (all workbooks).
4. **The annotations file itself has gaps**: five concept-level properties the workbooks use are not defined, several structural keys are defined nowhere, and the file contains a handful of errors (wrong prefixes, a typo in `skos:narrower`, swapped columns, and an incorrect scope note on the `Accepted` status).

Nothing was changed during this review.

## 1. Metadata key coverage

### 1.1 Concept Scheme keys

| Key as used in workbooks | Defined in annotations (ConceptScheme tab) | Emitted by converter | Notes |
|---|---|---|---|
| `vocabularyIRI` | No | Yes | Structural key. Annotations define `dcterms:identifier` instead. |
| `dcterms:title` | Yes | Yes | |
| `dcterms:description` | Yes | Yes | |
| `skos:prefLabel` | Yes | Yes | Dropped from the template but still present in six workbooks. |
| `skos:definition` | **No** | Yes | Dropped from the template but still present in five workbooks. Luster's value defines the mineral property, not the scheme. |
| `dcterms:publisher` / `creator` / `contributor` | Yes | Yes (replaced by Agents.xlsx IRIs) | See section 2.4 on the publisher discrepancy. |
| `dcterms:provenance` | Yes | Yes | |
| `dcterms:created` / `modified` | Yes | Yes | Formats inconsistent (see 3.1). |
| `dcat:version` | Yes | Yes | AggregateForm stores an Excel datetime, not text. |
| `skos:scopeNote` | Yes | Yes | |
| `vann:usageNote` | Yes | Yes | |
| `skos:historyNote` | Yes | Yes | |
| `skos:note` | Yes | Yes | |
| `dcat:keyword` / `keywords` | Yes | Yes | |
| `schema:citation` | Yes (as `sdo:citation`) | Yes | Prefix differs from annotations; same IRI. |
| `prov:wasDerivedFrom` / `derivedFrom` | Yes | Yes | |
| `reg:derivationMode` / `regstatus:derivationMode` | Yes (as `regstatus:`) | Yes | Two prefixes in use across workbooks. `regstatus:` is not a real namespace. |
| `reg:status` | Yes | Yes | |
| `schema:license` | Yes (as `sdo:license`) | Yes | Annotations give the `dcterms:license` IRI for an `sdo:` term. |
| `rdf:type` / `rdfType` | **No** | No | Always emitted as `skos:ConceptScheme` regardless. |
| `skos:hasTopConcept` | Yes | Yes (reconciled from concepts) | |
| `scheme namespace` / `concept namespace` | **No** | **No** | Not read by the converter at all. |
| `bartoc:kos-type` | **No** | **No** | `bartoc` prefix is not in the annotations Namespaces tab. |
| `nkostype:` | **No** | **No** | A bare prefix with no local name. Annotations define KOS Type as `dcterms:type`. |

The KOS type is recorded in all nine workbooks under two undefined keys and published in none of them.

### 1.2 Concept columns

| Column as used | Defined in annotations (Concept tab) | Emitted by converter | Workbooks affected by loss |
|---|---|---|---|
| `conceptIRI` | No (structural) | Yes | |
| `skos:prefLabel`, `skos:altLabel`, `skos:broader`, `skos:definition`, `skos:notation`, `skos:topConceptOf`, `reg:status` | Yes | Yes | |
| `skos:historyNote`, `skos:editorialNote`, `skos:changeNote` | Yes | Yes | |
| `dcterms:provenance` | Yes | Yes | |
| `skos:inScheme` | **No** | Yes | Required by the validator; should be defined. |
| `vann:usageNote` | **No** | Yes | Defined for ConceptScheme only. |
| `skos:scopeNote@en` | **No** | Yes | TypeStatusTerms |
| `skos:scopeNote` (bare) | **No** | **No** | GeologicalSpecimenNameTypes: all 19 concept scope notes lost |
| `isReplacedBy` / `dcterms:isReplacedBy` | **No** (ConceptScheme only) | **No** | GeologicalSpecimenMaterialCategories (1), GeologicalSpecimenNameTypes (3), TypeStatusTerms (9) |
| `skos:example` | **No** | **No** | GeologicalMaterialAssertionTypes: examples for all 17 concepts lost |
| `skos:hiddenLabel` | Yes | **No** | GeologicalMaterialAssertionTypes |
| `modified` | Yes (`dcterms:modified`) | **No** | GeologicalMaterialAssertionTypes, GeologicalSpecimenNameTypes, Luster |
| `rdfs:isDefinedBy` | Yes (as `rdf:isDefinedBy`, wrong prefix) | **No** | TypeStatusTerms |
| `isMaterialAggregate` | **No** | **No** | GeologicalSpecimenMaterialCategories: all 14 values lost. Defined as a concept in the KOS Meta vocabulary but not in the annotations file. |
| `rdf:type` | **No** | **No** | Always emitted as `skos:Concept`. GeologicalMaterialAssertionTypes declares `rdf:Property`. |
| `skos:prefLabel@de` | Yes (lang variant) | Yes | AggregateForm |

Loss was confirmed by inspecting the generated files in `data/vocabs/`. The Type Status scheme-level usage note states that "Superseded concepts carry dcterms:isReplacedBy", but the generated TTL contains no such triples.

## 2. Blocking issues by workbook

### 2.1 Structural errors

| Workbook | Issue |
|---|---|
| Luster | Concept `waxy` appears twice as an identical row and twice in `hasTopConcept`. |
| Luster | `smoky` and `translucent` are not lusters. Smoky is a colour variety; translucent is diaphaneity. The scheme's own scope note excludes "color, streak, transparency, or diaphaneity". |
| HazardTypes | `hasTopConcept` lists `asbestos-bearing`, which has no concept row. |
| GeologicalSpecimenNameTypes | `hasTopConcept` lists `formal-name`, `alternate-name`, `cataloged-name`. The only concept marked `topConceptOf` is `geological-material-name`. The converter reconciles this, but the workbook is wrong. |
| GeologicalSpecimenNameTypes | `geological-material-name` has an empty `rdf:type` cell. |
| SpecimenPartProportions | No concept has a `skos:notation`. Every other vocabulary has one. |
| GeologicalMaterialAssertionTypes | `dcterms:provenance` is copied from the Name Types workbook ("standardized categories for Specimen Part Names"). Wrong vocabulary. |
| AggregateForm | `schema:citation` is "Geological Material Sample Type Vocabulary", copied from Material Categories. |
| HazardTypes | `explosive` definition has leading and trailing spaces. |

### 2.2 Semantic errors in hierarchy or supersession

| Workbook | Issue |
|---|---|
| GeologicalSpecimenMaterialCategories | `sample-return` is superseded by `interstellar-material`, but they are different concepts. Interstellar material explicitly excludes material from large rocky bodies, which is exactly what Apollo, Hayabusa and OSIRIS-REx sample returns are. The supersession loses a concept that collections need. |
| GeologicalSpecimenMaterialCategories | `gemstone` has broader `mineral`, but its own definition says "any mineral or naturally occurring substance". Amber, pearl and lapis lazuli are not minerals. |
| GeologicalSpecimenMaterialCategories | `geological-material` altLabels include "Geological Specimen Type" and "Material Entity Type", which are property names, not alternative labels for the concept. |
| AggregateForm | `foliated-lamellar` has broader `fibrous`. Sheets of mica are not a fibrous form. It also near-duplicates `micaceous` ("thin layers or leaves" vs "thin, flat, easily separated sheets"). |
| AggregateForm | `banded` is defined as "parallel oriented fibres resulting from distinct periods of crystallization". Banding is not inherently fibrous. |
| GeologicalMaterialAssertionTypes | `maximum-axial-dimension` has notation and hidden label `maxCrystalDimensionInMillimeters`; `luminescence-description` has notation `luminescence`. Slug, label and notation disagree. |
| GeologicalSpecimenNameTypes | Scope notes of `authoritative-name` and `alternate-name` refer to "Object Name", and the `unapproved` usage note says to "re-type the name as IMA Approved Name". Both targets are superseded. |
| GeologicalSpecimenNameTypes | `object-name` is superseded by `verbatim-name`, but their definitions differ (curatorial display name vs. uninterpreted transcription). The chain cataloged-name → object-name → verbatim-name, with cataloged-name then re-added, needs a clear statement of which concept replaces which. |
| HazardTypes | `carcinogen` is defined as "a role played by a chemical compound", which is CHEBI's framing and reads oddly as a hazard type for specimens. |

### 2.3 Scheme status vs concept status

| Workbook | Scheme status | Concept statuses |
|---|---|---|
| AggregateForm | experimental | submitted |
| GeologicalMaterialAssertionTypes | submitted | submitted |
| GeologicalSpecimenMaterialCategories | accepted | accepted, deprecated, superseded |
| GeologicalSpecimenNameTypes | experimental | submitted, superseded |
| HazardTypes | experimental | experimental |
| KOSMetadataVocabulary | submitted | accepted |
| Luster | experimental | experimental |
| SpecimenPartProportions | experimental | submitted |
| TypeStatusTerms | experimental | experimental, superseded, deprecated, invalid |

KOS Meta has a `submitted` scheme with an `accepted` concept. Material Categories depends on it (via `isMaterialAggregate`), so KOS Meta should be accepted alongside it.

### 2.4 Publisher and creator discrepancy

Eight workbooks name "TDWG Mineralogy Extension Task Group" as publisher, creator and contributor. The converter replaces these literals with agents from the `map` sheet of `Agents.xlsx`, which assigns `publisher` and `author` to Ben Norton and only `editor` and `custodian` to the Task Group (`minext`). The published TTL therefore attributes publication to Ben Norton, contradicting the workbook. One of the two sources must change. All nine schemes are present in the Agents map.

## 3. Value vs property review

### 3.1 Scheme level

**skos:scopeNote.** All nine values are genuine scope statements. Typos: "catagorization" (Material Categories), "discrenable" (Part Proportions), "described, measureable" (Assertion Types), "specimens across that belong" (Hazard Types). Luster's scope note also contains a usage sentence ("intended to be used in conjunction with the proposed Darwin Core term 'luster'") that duplicates the usage note.

**vann:usageNote.** All values are genuine usage guidance. Hazard Types and Luster both read "in conjuncture with the proposed darwin core term". Fix "conjunction" and "Darwin Core", and confirm whether `hazardType` and `luster` are still "proposed" after the August 2026 Darwin Core public review. Type Status's usage note hardcodes "Use concepts with registry status experimental as type status values" and must be rewritten when the status changes.

**skos:historyNote misused.**

- Luster: a copy of the provenance statement. Not a history note.
- Material Categories: "Change to accepted status on 20260911" (a change note) followed by a copy of the provenance.
- Part Proportions: "Terms and definitions are largely derived from the CGI Vocabulary, Proportion Term (...)". This is derivation and belongs in `prov:wasDerivedFrom`, which is empty.
- Assertion Types and Type Status: acceptable.

**dcterms:provenance.** Assertion Types is wrong (see 2.1). Part Proportions says "Component Specimen" for "Compound Specimen" and "key attribute" for "a key attribute". KOS Meta is empty.

**prov:wasDerivedFrom vs derivationMode.** AggregateForm, Name Types, Luster and Part Proportions declare `subsetting-and-extension` but leave `wasDerivedFrom` empty while their concepts cite Chesterman, FIBO, Mills et al., Neuendorf, Wenk & Bulakh and CGI. Hazard Types lists namespace stubs ending in `_` (`CHEBI_`, `XCO_`) rather than resources, and omits NCIT which its concepts cite. Material Categories contains duplicated text ("Geoscience Ontology, Rock TypesGeoscience Ontology, Rock Types") and "Categorys". The property is an object property; all values are free-text literals.

**schema:citation.** All read "(pending)". Titles disagree with the vocabulary title in three cases: Material Categories ("Geological Material Sample Type Vocabulary"), Name Types ("Geological Material Name Type Vocabulary"), and AggregateForm (copied from Material Categories).

**Vocabulary naming.** Material Categories calls itself "Geological Specimen Material Category" (title), "Geological Sample Material Category" (description), "Geologic Specimen Material Category" (scope note) and "Geological Material Sample Type" (citation).

**Dates.** `created` and `modified` mix `20260506` integers, `2026-09-11` strings and, in AggregateForm, an Excel datetime for `dcat:version`. Name Types' scheme `modified` is 2026-06-18 but every concept was modified 2026-09-30. Assertion Types' description hardcodes "It currently contains 17 concepts", which will go stale.

**Scheme-level skos:prefLabel and skos:definition.** Still present in AggregateForm, Material Categories (prefLabel only), Name Types, Hazard Types, Luster and Part Proportions. In every case except Luster the definition duplicates the description. Remove for consistency with the template and the other three workbooks.

### 3.2 Concept level

**skos:editorialNote misused.**

- Part Proportions: every concept's editorial note is a usage note ("Used for monomineralic specimens", "Value should only be used to document the absence of a component material"). The `vann:usageNote` column is empty.
- Type Status: holds the user-facing "Nomenclatural validity: ..." statement. Editorial notes are for maintainers and publishers commonly hide them. Since the scheme's usage note directs users to it, `skos:note` or `skos:scopeNote` is the right property.
- Material Categories: deprecation rationale on `rock-core` and `synthetic-mineral`. Acceptable, though `skos:changeNote` would be more precise.

**dcterms:provenance used as dcterms:source.** In AggregateForm, Luster, Material Categories, Name Types and Hazard Types, concept-level provenance is a bibliographic citation (Chesterman 1978; Wenk & Bulakh 2016; Neuendorf 2005). The annotations file defines `dcterms:source` for exactly this. Either adopt the convention deliberately or add `source` to the template.

**Assertion Types.** `alteration-description` has two bare URIs in provenance and the provenance sentence ("Definition adopted from...") in the usage note. The `luster` usage note links `http://kos.geospecimens.org/def/luster`; should be `https`. `skos:hiddenLabel` duplicates `skos:notation` on every row.

**Hazard Types.** Provenance notes say "the conceptIRI, prefLabel, and definition are maintained" from NCIT, CHEBI and XCO, but the IRIs are local. Reword as "definition adopted verbatim from". Typos: "he Chemical Entities", "acquistion". `radioactive`: "as it decays" should be "as they decay".

**AggregateForm.** Definitions are mixed fragments and sentences with inconsistent terminal punctuation. "nepherite" should be "nephrite". German label "Wirfaserig" should be "wirrfaserig" (lowercase, and matching "wirrstenglig"). Label style alternates between "Acicular Parallel" and "Fibrous, Parallel".

**Name Types.** Garbled text: "to covers approval", "Term was moved was initially organized under". Changes are recorded redundantly in both `historyNote` and `changeNote`.

**Part Proportions.** "Applicable the presence of" should be "Applicable when the presence of". Boundary values are ambiguous: `major` is "more than 50%" and `minor` is "between 5% and 50%".

**Type Status.** `isMaterialAggregate` column is present but empty; remove it.

## 4. VocabularyAnnotations.xlsx findings

### 4.1 Missing definitions

| Tab | Missing term | Used by |
|---|---|---|
| Concept | `skos:inScheme` | all workbooks (required by validator) |
| Concept | `vann:usageNote` | all workbooks |
| Concept | `skos:scopeNote` | Name Types, Type Status |
| Concept | `skos:example` | Assertion Types |
| Concept | `dcterms:isReplacedBy` | Material Categories, Name Types, Type Status |
| Concept | `dcterms:source` | implied by current provenance usage |
| Concept | `rdf:type` | all workbooks |
| ConceptScheme | `vocabularyIRI` (or map to `dcterms:identifier`) | all workbooks |
| ConceptScheme | `rdf:type` | all workbooks |
| ConceptScheme | `scheme namespace`, `concept namespace` | all workbooks |
| ConceptScheme | KOS type key actually in use (`bartoc:kos-type`) | all workbooks |
| Concept | `isMaterialAggregate` (`kosmeta:isMaterialAggregate`) | Material Categories |
| Namespaces | `bartoc`, `schema` (alias of `sdo`), `kosmeta`, `rdfs`, `isoroles`, `regstatus` or `vocdermods` | |

### 4.2 Errors in the file

| Location | Error | Correction |
|---|---|---|
| Concept tab, Narrower | `skos:Narrrower` | `skos:narrower` |
| Concept tab, Is Defined By | `rdf:isDefinedBy` with a W3C spec URL as term IRI | `rdfs:isDefinedBy`, `http://www.w3.org/2000/01/rdf-schema#isDefinedBy` |
| ConceptScheme tab, contributedBy | label and term columns swapped | label "Contributed By", term `contributedBy` |
| ConceptScheme tab, Contact Point | term is "contact point" | `contactPoint` |
| ConceptScheme tab, License | `sdo:license` with `dcterms:license` IRI | choose one; `https://schema.org/license` if `sdo:` |
| ConceptScheme tab, Derivation Mode | `regstatus:derivationMode` | `regstatus` is not a namespace; use a defined prefix or the full IRI `https://linked.data.gov.au/def/reg-statuses/derivationMode` |
| ConceptScheme tab, Status | term IRI is the bare namespace | `http://purl.org/linked-data/registry#status` |
| ConceptScheme tab, Purpose | term IRI "pending" | resolve or remove |
| ConceptScheme tab, KOS Type and Type | both use term `type` and `dcterms:type` | distinguish or merge |
| Namespaces tab | `reg` listed twice; `skos`, `owl`, `vann` lack trailing `#` or `/`; `vaem` URI points to a fragment | normalise |
| ValueLists tab, Accepted | scope note "Approved for use but not available" | this is the Deprecated wording; should read "Approved for use and available" |
| Several definitions | unbalanced parentheses ("place(s which", "(SVN, GitHub, CodePlex.") | close parentheses |

### 4.3 Fixes applied to VocabularyAnnotations.xlsx (2026-12-06)

The following changes were made to `sources/templates/VocabularyAnnotations.xlsx` after this review. A pre-edit copy was kept outside the repository.

**Namespaces tab.** Trailing `#` or `/` added to `skos`, `owl`, `vann`, `vaem`, `isoprops`, `edam`. Duplicate bare `reg` row removed. `sdo` replaced by `schema` (the prefix the workbooks and converter use). Added `rdfs`, `xsd`, `kosmeta`, `isoroles`, `vocdermods`, `regstatuses`, `sssom`. Mojibake in the Dublin Core description removed.

**ConceptScheme tab.** Added `vocabularyIRI`, `rdf:type`, `scheme namespace`, `concept namespace` (the last two marked informative, not read by the converter), and `skos:definition` marked deprecated at scheme level. `skos:prefLabel` also marked deprecated at scheme level. `contributedBy` label and term unswapped. `contact point` renamed `contactPoint`. `derivationMode` changed to `reg:derivationMode` with its registry IRI, matching converter output. `license` changed to `schema:license` with the schema.org IRI. `status` given its full property IRI. Generic `Type` row removed; `KOS Type` now carries the `dcterms:type` IRI and a usage note pointing at the NKOS values. All `sdo:` prefixes changed to `schema:`. Unbalanced parentheses closed in Code Repository, Spatial Coverage, Title, Version, Superseded By and Slug. Usage notes added to `created`, `modified`, `provenance`, `historyNote`, `wasDerivedFrom`, `hasTopConcept`, `identifier` and `version` stating the expected format and distinguishing provenance, history and derivation.

**Concept tab.** Added `conceptIRI`, `skos:inScheme` (required), `vann:usageNote`, `skos:scopeNote` (with the `@en` header requirement), `skos:example`, `dcterms:isReplacedBy` (required when superseded), `rdf:type`, and `kosmeta:isMaterialAggregate`. `skos:Narrrower` corrected to `skos:narrower`. `rdf:isDefinedBy` corrected to `rdfs:isDefinedBy` with the RDFS IRI. `status` given its full property IRI. Parentheses closed in Alternate Label, Slug and Spatial Coverage. Usage notes added to `editorialNote`, `provenance`, `historyNote`, `hiddenLabel` and `modified`; properties the converter does not yet emit are labelled as such.

**ValueLists tab.** Header `ScopNote` corrected to `ScopeNote`. `Accepted` scope note corrected from the Deprecated wording to "Approved for use and available". `Deprecated` scope note clarified.

**Sheet1 (model mapping).** `regstatus:derivationMode` changed to `reg:derivationMode`; `isMaterialAggregate` qualified as `kosmeta:`; rows added for `skos:example`, `skos:hiddenLabel`, `dcterms:modified` and `dcterms:type`.

Not changed: the `Purpose` row (`tdwgutility:purpose`, IRI "pending") has no published IRI and was left for a decision; `isRequired` and `isUnique` have no namespace and were left as project-local terms.

### 4.4 Converter fixes applied (2026-12-06)

Step 1 of the recommended sequence below was carried out the same day. `src/xlsx-to-ttl.py` now recognises and emits every column listed as dropped in section 1.2: `skos:scopeNote` (bare header as well as `@en`), `skos:example`, `skos:hiddenLabel`, `skos:note`, `skos:narrower`, `skos:related`, `dcterms:source`, `dcterms:isReplacedBy`, `rdfs:isDefinedBy`, concept-level `dcterms:created` and `dcterms:modified`, `kosmeta:is-material-aggregate` (as `xsd:boolean`), and an `rdf:type` cell naming a class other than `skos:Concept`, which is added as a second type. Any Concepts-sheet header the converter still does not understand is now listed in the TTL file's "Data issues / transformation notes" header, so no column can be dropped silently again. A `_pad` guard was added so a predicate longer than the alignment column always keeps a space before its value.

All nine vocabularies were regenerated and pass the eight validation checks. The publisher was updated in step: `scripts/build-vocabs.js` reads the four properties it did not already handle (hidden label, isDefinedBy, concept modified date, isMaterialAggregate), `ConceptDetailView.vue` and `src/config/predicates.js` display them, and the concept shape in `profiles.ttl` (both copies) lists them. The CSV serialisers in `rdf-serializers.js` and `resolver.php` were not extended, since the two must change together and the new fields are not part of the flat concept export today.

## 5. Recommended sequence

1. Fix the converter so the dropped columns in section 1.2 are emitted. This is a code change in `src/xlsx-to-ttl.py` (alias table and concept renderer).
2. Fix the structural and semantic errors in section 2 in the source workbooks.
3. Move misfiled values to the correct properties (section 3).
4. Update `VocabularyAnnotations.xlsx` per section 4 so every key in use is defined.
5. Change status: scheme and all `submitted`/`experimental` concepts to `accepted`; leave `deprecated`, `superseded` and `invalid` unchanged; set `dcterms:modified` and `dcat:version` to the change date; add a `skos:changeNote` recording the change; rewrite the Type Status usage note.
6. Regenerate with `xlsx-to-ttl.py`, run `validate-ttl.py`, and publish.
