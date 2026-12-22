-- Preserve existing product IDs, prices and reviews. Safe to rerun on MySQL 8.
SET NAMES utf8mb4;
DROP PROCEDURE IF EXISTS migrate_fragrance_catalog;
DELIMITER //
CREATE PROCEDURE migrate_fragrance_catalog()
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = DATABASE() AND table_name = 'sentitrack_products' AND column_name = 'catalog_key'
    ) THEN
        ALTER TABLE sentitrack_products ADD COLUMN catalog_key VARCHAR(100) NULL;
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.statistics
        WHERE table_schema = DATABASE() AND table_name = 'sentitrack_products' AND index_name = 'uq_products_catalog_key'
    ) THEN
        ALTER TABLE sentitrack_products ADD UNIQUE KEY uq_products_catalog_key (catalog_key);
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = DATABASE() AND table_name = 'sentitrack_products' AND column_name = 'fragrance_profile'
    ) THEN
        ALTER TABLE sentitrack_products ADD COLUMN fragrance_profile JSON NULL;
    END IF;
    ALTER TABLE sentitrack_products MODIFY COLUMN price_won INT NULL;
END//
DELIMITER ;
CALL migrate_fragrance_catalog();
DROP PROCEDURE migrate_fragrance_catalog;
