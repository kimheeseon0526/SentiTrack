// Read-only UI fixture, not a replacement for a real gateway or database test.
import { createServer } from 'node:http';
import { catalog, validateCatalog } from './catalog.mjs';
validateCatalog(catalog);
const products = catalog.products.map((p, index) => ({
  id: index + 1, name: p.name, origin: p.families.map(c => catalog.taxonomy.families[c]).join(' · '),
  description: p.description, imageUrl: null,
  profile: { ...p, families: p.families.map(code => ({ code, label: catalog.taxonomy.families[code] })), traits: p.traits.map(code => ({ code, label: catalog.taxonomy.traits[code] })) },
}));
createServer((req, res) => {
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.setHeader('X-SentiTrack-Preview', 'read-only-fixture');
  if (req.method !== 'GET') { res.writeHead(405); res.end(JSON.stringify({ error: 'Read-only preview: reviews and login are unavailable.' })); return; }
  if (req.url === '/api/products') { res.end(JSON.stringify(products)); return; }
  const id = /^\/api\/products\/(\d+)$/.exec(req.url ?? '')?.[1];
  const product = products.find(p => p.id === Number(id));
  if (product) { res.end(JSON.stringify({ product, reviews: [] })); return; }
  res.writeHead(404); res.end(JSON.stringify({ error: 'Preview route not found' }));
}).listen(4100, '127.0.0.1', () => console.log('READ-ONLY catalog fixture: http://127.0.0.1:4100 (no DB; review/login unavailable)'));
