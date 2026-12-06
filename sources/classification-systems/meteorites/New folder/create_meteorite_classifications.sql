-- geospecimens_data_registry.meteorite_classifications definition

CREATE TABLE `meteorite_classifications` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT COMMENT 'Surrogate primary key. Maps to the id column of meteorite_classification.csv',
  `uuid` char(36) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `parent_id` bigint unsigned DEFAULT NULL COMMENT 'Self-referencing foreign key to meteorite_classifications.id (skos:broader / xkos:specializes); NULL only for the root (Meteorites)',
  `rank` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT 'Hierarchy level after Weisberg et al. (2006) Fig. 1. One of: root, division, class, clan, group, subgroup. Maps to xkos:ClassificationLevel membership',
  `rank_uri` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'URI of the rank concept in https://kos.geospecimens.org/def/meteorite-classification/rank; NULL for the root',
  `classification_code` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'A standardized alphanumeric string that identifies a item in a classification system. The syntax is specific to the system. In the context of the meteorite classification table, the code (abbreviation as printed in the Fig. 1 box, skos:notation) directly maps to classification code',
  `name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'Expanded or descriptive name for the node (skos:prefLabel)',
  `concept_uri` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'URI of the concept in https://kos.geospecimens.org/def/meteorite-classification (namespace plus slug of name)',
  `description` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci COMMENT 'Short prose description of the node, paraphrased from the cited source(s) (skos:definition)',
  `description_html` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci,
  `depth` tinyint unsigned DEFAULT NULL COMMENT 'Number of edges from the root; root = 0. Derived from the parent_id chain',
  `materialized_path` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'Slash-delimited chain of ids from root to node, with leading and trailing /. Supports prefix descendant queries, e.g. WHERE materialized_path LIKE ''/1/4/%''',
  `path_labels` varchar(1000) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'Human-readable slash-delimited chain of codes from root to node',
  `source` varchar(1000) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'Primary literature source(s) for the description; short forms match meteorite_sources.csv (dct:source)',
  `source_uri` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `remarks` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci COMMENT 'Transcription/provenance notes (notes column; skos:editorialNote)',
  `classification_system_id` bigint unsigned DEFAULT NULL COMMENT 'Collection Systems table foreign key',
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `meteorite_classifications_uuid_IDX` (`uuid`) USING BTREE,
  KEY `meteorite_classifications_parent_id_foreign` (`parent_id`),
  KEY `meteorite_classifications_rank_IDX` (`rank`) USING BTREE,
  KEY `meteorite_classifications_materialized_path_IDX` (`materialized_path`) USING BTREE,
  KEY `meteorite_classifications_classification_system_id_foreign` (`classification_system_id`),
  CONSTRAINT `meteorite_classifications_parent_id_foreign` FOREIGN KEY (`parent_id`) REFERENCES `meteorite_classifications` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `meteorite_classifications_classification_system_id_foreign` FOREIGN KEY (`classification_system_id`) REFERENCES `classification_systems` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- geospecimens_data_registry.meteorite_classification_hierarchy definition
-- Self-join of meteorite_classifications: one row per node with its parent

CREATE OR REPLACE VIEW `meteorite_classification_hierarchy` AS
SELECT
  `child`.`id` AS `id`,
  `child`.`rank` AS `rank`,
  `child`.`classification_code` AS `classification_code`,
  `child`.`name` AS `name`,
  `child`.`description` AS `description`,
  `child`.`depth` AS `depth`,
  `child`.`path_labels` AS `path_labels`,
  `parent`.`id` AS `parent_id`,
  `parent`.`rank` AS `parent_rank`,
  `parent`.`classification_code` AS `parent_classification_code`,
  `parent`.`name` AS `parent_name`
FROM `meteorite_classifications` `child`
LEFT JOIN `meteorite_classifications` `parent` ON `parent`.`id` = `child`.`parent_id`;
