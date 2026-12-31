import { build } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/postcss';
import { writeFileSync } from 'node:fs';
import manifest from '../app/manifest.ts';

await build({
  configFile: false,
  root: 'pages',
  base: './',
  publicDir: '../public',
  plugins: [react()],
  css: { postcss: { plugins: [tailwindcss()] } },
  build: { outDir: '../out', emptyOutDir: true },
});
const data = manifest();
data.id = data.scope = data.start_url = './';
for (const icon of data.icons) icon.src = '.' + icon.src;
writeFileSync('out/manifest.webmanifest', JSON.stringify(data));
