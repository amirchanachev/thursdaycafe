// webp.mjs - делает лёгкую копию WebP для каждого фото сайта.
//
//   node webp.mjs
//
// Берёт каждый images/*.jpg (кроме preview.jpg: его читают мессенджеры,
// им нужен JPG) и рядом кладёт images/*.webp того же размера.
// Отдельной программы для WebP не нужно: картинку перекодирует
// браузер Chromium из Playwright, который уже стоит для проверок.
// Большим фото из списка PHONE делает ещё и копию поменьше для телефона:
// images/room.jpg -> images/room-phone.webp. hero-phone.jpg и так только
// для телефона, поэтому его WebP сразу меньше.
// Запускай заново, когда добавил или заменил фото.

import { readdirSync, readFileSync, writeFileSync, statSync } from 'node:fs';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const IMAGES = resolve(dirname(fileURLToPath(import.meta.url)), 'images');
const SKIP = ['preview.jpg'];
const QUALITY = 0.6; // 0..1: меньше - легче файл, но хуже картинка
const PHONE = { about: 720, room: 720 }; // ширина копии для телефона, px
const PHONE_QUALITY = 0.5;               // экран телефона плотный, разницы не видно
const NARROW = { 'hero-phone': 720, room: 1100 }; // ширина самого WebP, если он меньше JPG

const { chromium } = await import('playwright');
const browser = await chromium.launch();
const page = await browser.newPage();

// JPG -> WebP; width - новая ширина (высота в той же пропорции), без неё размер прежний
const encode = (data, width, q = QUALITY) => page.evaluate(async ({ data, q, width }) => {
  const img = new Image();
  img.src = 'data:image/jpeg;base64,' + data;
  await img.decode();
  const c = document.createElement('canvas');
  c.width = width || img.naturalWidth;
  c.height = Math.round(img.naturalHeight * c.width / img.naturalWidth);
  const x = c.getContext('2d');
  x.imageSmoothingQuality = 'high';
  x.drawImage(img, 0, 0, c.width, c.height);
  const url = c.toDataURL('image/webp', q);
  if (!url.startsWith('data:image/webp')) throw new Error('браузер не умеет WebP');
  return url.split(',')[1];
}, { data, q, width });

let before = 0, after = 0;
for (const name of readdirSync(IMAGES).filter((n) => n.endsWith('.jpg') && !SKIP.includes(n)).sort()) {
  const jpg = resolve(IMAGES, name);
  const data = readFileSync(jpg).toString('base64');
  const base = name.replace(/\.jpg$/, '');
  const webp = await encode(data, NARROW[base]);
  const out = jpg.replace(/\.jpg$/, '.webp');
  writeFileSync(out, Buffer.from(webp, 'base64'));
  const a = statSync(jpg).size, b = statSync(out).size;
  before += a; after += b;
  console.log(`${name}: ${Math.round(a / 1024)} КБ -> ${Math.round(b / 1024)} КБ`);
  if (PHONE[base]) {
    const small = resolve(IMAGES, base + '-phone.webp');
    writeFileSync(small, Buffer.from(await encode(data, PHONE[base], PHONE_QUALITY), 'base64'));
    console.log(`  для телефона: ${Math.round(statSync(small).size / 1024)} КБ`);
  }
}
await browser.close();
console.log(`всего: ${Math.round(before / 1024)} КБ в JPG -> ${Math.round(after / 1024)} КБ в WebP`);
