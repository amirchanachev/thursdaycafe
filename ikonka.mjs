// ikonka.mjs - делает иконку для главного экрана iPhone из images/icon.svg.
//
//   node ikonka.mjs
//
// iPhone не берёт SVG, ему нужен PNG 180 x 180 без прозрачных углов: углы он
// скругляет сам. Поэтому рисунок тот же, а фон залит до самых краёв.
// Запускай заново, если поменял images/icon.svg.

import { readFileSync } from 'node:fs';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const IMAGES = resolve(dirname(fileURLToPath(import.meta.url)), 'images');
const svg = readFileSync(resolve(IMAGES, 'icon.svg'), 'utf8').replace(/ rx="14"/, '');

const { chromium } = await import('playwright');
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 180, height: 180 } });
await page.setContent(`<style>body{margin:0}svg{display:block;width:180px;height:180px}</style>${svg}`);
await page.screenshot({ path: resolve(IMAGES, 'apple-touch-icon.png') });
await browser.close();
console.log('готово: images/apple-touch-icon.png, 180 x 180');
