-- geospecimens_data_registry.rock_classifications definition

CREATE TABLE `rock_classifications` (
  `id` int NOT NULL AUTO_INCREMENT,
  `uuid` char(36) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `name` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `description` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci,
  `description_html` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci,
  `source` varchar(1000) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `source_uri` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `classification_code` varchar(1024) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'A standardized alphanumeric string that identifies a item in a classification system. The syntax is specific to the system. In the context of the rock classification table, BGS code directly maps to classification code',
  `name_type` varchar(1024) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'Top-level type scheme defined by the source specification. Here, classification class maps to the BGS source table of entries. See https://webapps.bgs.ac.uk/data/vocabularies/dictionary.cfm?name=DIC_ROCK_ALL_SOURCE',
  `classification_system_id` bigint unsigned DEFAULT NULL COMMENT 'Collection Systems table foreign key',
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `rock_classifications_uuid_IDX` (`uuid`) USING BTREE,
  KEY `rock_classifications_classification_system_id_foreign` (`classification_system_id`),
  CONSTRAINT `rock_classifications_classification_system_id_foreign` FOREIGN KEY (`classification_system_id`) REFERENCES `classification_systems` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=13049 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;