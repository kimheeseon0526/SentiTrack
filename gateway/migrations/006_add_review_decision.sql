-- Existing reviews keep NULL: how they were decided was never recorded. Safe to rerun on MySQL 8.
DROP PROCEDURE IF EXISTS migrate_review_decision;
DELIMITER //
CREATE PROCEDURE migrate_review_decision()
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = DATABASE() AND table_name = 'sentitrack_reviews' AND column_name = 'initial_label'
    ) THEN
        ALTER TABLE sentitrack_reviews ADD COLUMN initial_label VARCHAR(20) NULL;
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = DATABASE() AND table_name = 'sentitrack_reviews' AND column_name = 'decision_source'
    ) THEN
        ALTER TABLE sentitrack_reviews ADD COLUMN decision_source VARCHAR(20) NULL;
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = DATABASE() AND table_name = 'sentitrack_reviews' AND column_name = 'decision_reason'
    ) THEN
        ALTER TABLE sentitrack_reviews ADD COLUMN decision_reason VARCHAR(1000) NULL;
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = DATABASE() AND table_name = 'sentitrack_reviews' AND column_name = 'input_truncated'
    ) THEN
        ALTER TABLE sentitrack_reviews ADD COLUMN input_truncated BOOLEAN NULL;
    END IF;
END//
DELIMITER ;
CALL migrate_review_decision();
DROP PROCEDURE migrate_review_decision;
