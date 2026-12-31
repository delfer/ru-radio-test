// Publish each HTML shell with the exact JS and CSS needed to hydrate it.
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';

const root = 'dist/client';
const assets = readdirSync(root, { recursive: true })
  .filter(path => /^_next\/static\/(chunks|css)\/.*\.(js|css)$/.test(path))
  .map(path => '/' + path).sort();
if (!assets.some(path => path.endsWith('.js'))) throw Error('Missing client chunks');
const worker = readFileSync(root + '/sw.js', 'utf8');
const version = createHash('sha256').update(worker + JSON.stringify(assets)).digest('hex').slice(0, 16);
writeFileSync(root + '/sw.js', worker.replace('v7-dev', 'v7-' + version)
  .replace('/* build assets */', assets.map(path => JSON.stringify(path) + ',').join('\n')));
