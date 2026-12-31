// Publish each HTML shell with the exact JS and CSS needed to hydrate it.
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';

const pages = process.argv.includes('--pages');
const root = pages ? 'out' : 'dist/client';
const assets = readdirSync(root, { recursive: true })
  .filter(path => pages ? /^assets\/.*\.(js|css)$/.test(path) : /^_next\/static\/(chunks|css)\/.*\.(js|css)$/.test(path))
  .map(path => '/' + path).sort();
if (!assets.some(path => path.endsWith('.js'))) throw Error('Missing client chunks');
const worker = readFileSync(root + '/sw.js', 'utf8');
const version = createHash('sha256').update(worker + JSON.stringify(assets)).digest('hex').slice(0, 16);
writeFileSync(root + '/sw.js', worker.replace('v7-dev', 'v7-' + version)
  .replace('/* build assets */', assets.map(path => JSON.stringify(path) + ',').join('\n')));

if (pages) {
  // Exercise the generated worker's install list under a GitHub project URL.
  const { runInNewContext } = await import('node:vm');
  const scope = 'https://example.org/ru-radio-test/';
  const core = runInNewContext(readFileSync(root + '/sw.js', 'utf8') + '\nCORE', {
    URL, self: { registration: { scope }, addEventListener() {} },
  });
  const html = readFileSync(root + '/index.html', 'utf8');
  for (const [, url] of html.matchAll(/(?:src|href)="([^"]+)"/g)) {
    if (!core.includes(new URL(url, scope).pathname)) throw Error('Not cached: ' + url);
  }
  for (const path of core) {
    const url = new URL(path, scope);
    if (!url.href.startsWith(scope)) throw Error('Outside project: ' + path);
    readFileSync(root + '/' + url.href.slice(scope.length));
  }
}
