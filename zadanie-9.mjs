// zadanie-9.mjs - проверка предикатов задания 9 (zadanie-9.md).
//
//   node zadanie-9.mjs index.html
//
// 1) в полном меню на 4 языках пометки V и GF стоят у блюд из таблицы, над меню
//    написано, что они значат; ссылка ведёт на страницу для печати своего языка:
//    без фото, две колонки, один лист, кнопка скачивает PDF; блюда, цены и
//    пометки на странице и внутри PDF те же, что на главной;
// 2) на 1280 px названия фирменных блюд в одну строку, полоса-предупреждение
//    по центру (решение архитектора 28.12.2026, раньше слева), над заголовками разделов одинаковые отступы; разделы появляются при
//    прокрутке, а без анимаций, при печати и в старом браузере видны сразу;
// 3) у всех 13 страниц иконка iPhone 180 x 180 с той же чашкой; в начале README
//    три значка, и число проверок в них настоящее.
// Печатает "ДА" или "НЕТ" по каждому. Возвращает 0, если все три ДА, иначе 1.
// Если браузер не запустился - возвращает 2.

import { existsSync, readFileSync } from 'node:fs';
import { inflateSync } from 'node:zlib';
import { dirname, resolve } from 'node:path';

const file = process.argv[2] || 'index.html';
const path = file.startsWith('/') ? file : process.cwd() + '/' + file;
const root = dirname(path);
const LANGS = ['en', 'ru', 'fr', 'es'];
const of = (c, name) => (c === 'en' ? resolve(root, name) : resolve(root, c, name));
const nameOf = (f) => f.slice(root.length + 1);
const PAGES = [...LANGS.flatMap((c) => ['index.html', 'legal.html', 'menu.html'].map((n) => of(c, n))), resolve(root, '404.html')];

// Таблица из zadanie-9.md: пометки по порядку блюд в меню (у напитков пусто)
const TAGS = [
  'V', 'V', 'V', 'V', //          омлет, овсянка, тост с авокадо, панкейки
  'V', 'V', 'V', 'V GF', //       суп, брускетта, хумус, картофель
  '', 'GF', 'GF', '', //          паста, курица, лосось, бургер
  'V', 'V', 'V', 'V', //          пирог, чизкейк, брауни, булочка
  '', '', '', '', '', '', //      напитки
];
const LEGEND = {
  en: ['V — vegetarian', 'GF — gluten-free'], ru: ['V — вегетарианское', 'GF — без глютена'],
  fr: ['V — végétarien', 'GF — sans gluten'], es: ['V — vegetariano', 'GF — sin gluten'],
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

const result = [];
const names = { 1: 'пометки, страница для печати и PDF', 2: 'строки, отступы и появление разделов', 3: 'иконка iPhone и значки README' };
const say = (n, bad) => {
  result.push(bad.length === 0);
  console.log(`${bad.length ? 'НЕТ:' : 'ДА: '} Предикат ${n}, ${names[n]}${bad.length ? ' - ' + bad.join('; ') : ''}`);
};

async function withPage(f, opts, fn) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, ...opts });
  try {
    const page = await ctx.newPage();
    if (f) await page.goto('file://' + f); // без файла - пустая страница
    return await fn(page);
  } finally { await ctx.close(); }
}

// Меню страницы: блюдо, пометки, цена, состав - и весь текст меню без пробелов
const readMenu = (page) => page.evaluate(() => {
  const t = (e) => (e ? e.textContent.replace(/\s+/g, ' ').trim() : '');
  const rows = [...document.querySelectorAll('.menu-list li')];
  return {
    items: rows.map((li) => [t(li.querySelector('.item > span')), [...li.querySelectorAll('.tag')].map(t).join(' '), t(li.querySelector('.price')), t(li.querySelector('.about'))].join(' | ')),
    tags: rows.map((li) => [...li.querySelectorAll('.tag')].map(t).join(' ')),
    raw: [...document.querySelectorAll('.menu-columns')].map((e) => e.textContent).join('').replace(/\s+/g, ''),
    note: [...document.querySelectorAll('.note')].map(t).join(' '),
    noteFirst: !!document.querySelector('.note') && !!document.querySelector('.menu-columns')
      && !!(document.querySelector('.note').compareDocumentPosition(document.querySelector('.menu-columns')) & Node.DOCUMENT_POSITION_FOLLOWING),
  };
});

// Текст внутри PDF, который напечатал Chromium: буквы там записаны номерами,
// а таблица «номер -> буква» лежит рядом с каждым шрифтом (ToUnicode)
function readPdf(f) {
  const bin = readFileSync(f).toString('latin1');
  const objs = new Map();
  for (const m of bin.matchAll(/(?:^|\n)(\d+) 0 obj\r?\n?([\s\S]*?)\r?\nendobj/g)) objs.set(m[1], m[2]);
  const stream = (body) => {
    const at = body.indexOf('stream');
    const len = Number((body.match(/\/Length (\d+)/) || [])[1]);
    const from = at + (body[at + 6] === '\r' ? 8 : 7);
    const data = Buffer.from(body.slice(from, from + len), 'latin1');
    return /\/FlateDecode/.test(body.slice(0, at)) ? inflateSync(data).toString('latin1') : data.toString('latin1');
  };
  const uni = (hex) => Buffer.from(hex, 'hex').swap16().toString('utf16le');
  const fontMap = (id) => {
    const map = new Map();
    const ref = ((objs.get(id) || '').match(/\/ToUnicode (\d+) 0 R/) || [])[1];
    if (!ref) return map;
    const cmap = stream(objs.get(ref));
    for (const b of cmap.matchAll(/beginbfchar([\s\S]*?)endbfchar/g))
      for (const m of b[1].matchAll(/<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>/g)) map.set(parseInt(m[1], 16), uni(m[2]));
    for (const b of cmap.matchAll(/beginbfrange([\s\S]*?)endbfrange/g))
      for (const m of b[1].matchAll(/<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>/g))
        for (let i = parseInt(m[1], 16), k = 0; i <= parseInt(m[2], 16); i++, k++)
          map.set(i, uni((parseInt(m[3], 16) + k).toString(16).padStart(m[3].length, '0')));
    return map;
  };
  const pages = [...objs.values()].filter((o) => /\/Type \/Page\b(?!s)/.test(o));
  let text = '';
  for (const p of pages) {
    const fonts = new Map();
    const res = (p.match(/\/Font\s*<<([\s\S]*?)>>/) || [])[1] || '';
    for (const m of res.matchAll(/\/(\w+) (\d+) 0 R/g)) fonts.set(m[1], fontMap(m[2]));
    let cur = new Map();
    const body = stream(objs.get((p.match(/\/Contents (\d+) 0 R/) || [])[1]));
    for (const m of body.matchAll(/\/(\w+) [\d.]+ Tf|<([0-9A-Fa-f]+)>/g)) {
      if (m[1]) cur = fonts.get(m[1]) || new Map();
      else for (const g of m[2].match(/.{4}/g) || []) text += cur.get(parseInt(g, 16)) ?? '';
    }
  }
  // NFKC разбирает слитные «ﬁ» и «ﬀ» на обычные буквы
  return { pages: pages.length, text: text.normalize('NFKC').replace(/\s+/g, ''), images: /\/Subtype \/Image/.test(bin) };
}

try {
  // ---------- Предикат 1 ----------
  const p1 = await Promise.all(LANGS.map(async (c) => {
    const bad = [], f = of(c, 'index.html'), mf = of(c, 'menu.html'), pf = of(c, 'menu.pdf');
    const [nm, mn, pn] = [f, mf, pf].map(nameOf);
    const main = await withPage(f, {}, async (page) => ({
      ...(await readMenu(page)),
      link: await page.evaluate(() => [...document.querySelectorAll('#menu a')].map((a) => decodeURI(a.href))),
    }));
    if (main.tags.length !== TAGS.length) bad.push(`${nm}: в меню ${main.tags.length} позиций, а в таблице ${TAGS.length}`);
    main.tags.forEach((t, i) => { if (t !== TAGS[i]) bad.push(`${nm}: у «${main.items[i].split(' | ')[0]}» пометки «${t}», а нужны «${TAGS[i]}»`); });
    for (const l of LEGEND[c]) if (!main.note.includes(l) || !main.noteFirst) bad.push(`${nm}: над меню не написано «${l}»`);
    if (!main.link.includes('file://' + mf)) bad.push(`${nm}: рядом с меню нет ссылки на ${mn}`);
    if (!existsSync(mf)) return [...bad, 'нет страницы ' + mn];

    await withPage(mf, {}, async (page) => {
      const menu = await readMenu(page);
      if (menu.items.join('\n') !== main.items.join('\n')) bad.push(`${mn}: блюда, цены или пометки не те, что на главной - запусти python3 perevod.py`);
      for (const l of LEGEND[c]) if (!menu.note.includes(l)) bad.push(`${mn}: не написано «${l}»`);
      const r = await page.evaluate(() => ({
        imgs: document.querySelectorAll('img, picture, video').length, lang: document.documentElement.lang,
        langs: [...document.querySelectorAll('nav.lang a')].map((a) => decodeURI(a.href)),
      }));
      if (r.imgs) bad.push(`${mn}: есть фото`);
      if (r.lang !== c) bad.push(`${mn}: язык страницы «${r.lang}»`);
      for (const l of LANGS) if (!r.langs.includes('file://' + of(l, 'menu.html'))) bad.push(`${mn}: переключатель не ведёт на ${nameOf(of(l, 'menu.html'))}`);
      // Как на бумаге Letter: ширина листа без полей
      await page.setViewportSize({ width: 695, height: 950 });
      await page.emulateMedia({ media: 'print' });
      const col = await page.evaluate(() => {
        const b = (s) => document.querySelector(s).getBoundingClientRect();
        return { two: b('#starters').left >= b('#breakfast').right && Math.abs(b('#starters').top - b('#breakfast').top) < 2, button: b('.button').height > 0 };
      });
      if (!col.two) bad.push(`${mn}: на бумаге меню не в две колонки`);
      if (col.button) bad.push(`${mn}: кнопка печатается на бумаге`);
      await page.emulateMedia({ media: null }); // обычная печать, как Ctrl+P
      const now = (await page.pdf({ preferCSSPageSize: true })).toString('latin1').match(/\/Type \/Page\b(?!s)/g) || [];
      if (now.length !== 1) bad.push(`${mn}: печатается на ${now.length} листах, а нужен один`);
      // Настоящее нажатие на кнопку: файл должен скачаться
      if (!existsSync(pf)) return;
      const button = page.locator('a.button[href$=".pdf"][download]');
      if (await button.count() !== 1) { bad.push(`${mn}: нет кнопки «Скачать PDF»`); return; }
      const [got] = await Promise.all([page.waitForEvent('download', { timeout: 5000 }).catch(() => null), button.click()]);
      if (!got) bad.push(`${mn}: кнопка не скачивает PDF`);
      else if (!readFileSync(await got.path()).equals(readFileSync(pf))) bad.push(`${mn}: кнопка скачивает не ${pn}`);
    });
    if (!existsSync(pf)) return [...bad, `нет файла ${pn} - запусти node pechat.mjs`];
    const pdf = readPdf(pf);
    if (pdf.pages !== 1) bad.push(`${pn}: листов ${pdf.pages}, а нужен один`);
    if (pdf.images) bad.push(`${pn}: внутри есть фото`);
    if (!pdf.text.includes(main.raw.normalize('NFKC'))) bad.push(`${pn}: меню не то, что на главной - запусти node pechat.mjs`);
    return bad;
  }));
  say(1, p1.flat());

  // ---------- Предикат 2 ----------
  const p2 = await Promise.all(LANGS.map(async (c) => {
    const bad = [], f = of(c, 'index.html'), nm = nameOf(f);
    // Без анимаций: всё видно сразу, и можно мерить строки и отступы
    await withPage(f, { reducedMotion: 'reduce' }, async (page) => {
      const r = await page.evaluate(() => {
        const lines = (el) => { const q = document.createRange(); q.selectNodeContents(el); return new Set([...q.getClientRects()].filter((b) => b.width > 0).map((b) => Math.round(b.top))).size; };
        const secs = [...document.querySelectorAll('main > section')];
        // низ последнего видимого текста или фото раздела
        const low = (s) => Math.max(...[...s.querySelectorAll('p, li, img, dd, h3')].map((e) => e.getBoundingClientRect().bottom));
        const demo = document.querySelector('.demo'), q = document.createRange();
        q.selectNodeContents(demo);
        return {
          names: [...document.querySelectorAll('.dish h3 > span:first-child')].map((e) => [e.textContent, lines(e)]),
          gaps: secs.map((s, i) => Math.round(s.querySelector('h2').getBoundingClientRect().top - (i ? low(secs[i - 1]) : document.querySelector('.hero').getBoundingClientRect().bottom))),
          hidden: secs.filter((s) => getComputedStyle(s).opacity !== '1').length,
          align: getComputedStyle(demo).textAlign,
          shift: Math.round((q.getBoundingClientRect().left + q.getBoundingClientRect().right) / 2 - (demo.getBoundingClientRect().left + demo.getBoundingClientRect().right) / 2),
        };
      });
      if (r.names.length !== 4) bad.push(`${nm}: фирменных блюд ${r.names.length}`);
      for (const [n, k] of r.names) if (k !== 1) bad.push(`${nm}: «${n}» в ${k} строки`);
      if (Math.max(...r.gaps) - Math.min(...r.gaps) > 1) bad.push(`${nm}: отступы над заголовками разные (${r.gaps.join(', ')} px)`);
      if (r.hidden) bad.push(`${nm}: анимации убраны, а разделы всё равно скрыты`);
      if (r.align !== 'center' || Math.abs(r.shift) > 1) bad.push(`${nm}: полоса-предупреждение не по центру`);
    });
    // С анимациями: раздел внизу скрыт, при прокрутке проявляется постепенно
    await withPage(f, { reducedMotion: 'no-preference' }, async (page) => {
      const look = (px) => page.evaluate(async (px) => {
        document.documentElement.style.scrollBehavior = 'auto';
        const out = [];
        for (const s of document.querySelectorAll('main > section')) {
          scrollTo(0, 0);
          let y = 0;
          for (let e = s; e; e = e.offsetParent) y += e.offsetTop;
          scrollTo(0, y - innerHeight + px); // верх раздела на px выше нижнего края экрана
          await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
          out.push(Number(getComputedStyle(s).opacity));
        }
        return out;
      }, px);
      const [before, middle, after] = [await look(-10), await look(100), await look(260)];
      // первый раздел может быть виден сразу под первым экраном - ему хватает «видно в конце»
      if (before.slice(1).some((o) => o > 0.05) || middle.slice(1).some((o) => o < 0.2 || o > 0.8)) bad.push(`${nm}: разделы не проявляются плавно (${before} -> ${middle})`);
      if (after.some((o) => o !== 1)) bad.push(`${nm}: после прокрутки раздел не виден полностью (${after})`);
      await page.evaluate(() => scrollTo(0, 0));
      await page.emulateMedia({ media: 'print' });
      if (await page.evaluate(() => [...document.querySelectorAll('main > section')].some((s) => getComputedStyle(s).opacity !== '1'))) bad.push(`${nm}: при печати разделы скрыты`);
      await page.emulateMedia({ media: 'screen' });
      // Старый браузер не знает animation-timeline: правило должно быть внутри @supports
      const naked = await page.evaluate(() => {
        const found = [];
        const walk = (rules, safe) => { for (const r of rules) {
          const s = safe || (r instanceof CSSSupportsRule && /animation-timeline/.test(r.conditionText));
          if (r.style && r.style.animationName && r.style.animationName !== 'none' && !s) found.push(r.selectorText);
          if (r.cssRules && !(r instanceof CSSKeyframesRule)) walk(r.cssRules, s);
        } };
        for (const s of document.styleSheets) walk(s.cssRules, false);
        return found;
      });
      if (naked.length) bad.push(`${nm}: в старом браузере анимация сработает сама по себе (${naked.join(', ')})`);
    });
    return bad;
  }));
  // На остальных страницах полоса тоже по центру
  const bands = await Promise.all(PAGES.filter((f) => !f.endsWith('index.html') && existsSync(f)).map((f) => withPage(f, {}, (page) =>
    page.evaluate(() => [...document.querySelectorAll('.demo')].every((d) => getComputedStyle(d).textAlign === 'center'))
      .then((ok) => (ok ? [] : [`${nameOf(f)}: полоса-предупреждение не по центру`])))));
  say(2, [...p2, ...bands].flat());

  // ---------- Предикат 3 ----------
  const bad3 = [];
  const icon = resolve(root, 'images/apple-touch-icon.png');
  for (const f of PAGES) {
    if (!existsSync(f)) { bad3.push('нет страницы ' + nameOf(f)); continue; }
    const href = (readFileSync(f, 'utf8').match(/<link rel="apple-touch-icon" href="([^"]+)"/) || [])[1];
    if (!href) { bad3.push(`${nameOf(f)}: нет иконки для iPhone`); continue; }
    // на 404 путь от корня сайта: /имя-репозитория/images/...
    const at = href.startsWith('/') ? resolve(root, href.replace(/^\/[^/]+\//, '')) : resolve(dirname(f), href);
    if (at !== icon) bad3.push(`${nameOf(f)}: иконка iPhone ведёт не туда (${href})`);
  }
  if (!existsSync(icon)) bad3.push('нет файла images/apple-touch-icon.png');
  else {
    // Сравниваем точка в точку с рисунком из вкладки; углы не считаем: их скругляет iPhone
    const d = await withPage(null, {}, (page) => page.evaluate(async ([png, svg]) => {
      const draw = async (src) => {
        const i = new Image(); i.src = src; await i.decode();
        const c = document.createElement('canvas'); c.width = c.height = 180;
        const x = c.getContext('2d'); x.drawImage(i, 0, 0, 180, 180);
        return { w: i.naturalWidth, h: i.naturalHeight, d: x.getImageData(0, 0, 180, 180).data };
      };
      const a = await draw(png), b = await draw(svg);
      let diff = 0, clear = 0;
      for (let y = 0; y < 180; y++) for (let x = 0; x < 180; x++) {
        const k = (y * 180 + x) * 4;
        if (a.d[k + 3] < 255) clear++;
        if ((x < 40 || x > 139) && (y < 40 || y > 139) && b.d[k + 3] < 255) continue;
        if (Math.abs(a.d[k] - b.d[k]) > 60) diff++;
      }
      return { w: a.w, h: a.h, diff, clear };
    }, ['data:image/png;base64,' + readFileSync(icon).toString('base64'),
      'data:image/svg+xml;base64,' + Buffer.from(readFileSync(resolve(root, 'images/icon.svg'), 'utf8').replace('<svg ', '<svg width="180" height="180" ')).toString('base64')]).catch((e) => ({ err: String(e.message).split('\n')[0] })));
    if (d.err) bad3.push('не удалось сравнить иконки: ' + d.err);
    else {
      if (d.w !== 180 || d.h !== 180) bad3.push(`иконка iPhone ${d.w} x ${d.h}, а нужна 180 x 180`);
      if (d.clear) bad3.push('у иконки iPhone прозрачные углы: на экране они станут чёрными');
      if (d.diff > 300) bad3.push('на иконке iPhone не та чашка, что во вкладке - запусти node ikonka.mjs');
    }
  }
  // Значки README: в файле, до первого раздела «## »
  const top = readFileSync(resolve(root, 'README.md'), 'utf8').split(/^## /m)[0];
  const sh = readFileSync(resolve(root, 'check.sh'), 'utf8');
  const count = (sh.match(/^# \d+\. /gm) || []).length;
  for (const want of ['4 languages', 'No JavaScript', `Checks: ${count}/${count}`]) {
    const b = [...top.matchAll(/!\[([^\]]+)\]\(([^)]+)\)/g)].find((m) => m[1] === want);
    if (!b) { bad3.push(`в начале README нет значка «${want}»`); continue; }
    const svg = resolve(root, b[2]);
    if (!existsSync(svg)) bad3.push(`нет файла значка ${b[2]}`);
    else if (!readFileSync(svg, 'utf8').replace(/<title>.*?<\/title>/s, '').replace(/<[^>]+>/g, '').includes(want)) bad3.push(`на картинке ${b[2]} написано не «${want}»`);
  }
  say(3, bad3);
} catch (e) {
  console.error('не удалось проверить: ' + String(e.message).split('\n')[0]);
  await browser.close();
  process.exit(2);
}

await browser.close();
process.exit(result.every(Boolean) ? 0 : 1);
