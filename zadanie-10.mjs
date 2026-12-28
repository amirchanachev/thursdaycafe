// zadanie-10.mjs - проверка предикатов задания 10 (zadanie-10.md).
//
//   node zadanie-10.mjs index.html
//
// 1) на 4 языках с главной есть ссылка на рецепт своего языка, продукты и шаги как в задании,
//    рецепт печатается на одном листе (Letter и A4);
// 2) заголовки всех 21 страницы набраны Playfair Display из папки fonts/; страницы
//    сменяются плавно, а без анимаций сразу; при высоком контрасте текст не ниже
//    7 : 1 в обеих темах; фото главной на телефоне легче, чем до задания;
// 3) страница «Как сделан этот сайт» на 4 языках: 10 заданий, что просили, что вышло,
//    что вернули, три пары снимков; GitHub запускает ./check.sh после каждого push.
//    Саму зелёную галочку видно только на GitHub: её проверяют глазами.
// Новые страницы держат и старые правила: защита, полоса о демо, переключатель,
// иконка iPhone, рамка при Tab, контраст 4.5 : 1, текст от 16 px, ничего за краем.
// Печатает "ДА" или "НЕТ" по каждому. Возвращает 0, если все три ДА, иначе 1.
// Если браузер не запустился - возвращает 2.

import http from 'node:http';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { dirname, resolve, extname } from 'node:path';

const file = process.argv[2] || 'index.html';
const root = dirname(resolve(file));
const LANGS = ['en', 'ru', 'fr', 'es'];
const at = (c, name) => (c === 'en' ? '' : c + '/') + name;
const KINDS = ['index.html', 'legal.html', 'menu.html', 'recipe.html', 'how.html'];
const NEW = LANGS.flatMap((c) => ['recipe.html', 'how.html'].map((n) => at(c, n)));
const PAGES = [...LANGS.flatMap((c) => KINDS.map((n) => at(c, n))), '404.html'];
// Сколько весили все фото главной на телефоне до задания 10 (WebP, коммит 9375c34), в байтах
const PHOTOS_BEFORE = 593136;

// Рецепт из zadanie-10.md: продукты по порядку
const FOOD = {
  en: ['320 g flour', '225 g cold butter', '⅓ tbsp salt', '6–8 tbsp ice water', '1.2 kg apples', '100 g sugar', '25 g flour', '2 tsp cinnamon', '1 tbsp lemon juice', '1 egg'],
  ru: ['320 г муки', '225 г холодного масла', '⅓ ст. л. соли', '6–8 ст. л. ледяной воды', '1,2 кг яблок', '100 г сахара', '25 г муки', '2 ч. л. корицы', '1 ст. л. лимонного сока', '1 яйцо'],
  fr: ['320 g de farine', '225 g de beurre froid', '⅓ c. à soupe de sel', '6–8 c. à soupe d’eau glacée', '1,2 kg de pommes', '100 g de sucre', '25 g de farine', '2 c. à café de cannelle', '1 c. à soupe de jus de citron', '1 œuf'],
  es: ['320 g de harina', '225 g de mantequilla fría', '⅓ cucharada de sal', '6–8 cucharadas de agua helada', '1,2 kg de manzanas', '100 g de azúcar', '25 g de harina', '2 cucharaditas de canela', '1 cucharada de zumo de limón', '1 huevo'],
};
const NOT_BAKED = { en: 'nobody has baked it', ru: 'ещё никто не пёк', fr: 'personne ne l’a encore faite', es: 'nadie la ha horneado' };
const HOW = {
  en: ['Asked:', 'Result:', 'Sent back once:', 'Accepted'],
  ru: ['Что просил архитектор:', 'Что вышло:', 'Вернул один раз:', 'Принято'],
  fr: ['Demande :', 'Résultat :', 'Renvoyé une fois :', 'Accepté'],
  es: ['Se pidió:', 'Resultado:', 'Devuelto una vez:', 'Aceptado'],
};

let chromium, browser;
try {
  ({ chromium } = await import('playwright'));
} catch {
  console.error('playwright не найден - см. glaza.mjs, как его поставить');
  process.exit(2);
}
try {
  browser = await chromium.launch();
} catch (e) {
  console.error('браузер не запустился: ' + String(e.message).split('\n')[0]);
  process.exit(2);
}

// Маленький сервер, как GitHub Pages: сайт в папке /thursdaycafe/, чужой адрес - 404.html
const TYPES = { '.html': 'text/html', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.png': 'image/png', '.woff2': 'font/woff2' };
const server = http.createServer((req, res) => {
  const name = decodeURIComponent(req.url.split('?')[0]).replace(/^\/thursdaycafe\//, '');
  let f = resolve(root, name.replace(/^\/+/, '')), code = 200;
  if (existsSync(f) && statSync(f).isDirectory()) f = resolve(f, 'index.html');
  if (!f.startsWith(root) || !existsSync(f)) { f = resolve(root, '404.html'); code = 404; }
  res.writeHead(code, { 'content-type': TYPES[extname(f)] || 'application/octet-stream' });
  res.end(readFileSync(f));
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const base = `http://127.0.0.1:${server.address().port}/thursdaycafe/`;

const result = [];
const names = { 1: 'рецепт', 2: 'шрифт, переходы, контраст и лёгкие фото', 3: 'страница «Как сделан этот сайт» и проверки на GitHub' };
const say = (n, bad) => {
  result.push(bad.length === 0);
  console.log(`${bad.length ? 'НЕТ:' : 'ДА: '} Предикат ${n}, ${names[n]}${bad.length ? ' - ' + bad.slice(0, 12).join('; ') + (bad.length > 12 ? ` и ещё ${bad.length - 12}` : '') : ''}`);
};

async function withPage(name, opts, fn) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, reducedMotion: 'reduce', ...opts });
  try {
    const page = await ctx.newPage();
    if (name !== null) await page.goto(base + name);
    return await fn(page);
  } finally { await ctx.close(); }
}
// По четыре страницы сразу: быстрее, но компьютер не перегружен
async function each(list, fn) {
  const out = [], queue = [...list];
  await Promise.all(Array.from({ length: 4 }, async () => { while (queue.length) out.push(...(await fn(queue.shift()))); }));
  return out;
}

// Бледный текст: всё, что ниже нужного контраста. Текст на фото не считаем
const pale = (page, need) => page.evaluate((need) => {
  const rgba = (s) => { const m = (s.match(/[\d.]+/g) || []).map(Number); return m.length === 3 ? [...m, 1] : m; };
  const lum = (c) => { const [r, g, b] = c.map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const mix = (t, b) => [0, 1, 2].map((i) => t[i] * t[3] + b[i] * (1 - t[3])).concat([1]);
  const low = [], seen = new Set(), walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = walk.nextNode());) {
    const el = n.parentElement;
    if (!n.textContent.trim() || seen.has(el) || !el.checkVisibility() || el.closest('.hero-text')) continue;
    seen.add(el);
    const layers = [];
    for (let e = el; e; e = e.parentElement) { const c = rgba(getComputedStyle(e).backgroundColor); if (c[3] > 0) layers.push(c); if (c[3] >= 1) break; }
    const bg = layers.reverse().reduce((b, l) => mix(l, b), [255, 255, 255, 1]);
    const cs = getComputedStyle(el), svg = el instanceof SVGElement;
    const fg = mix(rgba(svg ? cs.fill : cs.color), bg), [a, b] = [lum(fg), lum(bg)].sort((p, q) => q - p);
    const k = (a + 0.05) / (b + 0.05);
    if (k < need) low.push(`«${n.textContent.trim().slice(0, 20)}» ${k.toFixed(1)}:1`);
  }
  return low.slice(0, 3);
}, need);

try {
  const missing = PAGES.filter((n) => !existsSync(resolve(root, n)));
  if (missing.length) { console.log('НЕТ: нет страниц ' + missing.join(', ')); throw new Error('нет страниц - запусти python3 perevod.py'); }

  // ---------- Предикат 1 ----------
  const bad1 = await each(LANGS, async (c) => {
    const bad = [], nm = at(c, 'index.html'), rn = at(c, 'recipe.html');
    const links = await withPage(nm, {}, (page) => page.evaluate(() => [...document.querySelectorAll('#menu a')].map((a) => a.href)));
    if (!links.includes(base + rn)) bad.push(`${nm}: нет ссылки на ${rn}`);
    await withPage(rn, {}, async (page) => {
      const r = await page.evaluate(() => ({
        food: [...document.querySelectorAll('.parts li')].map((e) => e.textContent.trim()),
        steps: [...document.querySelectorAll('main ol li')].map((e) => e.textContent), all: document.querySelector('main').textContent,
      }));
      if (r.food.length !== FOOD[c].length) bad.push(`${rn}: продуктов ${r.food.length}, а в задании ${FOOD[c].length}`);
      FOOD[c].forEach((w, i) => { if (!(r.food[i] || '').startsWith(w)) bad.push(`${rn}: «${r.food[i]}», а в задании «${w}»`); });
      const want = [/\b1\b/, null, null, /20.*220.*40–45.*190/s, /\b3\b/];
      if (r.steps.length !== 5) bad.push(`${rn}: шагов ${r.steps.length}, а не 5`);
      want.forEach((re, i) => { if (re && !re.test(r.steps[i] || '')) bad.push(`${rn}: в шаге ${i + 1} не те время или градусы`); });
      if (!r.all.includes('8 ') || !r.all.includes(NOT_BAKED[c])) bad.push(`${rn}: нет числа кусков или честной подписи, что рецепт не проверен`);
      await page.emulateMedia({ media: null });
      for (const [size, o] of [['Letter', { preferCSSPageSize: true }], ['A4', { format: 'A4', margin: { top: '16mm', bottom: '16mm', left: '18mm', right: '18mm' } }]]) {
        const n = ((await page.pdf(o)).toString('latin1').match(/\/Type \/Page\b(?!s)/g) || []).length;
        if (n !== 1) bad.push(`${rn}: на бумаге ${size} листов ${n}, а нужен один`);
      }
    });
    return bad;
  });
  say(1, bad1);

  // ---------- Предикат 2 ----------
  const bad2 = [];
  for (const f of ['fonts/playfair-latin.woff2', 'fonts/playfair-cyrillic.woff2', 'fonts/OFL.txt']) if (!existsSync(resolve(root, f))) bad2.push('нет файла ' + f);
  bad2.push(...await each(PAGES, async (nm) => {
    const bad = [];
    await withPage(nm, {}, async (page) => {
      // Каким шрифтом браузер на самом деле нарисовал буквы заголовков
      await page.evaluate(() => document.fonts.ready);
      const cdp = await page.context().newCDPSession(page);
      await cdp.send('DOM.enable'); await cdp.send('CSS.enable');
      const { root: doc } = await cdp.send('DOM.getDocument', { depth: 0 });
      const { nodeIds } = await cdp.send('DOM.querySelectorAll', { nodeId: doc.nodeId, selector: 'h1, h2, h3' });
      if (!nodeIds.length) bad.push(`${nm}: нет заголовков`);
      for (const nodeId of nodeIds) {
        const { fonts } = await cdp.send('CSS.getPlatformFontsForNode', { nodeId });
        const other = fonts.filter((f) => !(f.isCustomFont && /Playfair/.test(f.familyName)));
        if (other.length) { bad.push(`${nm}: заголовок набран шрифтом ${other[0].familyName}`); break; }
      }
    });
    for (const colorScheme of ['light', 'dark']) await withPage(nm, { colorScheme, contrast: 'more' }, async (page) => {
      const low = await pale(page, 7);
      if (low.length) bad.push(`${nm}: при высоком контрасте (${colorScheme}) бледный текст ${low.join(', ')}`);
    });
    // Плавная смена: правило стоит на каждой странице и только там, где анимации не убраны
    const rule = await withPage(nm, {}, (page) => page.evaluate(() => {
      const found = [];
      const walk = (rules, cond) => { for (const r of rules) {
        if (r.constructor.name === 'CSSViewTransitionRule') found.push([r.navigation, cond]);
        else if (r.cssRules) walk(r.cssRules, cond + ' ' + (r.conditionText || ''));
      } };
      for (const s of document.styleSheets) walk(s.cssRules, '');
      return found;
    }));
    if (rule.length !== 1 || rule[0][0] !== 'auto' || !/prefers-reduced-motion: no-preference/.test(rule[0][1])) bad.push(`${nm}: нет плавной смены страниц или она не слушает настройку «без анимаций»`);
    return bad;
  }));
  // Настоящий переход с главной на рецепт: с анимациями плавный, без них сразу
  for (const [reducedMotion, want] of [['no-preference', true], ['reduce', false]]) await withPage(null, { reducedMotion }, async (page) => {
    await page.addInitScript(() => addEventListener('pagereveal', (e) => { window.smooth = !!e.viewTransition; }));
    await page.goto(base);
    await page.locator('#menu a[href="recipe.html"]').click();
    await page.waitForURL('**/recipe.html');
    await page.waitForFunction(() => window.smooth !== undefined, null, { timeout: 5000 }).catch(() => {});
    if (await page.evaluate(() => window.smooth) !== want) bad2.push(want ? 'переход с главной на рецепт не плавный' : 'анимации убраны, а переход всё равно плавный');
  });
  // Все фото главной на телефоне, вместе с теми, что ниже экрана
  for (const c of LANGS) await withPage(null, { deviceScaleFactor: 3 }, async (page) => {
    const seen = new Map();
    page.on('response', (r) => { const u = new URL(r.url()).pathname; if (/\.(webp|jpe?g|png)$/.test(u) && !/touch-icon/.test(u)) seen.set(u, statSync(resolve(root, u.replace('/thursdaycafe/', ''))).size); });
    await page.goto(base + at(c, ''));
    const n = await page.evaluate(async () => { const all = [...document.images]; all.forEach((i) => { i.loading = 'eager'; }); await Promise.all(all.map((i) => i.decode())); return all.length; });
    const sum = [...seen.values()].reduce((a, b) => a + b, 0);
    if (seen.size !== n) bad2.push(`${at(c, 'index.html')}: загрузилось ${seen.size} фото из ${n}`);
    if (sum >= PHOTOS_BEFORE) bad2.push(`${at(c, 'index.html')}: фото на телефоне весят ${sum} байт, а до задания ${PHOTOS_BEFORE}`);
  });
  say(2, bad2);

  // ---------- Предикат 3 ----------
  const bad3 = await each(LANGS, (c) => withPage(at(c, 'how.html'), {}, async (page) => {
    const bad = [], nm = at(c, 'how.html');
    const r = await page.evaluate(async () => {
      const imgs = [...document.querySelectorAll('.pair img')];
      imgs.forEach((i) => { i.loading = 'eager'; });
      await Promise.all(imgs.map((i) => i.decode().catch(() => {})));
      return {
        tasks: [...document.querySelectorAll('.path > li')].map((e) => e.textContent.replace(/\s+/g, ' ')),
        pairs: [...document.querySelectorAll('.pair')].map((p) => [...p.querySelectorAll('img')].map((i) => ({ src: i.currentSrc, alt: i.alt, ok: i.naturalWidth > 300 }))),
      };
    });
    const [asked, got, back, yes] = HOW[c];
    if (r.tasks.length !== 10) bad.push(`${nm}: заданий ${r.tasks.length}, а не 10`);
    r.tasks.forEach((t, i) => {
      if (!t.includes(asked) || !t.includes(got)) bad.push(`${nm}: у задания ${i + 1} не сказано, что просили или что вышло`);
      // Возвраты: в задании 7 страница 404 (zapis-7.md), в задании 10 карта (zadanie-10.md)
      if ((i === 6 || i === 9) !== t.includes(back) || (i === 6 && !t.includes('404'))) bad.push(`${nm}: у задания ${i + 1} неверно сказано о возврате`);
      if (i < 9 && i !== 6 && !t.includes(yes)) bad.push(`${nm}: у задания ${i + 1} не сказано, что оно принято`);
    });
    const good = r.pairs.filter((p) => p.length === 2 && p[0].src !== p[1].src && p.every((i) => i.ok && i.alt.length > 15 && i.src.endsWith('.webp')));
    if (good.length < 3) bad.push(`${nm}: целых пар «было и стало» ${good.length}, а нужно три`);
    const link = await withPage(at(c, 'index.html'), {}, (p) => p.evaluate(() => [...document.querySelectorAll('footer a')].map((a) => a.href)));
    if (!link.includes(base + nm)) bad.push(`${at(c, 'index.html')}: в подвале нет ссылки на ${nm}`);
    return bad;
  }));
  // Файлы zapis должны говорить то же, что страница
  for (let i = 1; i <= 9; i++) {
    const z = resolve(root, `zapis-${i}.md`);
    if (!existsSync(z) || !/Я принял или вернул:\*\*\s*принято/i.test(readFileSync(z, 'utf8'))) bad3.push(`в zapis-${i}.md не записано «принято», а страница говорит, что задание принято`);
  }
  const yml = resolve(root, '.github/workflows/check.yml');
  if (!existsSync(yml)) bad3.push('нет файла .github/workflows/check.yml');
  else {
    const t = readFileSync(yml, 'utf8').replace(/^\s*#.*$/gm, '');
    if (!/^on:\s*\n\s+push:/m.test(t)) bad3.push('check.yml не запускается после push');
    if (!/^\s*- run: \.\/check\.sh\s*$/m.test(t)) bad3.push('check.yml не запускает ./check.sh');
    if (/continue-on-error/.test(t)) bad3.push('check.yml ставит галочку и при ошибке');
    if (!/fetch-depth: 0/.test(t)) bad3.push('check.yml берёт не всю историю');
  }
  // Новые страницы держат старые правила сайта
  bad3.push(...await each(NEW, async (nm) => {
    const bad = [], c = nm.includes('/') ? nm.slice(0, 2) : 'en', kind = nm.split('/').pop();
    for (const width of [320, 390]) await withPage(nm, { viewport: { width, height: 844 } }, async (page) => {
      const r = await page.evaluate(() => ({
        wide: document.documentElement.scrollWidth > innerWidth, lang: document.documentElement.lang,
        csp: document.querySelector('meta[http-equiv="Content-Security-Policy"]')?.content || '', demo: document.querySelector('.demo')?.textContent || '',
        langs: [...document.querySelectorAll('nav.lang a')].map((a) => a.href), icon: document.querySelector('link[rel="apple-touch-icon"]')?.href || '',
        small: [...document.querySelectorAll('body *')].filter((e) => [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()) && parseFloat(getComputedStyle(e).fontSize) < 16).length,
        out: [...document.querySelectorAll('main *')].filter((e) => { const b = e.getBoundingClientRect(); return b.width && (b.right > innerWidth + 1 || b.left < -1); }).length,
        bans: document.querySelectorAll('script, form, input, iframe').length,
      }));
      if (r.wide || r.out) bad.push(`${nm}: на ${width} px что-то вылезает за край`);
      if (width === 320) return;
      if (r.lang !== c) bad.push(`${nm}: язык страницы «${r.lang}»`);
      if (!r.csp.includes("script-src 'none'") || !r.csp.includes("default-src 'self'") || r.bans) bad.push(`${nm}: нет правила безопасности`);
      if (!r.demo.includes('Thursday')) bad.push(`${nm}: нет полосы о демо-сайте`);
      for (const l of LANGS) if (!r.langs.includes(base + at(l, kind))) bad.push(`${nm}: переключатель не ведёт на ${at(l, kind)}`);
      if (r.icon !== base + 'images/apple-touch-icon.png') bad.push(`${nm}: нет иконки iPhone`);
      if (r.small) bad.push(`${nm}: есть текст мельче 16 px`);
    });
    for (const colorScheme of ['light', 'dark']) await withPage(nm, { colorScheme }, async (page) => {
      const low = await pale(page, 4.5);
      if (low.length) bad.push(`${nm} (${colorScheme}): бледный текст ${low.join(', ')}`);
      const dark = await page.evaluate(() => (getComputedStyle(document.body).backgroundColor.match(/\d+/g) || []).slice(0, 3).every((v) => v < 60));
      if (dark !== (colorScheme === 'dark')) bad.push(`${nm}: фон не меняется в тёмном режиме`);
      const total = await page.locator('a[href]').count();
      for (let i = 0; i < total; i++) {
        await page.keyboard.press('Tab');
        const ok = await page.evaluate(() => { const s = getComputedStyle(document.activeElement); return s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2; });
        if (!ok) { bad.push(`${nm} (${colorScheme}): не у каждой ссылки рамка при Tab`); break; }
      }
    });
    return bad;
  }));
  say(3, bad3);
} catch (e) {
  console.error('не удалось проверить: ' + String(e.message).split('\n')[0]);
  await browser.close();
  server.close();
  process.exit(2);
}

await browser.close();
server.close();
process.exit(result.every(Boolean) ? 0 : 1);
