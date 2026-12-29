#!/usr/bin/env bash
set -euo pipefail

: "${MYSQL_COMMAND:?set the mysql client command for an empty test database}"
cd "$(dirname "$0")/../../gateway/migrations"

apply() {
  for file in "$@"; do
    echo "  -> $file"
    $MYSQL_COMMAND < "$file"
  done
}

query() {
  $MYSQL_COMMAND --batch --skip-column-names <<< "$1"
}

expect() {
  local actual
  actual=$(query "$2")
  if [ "$actual" != "$3" ]; then
    echo "FAIL: $1 (expected $3, got $actual)"
    exit 1
  fi
  echo "PASS: $1"
}

snapshot() {
  query "SELECT table_name, column_name, column_type, is_nullable FROM information_schema.columns WHERE table_schema = DATABASE() ORDER BY table_name, ordinal_position;
         SELECT table_name, index_name, column_name FROM information_schema.statistics WHERE table_schema = DATABASE() ORDER BY table_name, index_name, seq_in_index;
         SELECT * FROM sentitrack_products ORDER BY id;
         SELECT * FROM sentitrack_reviews ORDER BY id;"
}

echo "Current production schema (001-003) with one existing review"
apply 001_*.sql 002_*.sql 003_*.sql
query "INSERT INTO sentitrack_reviews (product_id, review_text, sentiment_label, confidence_score, model_version, latency_ms) VALUES (1, 'existing review', 'POSITIVE', 0.95, 'koelectra', 10)"

echo "First deployment"
apply ./*.sql
first=$(snapshot)
expect "existing review is preserved" "SELECT COUNT(*) FROM sentitrack_reviews WHERE review_text = 'existing review' AND initial_label IS NULL" 1
expect "original products are preserved" "SELECT COUNT(*) FROM sentitrack_products WHERE catalog_key IS NULL" 10
expect "catalog products are added" "SELECT COUNT(*) FROM sentitrack_products WHERE catalog_key IS NOT NULL" 30

echo "Second deployment"
apply ./*.sql
if [ "$first" != "$(snapshot)" ]; then
  echo "FAIL: running every migration again changed the database"
  exit 1
fi
echo "PASS: running every migration again changes nothing"
