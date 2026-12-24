import mysql from 'mysql2/promise';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

export function splitMigration(sql) {
  let delimiter = ';';
  let buffer = '';
  const statements = [];
  for (const line of sql.split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith('--')) continue;
    if (trimmed.startsWith('DELIMITER ')) {
      if (buffer.trim()) throw new Error('Unexpected DELIMITER inside a statement');
      delimiter = trimmed.slice('DELIMITER '.length);
      continue;
    }
    buffer += line + '\n';
    if (trimmed.endsWith(delimiter)) {
      statements.push(buffer.trimEnd().slice(0, -delimiter.length));
      buffer = '';
    }
  }
  if (buffer.trim()) throw new Error('Unterminated SQL statement');
  return statements;
}

async function main() {
  for (const name of ['DB_HOST', 'DB_USER', 'DB_PASSWORD', 'DB_NAME']) {
    if (!process.env[name]) throw new Error(`Set ${name} explicitly; no production defaults are used.`);
  }
  const db = await mysql.createConnection({
    host: process.env.DB_HOST, port: Number(process.env.DB_PORT ?? 3306),
    user: process.env.DB_USER, password: process.env.DB_PASSWORD, database: process.env.DB_NAME,
    charset: 'utf8mb4',
  });
  try {
    if (process.argv.includes('--apply')) {
      for (const name of ['004_add_fragrance_catalog.sql', '005_seed_verified_fragrances.sql', '006_add_review_decision.sql']) {
        const sql = readFileSync(new URL(`../migrations/${name}`, import.meta.url), 'utf8');
        for (const statement of splitMigration(sql)) await db.query(statement);
        console.log(`Applied ${name}`);
      }
    }
    const [columns] = await db.query("SELECT column_name FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = 'sentitrack_products' AND column_name IN ('catalog_key','fragrance_profile')");
    if (columns.length !== 2) {
      console.log('Catalog migrations are pending. Use --apply against the intended database.');
      process.exitCode = 1;
      return;
    }
    const [counts] = await db.query('SELECT COUNT(*) AS total, SUM(catalog_key IS NOT NULL) AS catalog, SUM(catalog_key IS NULL) AS legacy FROM sentitrack_products');
    console.log(counts[0]);
  } catch (error) {
    await db.rollback();
    throw error;
  } finally { await db.end(); }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  main().catch(error => { console.error(error.message); process.exitCode = 1; });
}
