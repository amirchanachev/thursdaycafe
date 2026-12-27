// pechat.mjs - делает PDF меню на четырёх языках.
//
//   node pechat.mjs
//
// Печатает menu.html, ru/menu.html, fr/menu.html и es/menu.html в файл
// menu.pdf рядом с каждой страницей: то же, что Ctrl+P -> «Сохранить как PDF».
// Запускай после python3 perevod.py, когда в меню что-то поменялось.

import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = dirname(fileURLToPath(import.meta.url));

const { chromium } = await import('playwright');
const browser = await chromium.launch();
for (const folder of ['', 'ru/', 'fr/', 'es/']) {
  const page = await browser.newPage();
  await page.goto('file://' + resolve(ROOT, folder + 'menu.html'));
  await page.pdf({ path: resolve(ROOT, folder + 'menu.pdf'), preferCSSPageSize: true, printBackground: true });
  await page.close();
  console.log(`готово: ${folder}menu.pdf`);
}
await browser.close();
