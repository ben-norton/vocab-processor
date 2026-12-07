# Vocabulary Metadata Review

**Date:** 2026-12-07 (third revision, after the revisions listed in `docs/revisions/changes_20261207.md`)
**Supersedes:** `vocabulary-metadata-review-2026-12-06.md` and the earlier 2026-12-07 revisions
**Scope:** Concept Scheme and Concepts tabs of every vocabulary workbook in `sources/xlsx/` (nine workbooks; `Agents.xlsx` reviewed for the `agents` and `map` sheets), plus the `meteorite_classification_scheme` sheet of `sources/classification-systems/meteorites/meteorite-classification.xlsx`
**Related:** the annotations template is reviewed separately in `vocabulary-annotations-review-2026-12-07.md`
**Purpose:** Post-acceptance follow-up. Every item of the previous revisions was re-checked against the current workbooks. Items that have been fixed are removed; this document lists only what remains, plus issues introduced or exposed since.

## Summary

Three rounds of changes were applied on 2026-12-07: registry status set to `accepted` everywhere; the structural, scheme-level and attribution findings resolved; and the author's revision list (`changes_20261207.md`) implemented in full. The published state is now: publisher `geospecimens.org` on every vocabulary; creator the Mineralogy Extension Task Group on seven vocabularies and Ben Norton on KOS Meta and Type Status; no contributor; every previously published concept IRI resolves; every scheme carries ISO dates, a KOS type, derivation sources and a dated change note. All ten TTL files pass validation, the publisher index rebuilds without warnings, `verify-static` reports no failures and the 112 publisher tests pass.

What remains is short:

1. **Deferred by decision.** Type Status is a work in progress and its editorial-note question is parked. The AggregateForm German labels are parked.
2. **Open questions.** Whether `luster` and `hazardType` are still "proposed" Darwin Core terms; whether Ben Norton should hold any role on the seven Task Group vocabularies now that he is no longer their publisher; and whether the registry's `geospecimens.org` agent IRI should be the one the meteorite builder mints.
3. **Small text items** found during the re-review (section 3).

## 1. Structural issues

Nothing blocking remains. For the record:

- GeologicalSpecimenNameTypes: all four concept IRIs that had been deleted after publication are back. Formal Name, IMA Approved Name and Object Name are `superseded` with `dcterms:isReplacedBy`; Geological Material Name, the original single top concept, is `deprecated` with no replacement, and the three current top concepts are unchanged. The scheme description now describes the current hierarchy.
- GeologicalSpecimenMaterialCategories: Sample Return points to the new Planetary Material; Interstellar Material (superseded) still points to Interplanetary Material, which is correct for its dust-and-particle sense. Gemstone is restricted to minerals. Planetary Material deliberately has no provenance or history note.
- AggregateForm: Micaceous is narrower than Foliated, Lamellar; every definition is a complete sentence; the acicular sub-forms follow the "Acicular, Parallel" label convention.
- Luster, Hazard Types, Assertion Types, Part Proportions: all section 1.2 items of the first revision are closed.

## 2. Attribution and scheme-level values

### 2.1 Attribution

| Question | Detail |
|---|---|
| Ben Norton's role | After moving the publisher role to `geospecimens.org`, Ben Norton holds no role in the `map` sheet for AggregateForm, Assertion Types, Material Categories, Name Types, Hazard Types, Luster or Part Proportions, so no `prov:qualifiedAttribution` names him on those schemes. If he should appear as editor, custodian or point of contact, add those rows. He remains author and custodian of KOS Meta and Type Status (and point of contact for Type Status). |
| Two agent IRIs for one publisher | The registry agent is `https://kos.geospecimens.org/org/geospecimens` (name `geospecimens.org`). `build_xkos_ap_no.py` mints `{base_iri}/agent/geospecimens` for the meteorite classification with the same name and homepage. Same publisher, two IRIs. Either point the meteorite scheme sheet's `publisher_iri` at the registry IRI or accept the duplication. |

### 2.2 Properties

- **Print sources in `prov:wasDerivedFrom`.** AggregateForm (Chesterman 1978), Luster (Wenk & Bulakh 2016), Name Types (Mills et al. 2009; Neuendorf 2005), Material Categories (Rubin & Grossman 2010; two dictionaries) and Type Status cite works without IRIs, so they are `@en` literals on an object property. Acceptable as a convention; DOIs exist for the two journal articles if IRIs are wanted.
- **Two KOS-type rows.** Resolved later on 2026-12-07: the `nkostype:` rows were deleted, `bartoc:kos-type` is the only key, and the TTL predicate is `bartoc:kos-type` (not `dcterms:type`).

### 2.3 Text

- **"Proposed" Darwin Core terms.** The Luster and Hazard Types usage notes say the vocabularies accompany "the proposed Darwin Core term" `luster` / `hazardType`. Whether the terms are still proposed after the August 2026 Darwin Core public review has not been confirmed. The Assertion Types provenance says the Task Group's terms were deferred from that review, which suggests the wording should change.
- **Hazard Types SSSOM sheet.** The `comment` column of the `radioactive` row holds the NCIt definition of *carcinogen*, not of *radioactive*.

## 3. Concept-level values

### 3.1 Deferred

- **TypeStatusTerms.** `skos:editorialNote` holds the user-facing "Nomenclatural validity: …" statement on all 75 concepts and the scheme usage note directs users to it. Parked while the vocabulary is a work in progress. The empty `isMaterialAggregate` column has been removed.
- **AggregateForm German labels.** Present on 14 of 26 concepts; "Wirfaserig" should be "wirrfaserig". Parked.

### 3.2 Found in the re-review

- **SpecimenPartProportions.** Bounds are now explicit, with the upper bound of each class inclusive and the lower bound exclusive (Major more than 50%; Minor more than 5% up to and including 50%; Rare more than 0.1% up to and including 5%; Trace 0.1% or less), and a scheme note states the rule. Confirm this is the intended reading of "inclusive"; the alternative (lower bound inclusive) would put exactly 50% in Major and exactly 5% in Minor. The usage notes moved from `skos:changeNote` lack terminal punctuation on five of eight concepts.
- **GeologicalSpecimenNameTypes.** The concept-level `modified` dates of the three restored superseded concepts and of Geological Material Name are 2026-12-07, the restore date, not the date they were superseded or deprecated. Acceptable, but no `dcterms:created` column exists, so the original dates are recorded only in the history notes.
- **GeologicalMaterialAssertionTypes.** The `measured-*` usage note ("Height, width, and depth measurements should be measured along perpendicular axes …") is identical on three concepts; a scheme-level note would avoid the repetition. The numeric `skos:example` values (30, 10, 5) are emitted as plain `@en` literals.
- **AggregateForm.** `fibrous-parallel` now says "as often exhibited by asbestos in veins"; the original said "asbestos clefts" and may have meant fissure fillings. Check the intended sense.

## 4. Recommended sequence

1. Decide the two attribution questions (section 2.1).
2. Confirm the Darwin Core term status and reword the Luster and Hazard Types usage notes (section 2.3).
3. Fix the Hazard SSSOM comment and the small items in section 3.2.
4. When Type Status leaves work-in-progress, resolve its editorial notes (section 3.1).
5. After each batch: `xlsx-to-ttl.py`, `validate-ttl.py`, `sync_to_publisher.py --only vocabs`, then `npm run index` and `node scripts/verify-static.js` in the publisher. Every scheme is `accepted`, so each batch should also bump `dcterms:modified` and `dcat:version` and add a dated sentence to the scheme's `skos:changeNote`.
