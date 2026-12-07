# Vocabulary Annotations Revisions 20261207
> Revisions to the VocabularyAnnotations Metadata Specification


## Stale usage notes
The numbers below correspond to a row in the vocabulary annotations review document
1. Update Not yet emitted by the converter to state the opposite since they are being emitted.
2. Remove erroneous text
3. bartoc:kos-type is an official annotation. Make sure its included and defined accordingly. dcterms:type is not equivalent to bartoc:kos-type or nkostype. Both bartoc:kos-type and nkostype have value domains, which values must belong to for each respectively. Find the value domains (set of permissible values) and add them to the workbook. dcterms:type does not. It should be removed from the annotations. All uses of the term should be removed as well. 
4. Do as suggested for the remaining items

## Definitions and Structure
1. Add purpose, isRequired and isUnique to the kosmeta namespace and associated vocabulary
2. Remove the duplicate Subsetting & Extension
3. Update last modified timestamp

## Additional
1. Set global date convention to YYYY-MM-DD. This applies to all dates including created, modified, and versioning.
2. Use bartoc:kos-type for annotated resource type, remove nkostype and dcterms:type from all vocabularies and glossaries
