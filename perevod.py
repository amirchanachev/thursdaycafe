#!/usr/bin/env python3
"""Собирает русские, французские и испанские страницы из английских.

    python3 perevod.py

Сначала копирует меню из index.html в menu.html (страница для печати), чтобы
блюда, цены и пометки были одни и те же. Потом берёт index.html, legal.html,
menu.html, recipe.html и how.html, заменяет в них каждую английскую фразу
переводом и пишет ru/, fr/, es/ (те же пять страниц в каждой папке).
После изменений в меню запусти ещё node pechat.mjs: он обновит PDF.
Если какой-то английской фразы больше нет (её поменяли), скрипт
останавливается и называет её: тогда поправь фразу и переводы здесь
и запусти снова.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = "https://amirchanachev.github.io/thursdaycafe/"
LANGS = ["en", "ru", "fr", "es"]

# Английская фраза -> (русский, французский, испанский)
T = {
    # Заголовок вкладки, описание, превью
    "Thursday — cafe in Portland (demo site)": (
        "Thursday — кафе в Портленде (демо-сайт)",
        "Thursday — café à Portland (site de démonstration)",
        "Thursday — café en Portland (sitio de demostración)"),
    "Demo website of Thursday, a fictional cafe made for a portfolio. Breakfast, mains and coffee, every day.": (
        "Демо-сайт Thursday — вымышленного кафе, сделанного для портфолио. Завтраки, горячее и кофе каждый день.",
        "Site de démonstration de Thursday, un café fictif créé pour un portfolio. Petits-déjeuners, plats et café, tous les jours.",
        "Sitio de demostración de Thursday, un café ficticio creado para un portafolio. Desayunos, platos principales y café, todos los días."),
    'content="Thursday (demo site)"': (
        'content="Thursday (демо-сайт)"',
        'content="Thursday (site de démonstration)"',
        'content="Thursday (sitio de demostración)"'),
    "Demo website of a fictional cafe made for a portfolio. Breakfast, mains and coffee, every day.": (
        "Демо-сайт вымышленного кафе, сделанный для портфолио. Завтраки, горячее и кофе каждый день.",
        "Site de démonstration d’un café fictif créé pour un portfolio. Petits-déjeuners, plats et café, tous les jours.",
        "Sitio de demostración de un café ficticio creado para un portafolio. Desayunos, platos principales y café, todos los días."),
    "Thursday, a demo cafe website: food on a wooden table": (
        "Thursday, демо-сайт кафе: еда на деревянном столе",
        "Thursday, site de démonstration d’un café : plats sur une table en bois",
        "Thursday, sitio de demostración de un café: platos sobre una mesa de madera"),

    # Полоса о демо-сайте и подписи для экранного чтеца
    "Demo website for a portfolio. Thursday is a fictional cafe: the address and phone number are made up.": (
        "Демо-сайт для портфолио. Thursday — вымышленное кафе: адрес и номер телефона придуманы.",
        "Site de démonstration pour un portfolio. Thursday est un café fictif : l’adresse et le numéro de téléphone sont inventés.",
        "Sitio de demostración para un portafolio. Thursday es un café ficticio: la dirección y el número de teléfono son inventados."),
    'aria-label="Language"': ('aria-label="Язык"', 'aria-label="Langue"', 'aria-label="Idioma"'),
    'aria-label="Menu sections"': ('aria-label="Разделы меню"', 'aria-label="Rubriques du menu"', 'aria-label="Secciones del menú"'),

    # Первый экран
    "Plates of food on a wooden table, seen from above": (
        "Тарелки с едой на деревянном столе, вид сверху",
        "Assiettes sur une table en bois, vues d’en haut",
        "Platos de comida sobre una mesa de madera, vistos desde arriba"),
    "Breakfast, mains and coffee, every day": (
        "Завтраки, горячее и кофе каждый день",
        "Petits-déjeuners, plats et café, tous les jours",
        "Desayunos, platos principales y café, todos los días"),
    "Every day, 9 AM – 9 PM": (
        "Каждый день, 9:00–21:00",
        "Tous les jours, de 9 h à 21 h",
        "Todos los días, de 9:00 a 21:00"),
    ">Menu<": (">Меню<", ">Menu<", ">Menú<"),
    ">Call<": (">Позвонить<", ">Appeler<", ">Llamar<"),

    # Фирменные блюда
    "Four signature dishes": ("Четыре фирменных блюда", "Quatre plats signature", "Cuatro platos de la casa"),
    "Omelette with salad and toast on a plate": (
        "Омлет с салатом и тостом на тарелке",
        "Omelette avec salade et pain grillé dans une assiette",
        "Tortilla con ensalada y pan tostado en un plato"),
    "Bowl of pumpkin soup with feta and pumpkin seeds": (
        "Тарелка тыквенного супа с фетой и тыквенными семечками",
        "Bol de soupe de potiron avec feta et graines de courge",
        "Cuenco de sopa de calabaza con feta y pipas de calabaza"),
    "Tagliatelle with mushrooms and herbs": (
        "Тальятелле с грибами и зеленью",
        "Tagliatelles aux champignons et aux herbes",
        "Tallarines con champiñones y hierbas"),
    "Slice of apple pie next to an apple": (
        "Кусок яблочного пирога рядом с яблоком",
        "Part de tarte aux pommes à côté d’une pomme",
        "Porción de tarta de manzana junto a una manzana"),

    # Разделы меню: в кнопках и в заголовках
    ">Breakfast<": (">Завтраки<", ">Petit-déjeuner<", ">Desayunos<"),
    ">Starters<": (">Закуски<", ">Entrées<", ">Entrantes<"),
    ">Mains<": (">Горячее<", ">Plats<", ">Platos principales<"),
    ">Desserts<": (">Десерты<", ">Desserts<", ">Postres<"),
    ">Drinks<": (">Напитки<", ">Boissons<", ">Bebidas<"),
    " — vegetarian<": (" — вегетарианское<", " — végétarien<", " — vegetariano<"),
    " — gluten-free<": (" — без глютена<", " — sans gluten<", " — sin gluten<"),
    ">Menu to print or save as PDF<": (
        ">Меню для печати и в PDF<",
        ">Menu à imprimer ou en PDF<",
        ">Menú para imprimir o en PDF<"),
    "★ — signature dish": ("★ — фирменное блюдо", "★ — plat signature", "★ — plato de la casa"),

    # Названия блюд (в карточках и в меню)
    "Cheese &amp; Herb Omelette</span>": ("Омлет с сыром и зеленью</span>", "Omelette au fromage et aux herbes</span>", "Tortilla de queso y hierbas</span>"),
    "Pumpkin Soup</span>": ("Тыквенный суп</span>", "Soupe de potiron</span>", "Sopa de calabaza</span>"),
    "Mushroom Pasta</span>": ("Паста с грибами</span>", "Pâtes aux champignons</span>", "Pasta con champiñones</span>"),
    "Apple Pie</span>": ("Яблочный пирог</span>", "Tarte aux pommes</span>", "Tarta de manzana</span>"),
    "Oatmeal with Berries</span>": ("Овсянка с ягодами</span>", "Porridge aux fruits rouges</span>", "Avena con frutos rojos</span>"),
    "Avocado Toast</span>": ("Тост с авокадо</span>", "Tartine à l’avocat</span>", "Tostada de aguacate</span>"),
    "<span>Pancakes</span>": ("<span>Панкейки</span>", "<span>Pancakes</span>", "<span>Tortitas</span>"),
    "Tomato Bruschetta</span>": ("Брускетта с помидорами</span>", "Bruschetta à la tomate</span>", "Bruschetta de tomate</span>"),
    "Hummus &amp; Flatbread</span>": ("Хумус с лепёшкой</span>", "Houmous et pain plat</span>", "Hummus con pan plano</span>"),
    "Roasted Potatoes</span>": ("Запечённый картофель</span>", "Pommes de terre rôties</span>", "Patatas asadas</span>"),
    "Roast Chicken</span>": ("Запечённая курица</span>", "Poulet rôti</span>", "Pollo asado</span>"),
    "Grilled Salmon</span>": ("Лосось на гриле</span>", "Saumon grillé</span>", "Salmón a la parrilla</span>"),
    "Thursday Burger</span>": ("Бургер Thursday</span>", "Burger Thursday</span>", "Hamburguesa Thursday</span>"),
    "<span>Cheesecake</span>": ("<span>Чизкейк</span>", "<span>Cheesecake</span>", "<span>Tarta de queso</span>"),
    "Chocolate Brownie</span>": ("Шоколадный брауни</span>", "Brownie au chocolat</span>", "Brownie de chocolate</span>"),
    "Cinnamon Roll</span>": ("Булочка с корицей</span>", "Roulé à la cannelle</span>", "Rollo de canela</span>"),
    "<span>Espresso</span>": ("<span>Эспрессо</span>", "<span>Expresso</span>", "<span>Café expreso</span>"),
    "Filter Coffee</span>": ("Фильтр-кофе</span>", "Café filtre</span>", "Café de filtro</span>"),
    "<span>Cappuccino</span>": ("<span>Капучино</span>", "<span>Cappuccino</span>", "<span>Capuchino</span>"),
    "Hot Chocolate</span>": ("Горячий шоколад</span>", "Chocolat chaud</span>", "Chocolate caliente</span>"),
    "Black or Green Tea</span>": ("Чёрный или зелёный чай</span>", "Thé noir ou vert</span>", "Té negro o verde</span>"),
    "Homemade Lemonade</span>": ("Домашний лимонад</span>", "Limonade maison</span>", "Limonada casera</span>"),

    # Состав: в карточках с большой буквы, в меню с маленькой (см. SOSTAV ниже)

    # Как нас найти
    "Cafe room with a long wooden table by a large window": (
        "Зал кафе с длинным деревянным столом у большого окна",
        "Salle du café avec une longue table en bois près d’une grande fenêtre",
        "Sala del café con una mesa larga de madera junto a un gran ventanal"),
    ">Recipe: bake our apple pie at home<": (
        ">Рецепт: наш яблочный пирог дома<",
        ">Recette : notre tarte aux pommes à la maison<",
        ">Receta: nuestra tarta de manzana en casa<"),
    ">How this site was made<": (">Как сделан этот сайт<", ">Comment ce site a été fait<", ">Cómo se hizo este sitio<"),
    ">Visit us<": (">Приходите к нам<", ">Venez nous voir<", ">Visítanos<"),
    "<dt>Address</dt>": ("<dt>Адрес</dt>", "<dt>Adresse</dt>", "<dt>Dirección</dt>"),
    "<dt>Hours</dt>": ("<dt>Часы работы</dt>", "<dt>Horaires</dt>", "<dt>Horario</dt>"),
    "<dt>Phone</dt>": ("<dt>Телефон</dt>", "<dt>Téléphone</dt>", "<dt>Teléfono</dt>"),
    "<dt>Email</dt>": ("<dt>Почта</dt>", "<dt>E-mail</dt>", "<dt>Correo</dt>"),
    "OR 97205, USA": ("OR 97205, США", "OR 97205, États-Unis", "OR 97205, EE. UU."),

    # Подвал
    "<strong>This is a demo website made for a portfolio.</strong> Thursday is a fictional cafe. The address and phone number are made up and do not belong to a real business. Any match with a real place is accidental.": (
        "<strong>Это демо-сайт, сделанный для портфолио.</strong> Thursday — вымышленное кафе. Адрес и номер телефона придуманы и не принадлежат настоящему заведению. Любое совпадение с реальным местом случайно.",
        "<strong>Ceci est un site de démonstration créé pour un portfolio.</strong> Thursday est un café fictif. L’adresse et le numéro de téléphone sont inventés et n’appartiennent à aucun établissement réel. Toute ressemblance avec un lieu existant est fortuite.",
        "<strong>Este es un sitio de demostración creado para un portafolio.</strong> Thursday es un café ficticio. La dirección y el número de teléfono son inventados y no pertenecen a ningún negocio real. Cualquier parecido con un lugar real es pura coincidencia."),
    "Photos from Unsplash:": ("Фото с Unsplash:", "Photos d’Unsplash :", "Fotos de Unsplash:"),
    '<a href="legal.html">Privacy &amp; Terms</a>': (
        '<a href="legal.html">Конфиденциальность и условия</a>',
        '<a href="legal.html">Confidentialité et conditions</a>',
        '<a href="legal.html">Privacidad y condiciones</a>'),

    # О кафе
    ">About us<": (">О нас<", ">Notre histoire<", ">Sobre nosotros<"),
    "Thursday began as a supper club. Every Thursday a few friends cooked dinner for the neighbours in a tiny kitchen on Linden Street, and every week the table got longer.": (
        "Thursday по-английски значит «четверг». Всё началось с ужинов: каждый четверг несколько друзей готовили для соседей на крошечной кухне на Linden Street, и с каждой неделей стол становился всё длиннее.",
        "Thursday veut dire « jeudi » en anglais. Tout a commencé par des dîners : chaque jeudi, quelques amis cuisinaient pour les voisins dans une minuscule cuisine de Linden Street, et chaque semaine la table s’allongeait.",
        "Thursday significa «jueves» en inglés. Todo empezó con unas cenas: cada jueves, unos amigos cocinaban para los vecinos en una cocina diminuta de Linden Street, y cada semana la mesa se hacía más larga."),
    "Soon people started asking when the next Thursday was. So we opened a cafe where every day feels like one: the hardest part of the week is behind you, and the weekend is almost here.": (
        "Скоро люди начали спрашивать, когда следующий четверг. Тогда мы открыли кафе, где каждый день похож на четверг: самая трудная часть недели позади, а выходные уже совсем близко.",
        "Bientôt, les gens ont commencé à demander quand aurait lieu le prochain jeudi. Alors nous avons ouvert un café où chaque jour ressemble à un jeudi : le plus dur de la semaine est derrière vous, et le week-end est presque là.",
        "Pronto la gente empezó a preguntar cuándo sería el próximo jueves. Así que abrimos un café donde cada día se parece a un jueves: lo más difícil de la semana ya ha pasado y el fin de semana está a la vuelta de la esquina."),
    "We cook simple food, bake every morning and keep the coffee coming from 9 AM to 9 PM.": (
        "Мы готовим простую еду, каждое утро печём и варим кофе с 9:00 до 21:00.",
        "Nous cuisinons simplement, nous faisons de la pâtisserie chaque matin et nous servons du café de 9 h à 21 h.",
        "Cocinamos comida sencilla, horneamos cada mañana y servimos café de 9:00 a 21:00."),
    "Barista behind a counter with fresh pastries in a glass case": (
        "Бариста за стойкой со свежей выпечкой в витрине",
        "Barista derrière un comptoir avec des viennoiseries dans une vitrine",
        "Barista detrás de una barra con bollería recién hecha en una vitrina"),

    # Галерея
    ">A day at Thursday<": (">Один день в Thursday<", ">Une journée chez Thursday<", ">Un día en Thursday<"),
    'aria-label="Photos of the cafe"': (
        'aria-label="Фото кафе"', 'aria-label="Photos du café"', 'aria-label="Fotos del café"'),
    "Cappuccino with a leaf drawn in the foam on a round wooden table": (
        "Капучино с листиком на пенке на круглом деревянном столе",
        "Cappuccino avec une feuille dessinée dans la mousse sur une table ronde en bois",
        "Capuchino con una hoja dibujada en la espuma sobre una mesa redonda de madera"),
    "Fresh croissants piled on a tray at the counter": (
        "Свежие круассаны горкой на подносе у прилавка",
        "Croissants frais empilés sur un plateau au comptoir",
        "Cruasanes recién hechos apilados en una bandeja en el mostrador"),
    "Coffee pouring into a white cup on a tray": (
        "Кофе льётся в белую чашку на подносе",
        "Du café coule dans une tasse blanche sur un plateau",
        "Café cayendo en una taza blanca sobre una bandeja"),
    "Stack of pancakes with blueberries next to a glass of orange juice": (
        "Стопка панкейков с черникой рядом со стаканом апельсинового сока",
        "Pile de pancakes aux myrtilles à côté d’un verre de jus d’orange",
        "Pila de tortitas con arándanos junto a un vaso de zumo de naranja"),
    "Cafe counter with hanging light bulbs and wooden tables": (
        "Стойка кафе с лампочками под потолком и деревянными столами",
        "Comptoir du café avec des ampoules suspendues et des tables en bois",
        "Barra del café con bombillas colgantes y mesas de madera"),
    "Long table set with candles and shared plates for dinner": (
        "Длинный стол, накрытый к ужину, со свечами и общими блюдами",
        "Longue table dressée pour le dîner avec des bougies et des plats à partager",
        "Mesa larga preparada para la cena con velas y platos para compartir"),
}

# Состав блюд: в меню с маленькой буквы, в карточках фирменных блюд с большой
SOSTAV = {
    "three eggs, feta, dill, toast": ("три яйца, фета, укроп, тост", "trois œufs, feta, aneth, pain grillé", "tres huevos, feta, eneldo, pan tostado"),
    "pumpkin, cream, seeds, croutons": ("тыква, сливки, семечки, гренки", "potiron, crème, graines, croûtons", "calabaza, nata, semillas, picatostes"),
    "tagliatelle, mushrooms, cream, parmesan": ("тальятелле, грибы, сливки, пармезан", "tagliatelles, champignons, crème, parmesan", "tallarines, champiñones, nata, parmesano"),
    "apples, cinnamon, vanilla ice cream": ("яблоки, корица, ванильное мороженое", "pommes, cannelle, glace à la vanille", "manzanas, canela, helado de vainilla"),
    "oats, milk, berries, honey": ("овсяные хлопья, молоко, ягоды, мёд", "flocons d’avoine, lait, fruits rouges, miel", "copos de avena, leche, frutos rojos, miel"),
    "sourdough, avocado, poached egg": ("хлеб на закваске, авокадо, яйцо пашот", "pain au levain, avocat, œuf poché", "pan de masa madre, aguacate, huevo pochado"),
    "maple syrup, butter, berries": ("кленовый сироп, сливочное масло, ягоды", "sirop d’érable, beurre, fruits rouges", "sirope de arce, mantequilla, frutos rojos"),
    "toasted bread, tomatoes, basil": ("поджаренный хлеб, помидоры, базилик", "pain grillé, tomates, basilic", "pan tostado, tomates, albahaca"),
    "chickpeas, tahini, olive oil": ("нут, тахини, оливковое масло", "pois chiches, tahini, huile d’olive", "garbanzos, tahini, aceite de oliva"),
    "potatoes, rosemary, garlic sauce": ("картофель, розмарин, чесночный соус", "pommes de terre, romarin, sauce à l’ail", "patatas, romero, salsa de ajo"),
    "half chicken, potatoes, lemon": ("половина курицы, картофель, лимон", "demi-poulet, pommes de terre, citron", "medio pollo, patatas, limón"),
    "salmon, green beans, dill sauce": ("лосось, стручковая фасоль, соус с укропом", "saumon, haricots verts, sauce à l’aneth", "salmón, judías verdes, salsa de eneldo"),
    "beef, cheddar, pickles, fries": ("говядина, чеддер, маринованные огурцы, картофель фри", "bœuf, cheddar, cornichons, frites", "ternera, cheddar, pepinillos, patatas fritas"),
    "cream cheese, berry sauce": ("сливочный сыр, ягодный соус", "fromage frais, coulis de fruits rouges", "queso crema, salsa de frutos rojos"),
    "dark chocolate, walnuts": ("тёмный шоколад, грецкие орехи", "chocolat noir, noix", "chocolate negro, nueces"),
    "cinnamon, cream cheese icing": ("корица, глазурь из сливочного сыра", "cannelle, glaçage au fromage frais", "canela, glaseado de queso crema"),
}
# Фирменные блюда: у них состав есть ещё и в карточке, там с большой буквы
FIRMENNYE = ["three eggs, feta, dill, toast", "pumpkin, cream, seeds, croutons",
             "tagliatelle, mushrooms, cream, parmesan", "apples, cinnamon, vanilla ice cream"]
for en, tr in SOSTAV.items():
    T[">" + en + "<"] = tuple(">" + t + "<" for t in tr)
    if en in FIRMENNYE:
        T[">" + en[0].upper() + en[1:] + "<"] = tuple(">" + t[0].upper() + t[1:] + "<" for t in tr)

# Страница «Privacy & Terms»: общие с главной фразы берём из T
OBSHCHIE = [
    "Demo website for a portfolio. Thursday is a fictional cafe: the address and phone number are made up.",
    'content="Thursday (demo site)"',
    "Thursday, a demo cafe website: food on a wooden table",
    'aria-label="Language"',
]
TL = {k: T[k] for k in OBSHCHIE}
TL.update({
    "Privacy &amp; Terms — Thursday (demo site)": (
        "Конфиденциальность и условия — Thursday (демо-сайт)",
        "Confidentialité et conditions — Thursday (site de démonstration)",
        "Privacidad y condiciones — Thursday (sitio de demostración)"),
    "Privacy and terms of the Thursday demo website: it collects no data, uses no cookies and sells nothing.": (
        "Конфиденциальность и условия демо-сайта Thursday: он не собирает данных, не использует cookies и ничего не продаёт.",
        "Confidentialité et conditions du site de démonstration Thursday : il ne collecte aucune donnée, n’utilise pas de cookies et ne vend rien.",
        "Privacidad y condiciones del sitio de demostración Thursday: no recopila datos, no usa cookies y no vende nada."),
    "The Thursday demo website collects no data, uses no cookies and sells nothing.": (
        "Демо-сайт Thursday не собирает данных, не использует cookies и ничего не продаёт.",
        "Le site de démonstration Thursday ne collecte aucune donnée, n’utilise pas de cookies et ne vend rien.",
        "El sitio de demostración Thursday no recopila datos, no usa cookies y no vende nada."),
    "← Back to Thursday": ("← Назад к Thursday", "← Retour à Thursday", "← Volver a Thursday"),
    # &shy; - мягкий перенос: длинное слово переносится с дефисом, только если не влезает
    "<h1>Privacy &amp; Terms</h1>": ("<h1>Конфиденци&shy;альность и условия</h1>", "<h1>Confidentialité et conditions</h1>", "<h1>Privacidad y condiciones</h1>"),
    ">About this website<": (">Об этом сайте<", ">À propos de ce site<", ">Sobre este sitio<"),
    "This is a demo website made for a portfolio. Thursday is a fictional cafe. The address, phone number, email, menu and prices are made up and do not belong to a real business. Any match with a real place or person is accidental.": (
        "Это демо-сайт, сделанный для портфолио. Thursday — вымышленное кафе. Адрес, номер телефона, почта, меню и цены придуманы и не принадлежат настоящему заведению. Любое совпадение с реальным местом или человеком случайно.",
        "Ceci est un site de démonstration créé pour un portfolio. Thursday est un café fictif. L’adresse, le numéro de téléphone, l’e-mail, le menu et les prix sont inventés et n’appartiennent à aucun établissement réel. Toute ressemblance avec un lieu ou une personne existants est fortuite.",
        "Este es un sitio de demostración creado para un portafolio. Thursday es un café ficticio. La dirección, el número de teléfono, el correo, el menú y los precios son inventados y no pertenecen a ningún negocio real. Cualquier parecido con un lugar o una persona reales es pura coincidencia."),
    "<h2>Privacy</h2>": ("<h2>Конфиденци&shy;альность</h2>", "<h2>Confidentialité</h2>", "<h2>Privacidad</h2>"),
    "This website does not collect any personal data. In particular, it:": (
        "Этот сайт не собирает никаких личных данных. В частности, на нём:",
        "Ce site ne collecte aucune donnée personnelle. En particulier, il :",
        "Este sitio no recopila ningún dato personal. En concreto:"),
    "has no forms, sign-up or login, so you never type in anything;": (
        "нет форм, регистрации и входа, поэтому вы ничего не вводите;",
        "n’a ni formulaire, ni inscription, ni connexion : vous ne saisissez jamais rien ;",
        "no tiene formularios, registro ni inicio de sesión, así que nunca escribes nada;"),
    "sets no cookies and does not store anything in your browser;": (
        "нет cookies, и в вашем браузере ничего не сохраняется;",
        "ne dépose aucun cookie et ne stocke rien dans votre navigateur ;",
        "no usa cookies ni guarda nada en tu navegador;"),
    "uses no analytics, tracking, ads or social media buttons;": (
        "нет аналитики, слежки, рекламы и кнопок соцсетей;",
        "n’utilise ni outils d’analyse, ni suivi, ni publicité, ni boutons de réseaux sociaux ;",
        "no usa analítica, seguimiento, anuncios ni botones de redes sociales;"),
    "loads nothing from other websites: all text, pictures and styles come from this site.": (
        "ничего не загружается с других сайтов: все тексты, картинки и стили — с этого сайта.",
        "ne charge rien depuis d’autres sites : tous les textes, images et styles viennent de ce site.",
        "no carga nada de otros sitios: todos los textos, imágenes y estilos vienen de este sitio."),
    "Because there are no cookies, no cookie banner or cookie consent is needed.": (
        "Раз cookies нет, баннер о cookies и согласие на них не нужны.",
        "Comme il n’y a pas de cookies, aucun bandeau ni consentement aux cookies n’est nécessaire.",
        "Como no hay cookies, no hace falta ningún aviso ni consentimiento de cookies."),
    "<h2>Hosting</h2>": ("<h2>Хостинг</h2>", "<h2>Hébergement</h2>", "<h2>Alojamiento</h2>"),
    "The website is hosted on GitHub Pages. Like any web server, GitHub may keep technical logs of visits, such as your IP address, for security. This is described in the ": (
        "Сайт размещён на GitHub Pages. Как и любой веб-сервер, GitHub может хранить технические записи о посещениях, например ваш IP-адрес, ради безопасности. Об этом написано в ",
        "Le site est hébergé sur GitHub Pages. Comme tout serveur web, GitHub peut conserver des journaux techniques des visites, par exemple votre adresse IP, pour des raisons de sécurité. C’est expliqué dans la ",
        "El sitio está alojado en GitHub Pages. Como cualquier servidor web, GitHub puede guardar registros técnicos de las visitas, como tu dirección IP, por seguridad. Se explica en la "),
    ">GitHub Privacy Statement</a>. The author of this website does not see or use those logs.": (
        ">Заявлении GitHub о конфиденциальности</a> (на английском). Автор сайта эти записи не видит и не использует.",
        ">Déclaration de confidentialité de GitHub</a> (en anglais). L’auteur de ce site ne voit ni n’utilise ces journaux.",
        ">Declaración de privacidad de GitHub</a> (en inglés). El autor de este sitio no ve ni usa esos registros."),
    "<h2>Terms</h2>": ("<h2>Условия</h2>", "<h2>Conditions</h2>", "<h2>Condiciones</h2>"),
    "Nothing is sold on this website. You cannot order, pay or book a table here, so there are no payments and no refunds.": (
        "На сайте ничего не продаётся. Здесь нельзя заказать, оплатить или забронировать столик, поэтому нет ни оплаты, ни возврата денег.",
        "Rien n’est vendu sur ce site. On ne peut ni commander, ni payer, ni réserver une table ici : il n’y a donc ni paiement ni remboursement.",
        "En este sitio no se vende nada. Aquí no puedes pedir, pagar ni reservar mesa, así que no hay pagos ni reembolsos."),
    "The menu and prices are examples. They are not an offer.": (
        "Меню и цены — это примеры, а не предложение.",
        "Le menu et les prix sont des exemples, pas une offre.",
        "El menú y los precios son ejemplos, no una oferta."),
    "The phone link opens your phone app. The number is reserved for examples and does not reach a real cafe.": (
        "Ссылка с телефоном открывает приложение для звонков. Номер зарезервирован для примеров и не ведёт в настоящее кафе.",
        "Le lien du téléphone ouvre votre application d’appel. Le numéro est réservé aux exemples et ne mène à aucun vrai café.",
        "El enlace del teléfono abre tu aplicación de llamadas. El número está reservado para ejemplos y no llega a ninguna cafetería real."),
    "<h2>Photos</h2>": ("<h2>Фото</h2>", "<h2>Photos</h2>", "<h2>Fotos</h2>"),
    "All photos come from Unsplash and are used under the ": (
        "Все фото взяты с Unsplash и используются по лицензии ",
        "Toutes les photos viennent d’Unsplash et sont utilisées sous la ",
        "Todas las fotos vienen de Unsplash y se usan bajo la "),
    ">Unsplash License</a>, which allows free use. Authors:": (
        ">Unsplash License</a>, она разрешает свободное использование. Авторы:",
        ">Unsplash License</a>, qui en permet l’usage libre. Auteurs :",
        ">Unsplash License</a>, que permite usarlas libremente. Autores:"),
    "This page explains how this demo website works. It is not legal advice.": (
        "Эта страница объясняет, как устроен этот демо-сайт. Это не юридическая консультация.",
        "Cette page explique le fonctionnement de ce site de démonstration. Ce n’est pas un conseil juridique.",
        "Esta página explica cómo funciona este sitio de demostración. No es asesoramiento legal."),
})

# Страница меню для печати: всё меню берём из T, своих фраз мало
TM_SVOI = {
    "Menu to print — Thursday (demo site)": (
        "Меню для печати — Thursday (демо-сайт)",
        "Menu à imprimer — Thursday (site de démonstration)",
        "Menú para imprimir — Thursday (sitio de demostración)"),
    "The menu of Thursday, a fictional cafe, on one sheet: print it or save it as a PDF.": (
        "Меню вымышленного кафе Thursday на одном листе: распечатайте или сохраните в PDF.",
        "Le menu de Thursday, un café fictif, sur une seule page : à imprimer ou à enregistrer en PDF.",
        "El menú de Thursday, un café ficticio, en una sola hoja: para imprimir o guardar en PDF."),
    "← Back to Thursday": TL["← Back to Thursday"],
    ">Download PDF<": (">Скачать PDF<", ">Télécharger le PDF<", ">Descargar PDF<"),
    'download="thursday-menu.pdf"': (
        'download="thursday-menu-ru.pdf"', 'download="thursday-menu-fr.pdf"', 'download="thursday-menu-es.pdf"'),
}

# Страница с рецептом яблочного пирога
TR = {k: T[k] for k in OBSHCHIE}
TR["← Back to Thursday"] = TL["← Back to Thursday"]
TR["Slice of apple pie next to an apple"] = T["Slice of apple pie next to an apple"]
TR.update({
    "Apple pie recipe — Thursday (demo site)": (
        "Рецепт яблочного пирога — Thursday (демо-сайт)",
        "Recette de tarte aux pommes — Thursday (site de démonstration)",
        "Receta de tarta de manzana — Thursday (sitio de demostración)"),
    "A classic apple pie for 8 slices: ingredients, five steps, and a version that prints on one sheet.": (
        "Обычный яблочный пирог на 8 кусков: продукты, пять шагов и версия для печати на одном листе.",
        "Une tarte aux pommes classique pour 8 parts : ingrédients, cinq étapes et une version à imprimer sur une seule page.",
        "Una tarta de manzana clásica de 8 porciones: ingredientes, cinco pasos y una versión que se imprime en una hoja."),
    ">Apple pie at home<": (
        ">Яблочный пирог дома<",
        ">La tarte aux pommes maison<",
        ">Tarta de manzana en casa<"),
    "Our signature dessert, for 8 slices. To print the recipe on one sheet, press Ctrl+P.": (
        "Наш фирменный десерт, на 8 кусков. Чтобы напечатать рецепт на одном листе, нажмите Ctrl+P.",
        "Notre dessert signature, pour 8 parts. Pour imprimer la recette sur une seule page, appuyez sur Ctrl+P.",
        "Nuestro postre estrella, para 8 porciones. Para imprimir la receta en una hoja, pulsa Ctrl+P."),
    ">Ingredients<": (
        ">Продукты<",
        ">Ingrédients<",
        ">Ingredientes<"),
    ">Dough<": (
        ">Тесто<",
        ">Pâte<",
        ">Masa<"),
    ">320 g flour<": (
        ">320 г муки<",
        ">320 g de farine<",
        ">320 g de harina<"),
    ">225 g cold butter<": (
        ">225 г холодного масла<",
        ">225 g de beurre froid<",
        ">225 g de mantequilla fría<"),
    ">⅓ tbsp salt<": (
        ">⅓ ст. л. соли<",
        ">⅓ c. à soupe de sel<",
        ">⅓ cucharada de sal<"),
    ">6–8 tbsp ice water<": (
        ">6–8 ст. л. ледяной воды<",
        ">6–8 c. à soupe d’eau glacée<",
        ">6–8 cucharadas de agua helada<"),
    ">Filling and top<": (
        ">Начинка и верх<",
        ">Garniture et dessus<",
        ">Relleno y cubierta<"),
    ">1.2 kg apples<": (
        ">1,2 кг яблок<",
        ">1,2 kg de pommes<",
        ">1,2 kg de manzanas<"),
    ">100 g sugar<": (
        ">100 г сахара<",
        ">100 g de sucre<",
        ">100 g de azúcar<"),
    ">25 g flour<": (
        ">25 г муки<",
        ">25 g de farine<",
        ">25 g de harina<"),
    ">2 tsp cinnamon<": (
        ">2 ч. л. корицы<",
        ">2 c. à café de cannelle<",
        ">2 cucharaditas de canela<"),
    ">1 tbsp lemon juice<": (
        ">1 ст. л. лимонного сока<",
        ">1 c. à soupe de jus de citron<",
        ">1 cucharada de zumo de limón<"),
    ">1 egg, for the top<": (
        ">1 яйцо, чтобы смазать верх<",
        ">1 œuf, pour le dessus<",
        ">1 huevo, para la cubierta<"),
    ">Steps<": (
        ">Шаги<",
        ">Étapes<",
        ">Pasos<"),
    "Rub the butter into the flour and salt, add the ice water and bring the dough together. Put it in the fridge for 1 hour.": (
        "Перетрите масло с мукой и солью, добавьте ледяную воду и соберите тесто в ком. Уберите в холодильник на 1 час.",
        "Travaillez le beurre avec la farine et le sel du bout des doigts, ajoutez l’eau glacée et formez une boule. Laissez 1 heure au réfrigérateur.",
        "Mezcla la mantequilla con la harina y la sal con los dedos, añade el agua helada y forma una bola. Déjala 1 hora en la nevera."),
    "Slice the apples and mix them with the sugar, flour, cinnamon and lemon juice.": (
        "Нарежьте яблоки ломтиками и смешайте с сахаром, мукой, корицей и лимонным соком.",
        "Coupez les pommes en tranches et mélangez-les avec le sucre, la farine, la cannelle et le jus de citron.",
        "Corta las manzanas en láminas y mézclalas con el azúcar, la harina, la canela y el zumo de limón."),
    "Roll out half of the dough and line the tin. Add the apples, cover with the other half, cut a few slits and brush with the beaten egg.": (
        "Раскатайте половину теста и выложите в форму. Положите яблоки, накройте второй половиной, сделайте несколько надрезов и смажьте взбитым яйцом.",
        "Étalez la moitié de la pâte et garnissez-en le moule. Ajoutez les pommes, couvrez avec l’autre moitié, faites quelques entailles et badigeonnez d’œuf battu.",
        "Extiende la mitad de la masa y forra el molde. Añade las manzanas, cubre con la otra mitad, haz unos cortes y pinta con el huevo batido."),
    "Bake for 20 minutes at 220 °C (425 °F), then 40–45 minutes at 190 °C (375 °F).": (
        "Пеките 20 минут при 220 °C, потом 40–45 минут при 190 °C.",
        "Faites cuire 20 minutes à 220 °C, puis 40–45 minutes à 190 °C.",
        "Hornea 20 minutos a 220 °C y luego 40–45 minutos a 190 °C."),
    "Let the pie cool for 3 hours, so the filling sets.": (
        "Остудите пирог 3 часа, чтобы начинка загустела.",
        "Laissez refroidir la tarte 3 heures, pour que la garniture se tienne.",
        "Deja enfriar la tarta 3 horas, para que el relleno cuaje."),
    "To be honest: this is a common way to make apple pie, but nobody has baked it from this page yet. Thursday is a fictional cafe.": (
        "Честно: это обычный способ печь яблочный пирог, но по этой странице его ещё никто не пёк. Thursday — вымышленное кафе.",
        "En toute honnêteté : c’est une façon courante de faire une tarte aux pommes, mais personne ne l’a encore faite à partir de cette page. Thursday est un café fictif.",
        "Con sinceridad: es una forma habitual de hacer tarta de manzana, pero nadie la ha horneado aún siguiendo esta página. Thursday es un café ficticio."),
})

# Страница «Как сделан этот сайт»: факты только из файлов zadanie и zapis
TH = {k: T[k] for k in OBSHCHIE}
TH["← Back to Thursday"] = TL["← Back to Thursday"]
TH.update({
    "How this site was made — Thursday (demo site)": (
        "Как сделан этот сайт — Thursday (демо-сайт)",
        "Comment ce site a été fait — Thursday (site de démonstration)",
        "Cómo se hizo este sitio — Thursday (sitio de demostración)"),
    "Ten tasks, three yes-or-no conditions each: how the Thursday demo website was made, with before and after pictures.": (
        "Десять заданий, в каждом три условия «да или нет»: как сделан демо-сайт Thursday, со снимками «было и стало».",
        "Dix tâches, trois conditions « oui ou non » pour chacune : comment le site Thursday a été fait, avec des images avant et après.",
        "Diez tareas, cada una con tres condiciones de sí o no: cómo se hizo el sitio Thursday, con imágenes de antes y después."),
    ">How this site was made<": (
        ">Как сделан этот сайт<",
        ">Comment ce site a été fait<",
        ">Cómo se hizo este sitio<"),
    "An architect decided what to build and accepted or sent back the result. An AI assistant wrote the code. The work took ten tasks.": (
        "Архитектор решал, что строить, и принимал или возвращал результат. Код писал ИИ-помощник. Работа заняла десять заданий.",
        "L’architecte décidait quoi construire et acceptait ou renvoyait le résultat. Une IA écrivait le code. Le travail a pris dix tâches.",
        "El arquitecto decidía qué construir y aceptaba o devolvía el resultado. Un asistente de IA escribía el código. El trabajo llevó diez tareas."),
    ">How one task works<": (
        ">Как устроено одно задание<",
        ">Comment marche une tâche<",
        ">Cómo funciona una tarea<"),
    "First a goal in one sentence. Then exactly three conditions, each answered only with yes or no. Code is written after the word “go”, and every condition gets an automatic check.": (
        "Сначала цель в одной фразе. Потом ровно три условия, на каждое можно ответить только «да» или «нет». Код пишется после слова «делаем», и у каждого условия появляется автоматическая проверка.",
        "D’abord un but en une phrase. Puis exactement trois conditions, auxquelles on répond seulement par oui ou par non. Le code vient après le mot « on y va », et chaque condition reçoit un test automatique.",
        "Primero, un objetivo en una frase. Luego, exactamente tres condiciones que solo se responden con sí o no. El código se escribe después de la palabra «adelante», y cada condición tiene su comprobación automática."),
    ">Ten tasks<": (
        ">Десять заданий<",
        ">Dix tâches<",
        ">Diez tareas<"),
    ">Asked:<": (
        ">Что просил архитектор:<",
        ">Demande :<",
        ">Se pidió:<"),
    ">Result:<": (
        ">Что вышло:<",
        ">Résultat :<",
        ">Resultado:<"),
    ">Accepted<": (
        ">Принято<",
        ">Accepté<",
        ">Aceptado<"),
    ">Sent back once:<": (
        ">Вернул один раз:<",
        ">Renvoyé une fois :<",
        ">Devuelto una vez:<"),
    "the 404 page had no language switcher in the corner like the main page. It was redone, then accepted.": (
        "на странице 404 не было переключателя языков в углу, как на главной. Её переделали, потом задание принято.",
        "la page 404 n’avait pas de sélecteur de langue dans le coin, comme la page d’accueil. Elle a été refaite, puis acceptée.",
        "la página 404 no tenía selector de idioma en la esquina, como la principal. Se rehízo y después se aceptó."),
    ">The first page<": (
        ">Первая страница<",
        ">La première page<",
        ">La primera página<"),
    "A visitor opens the site on a phone and sees the food, the place and the menu right away.": (
        "Посетитель открывает сайт на телефоне и сразу видит еду, место и меню.",
        "Un visiteur ouvre le site sur son téléphone et voit tout de suite les plats, le lieu et le menu.",
        "Un visitante abre el sitio en el teléfono y ve enseguida la comida, el lugar y el menú."),
    "The main page: a full-screen photo, four signature dishes, a menu in five sections and contacts.": (
        "Главная страница: фото на весь экран, четыре фирменных блюда, меню из пяти разделов и контакты.",
        "La page d’accueil : une photo plein écran, quatre plats signature, un menu en cinq parties et les contacts.",
        "La página principal: una foto a pantalla completa, cuatro platos estrella, un menú en cinco secciones y los contactos."),
    ">Small details<": (
        ">Мелкие детали<",
        ">Les petits détails<",
        ">Pequeños detalles<"),
    "The site answers to every press and looks finished.": (
        "Сайт отвечает на каждое нажатие и выглядит законченным.",
        "Le site réagit à chaque appui et a l’air terminé.",
        "El sitio responde a cada toque y parece terminado."),
    "Buttons react to a finger, the lines in the menu are gone, the tab has its own cup icon.": (
        "Кнопки откликаются на палец, линий в меню нет, у вкладки своя иконка с чашкой.",
        "Les boutons réagissent au doigt, les lignes du menu ont disparu, l’onglet a son icône de tasse.",
        "Los botones reaccionan al dedo, el menú ya no tiene líneas y la pestaña tiene su icono de taza."),
    ">Protection from strangers<": (
        ">Защита от незнакомцев<",
        ">Protection contre les inconnus<",
        ">Protección contra extraños<"),
    "Nobody can slip their own code into the site.": (
        "Никто не может подсунуть на сайт свой код.",
        "Personne ne peut glisser son propre code dans le site.",
        "Nadie puede colar su propio código en el sitio."),
    "The page forbids all scripts, the checks look for keys and passwords, and wrong addresses open a “Page not found” page.": (
        "Страница запрещает любые скрипты, проверки ищут ключи и пароли, а на неверный адрес открывается страница «не найдено».",
        "La page interdit tous les scripts, les tests cherchent les clés et mots de passe, et une mauvaise adresse ouvre une page « introuvable ».",
        "La página prohíbe todos los scripts, las comprobaciones buscan claves y contraseñas, y una dirección errónea abre una página de «no encontrada»."),
    ">Privacy and access<": (
        ">Правила и доступность<",
        ">Règles et accessibilité<",
        ">Reglas y accesibilidad<"),
    "An honest page about the rules, and a site that works without a mouse.": (
        "Честная страница о правилах и сайт, которым можно пользоваться без мыши.",
        "Une page honnête sur les règles et un site utilisable sans souris.",
        "Una página honesta sobre las reglas y un sitio que funciona sin ratón."),
    "The Privacy &amp; Terms page, and a clear frame around every link when you move with Tab.": (
        "Страница «Конфиденциальность и условия» и заметная рамка у каждой ссылки при переходе клавишей Tab.",
        "La page « Confidentialité et conditions » et un cadre visible autour de chaque lien avec la touche Tab.",
        "La página «Privacidad y condiciones» y un marco visible en cada enlace al moverse con Tab."),
    ">Link preview<": (
        ">Превью ссылки<",
        ">Aperçu du lien<",
        ">Vista previa del enlace<"),
    "A link sent in a messenger looks good.": (
        "Ссылка, отправленная в мессенджере, выглядит красиво.",
        "Un lien envoyé dans une messagerie a belle allure.",
        "Un enlace enviado por mensajería se ve bien."),
    "A preview card with a photo and the words “Demo site”, buttons in one line, smooth shading on the first screen.": (
        "Карточка с фото и словами «Demo site», кнопки в одну строку, плавное затемнение на первом экране.",
        "Une carte avec une photo et les mots « Demo site », des boutons sur une ligne, un dégradé doux sur le premier écran.",
        "Una tarjeta con foto y las palabras «Demo site», botones en una línea y un sombreado suave en la primera pantalla."),
    ">Four languages<": (
        ">Четыре языка<",
        ">Quatre langues<",
        ">Cuatro idiomas<"),
    "A see-through switcher in the top right corner.": (
        "Прозрачный переключатель в правом верхнем углу.",
        "Un sélecteur transparent en haut à droite.",
        "Un selector transparente en la esquina superior derecha."),
    "A frosted-glass switcher and the whole main page in English, Russian, French and Spanish.": (
        "Переключатель как матовое стекло и вся главная на английском, русском, французском и испанском.",
        "Un sélecteur en verre dépoli et toute la page d’accueil en anglais, russe, français et espagnol.",
        "Un selector de vidrio esmerilado y toda la página principal en inglés, ruso, francés y español."),
    ">The story of the cafe<": (
        ">История кафе<",
        ">L’histoire du café<",
        ">La historia del café<"),
    "A clear project page on GitHub and no English pages for Russian, French or Spanish readers.": (
        "Понятная страница проекта на GitHub, и чтобы русский, французский или испанский гость не попадал на английские страницы.",
        "Une page de projet claire sur GitHub, et plus de pages en anglais pour les lecteurs russes, français ou espagnols.",
        "Una página clara del proyecto en GitHub y ninguna página en inglés para lectores rusos, franceses o españoles."),
    "The README, the “About us” section, and the rules and the 404 page in four languages.": (
        "README, раздел «О нас», правила и страница 404 на четырёх языках.",
        "Le README, la partie « Notre histoire », les règles et la page 404 en quatre langues.",
        "El README, la sección «Sobre nosotros», las reglas y la página 404 en cuatro idiomas."),
    "the drawn map of the street did not look good. It was removed.": (
        "нарисованная карта улицы выглядела плохо. Её убрали.",
        "le plan dessiné de la rue n’était pas beau. Il a été retiré.",
        "el mapa dibujado de la calle no quedaba bien. Se quitó."),
    ">Night and photos<": (
        ">Ночь и фото<",
        ">La nuit et les photos<",
        ">Noche y fotos<"),
    "The site is pleasant in the evening and opens fast.": (
        "Сайт удобно смотреть вечером, и он быстро открывается.",
        "Le site est agréable le soir et s’ouvre vite.",
        "El sitio es agradable de noche y se abre rápido."),
    "A dark theme, a gallery of six photos, lighter photos and a check of every link.": (
        "Тёмная тема, галерея из шести фото, лёгкие фото и проверка всех ссылок.",
        "Un thème sombre, une galerie de six photos, des photos plus légères et un test de chaque lien.",
        "Un tema oscuro, una galería de seis fotos, fotos más ligeras y una comprobación de cada enlace."),
    ">A menu to take away<": (
        ">Меню с собой<",
        ">Un menu à emporter<",
        ">Un menú para llevar<"),
    "Guests see what they can eat and can take the menu with them.": (
        "Гость видит, что ему можно есть, и может взять меню с собой.",
        "Les clients voient ce qu’ils peuvent manger et peuvent emporter le menu.",
        "Los clientes ven qué pueden comer y pueden llevarse el menú."),
    "V and GF marks, a menu page that prints on one sheet, a PDF and an icon for the iPhone.": (
        "Пометки V и GF, страница меню для печати на одном листе, PDF и иконка для iPhone.",
        "Les marques V et GF, une page de menu qui s’imprime sur une feuille, un PDF et une icône pour l’iPhone.",
        "Marcas V y GF, una página de menú que se imprime en una hoja, un PDF y un icono para el iPhone."),
    ">The last ideas<": (
        ">Последние идеи<",
        ">Les dernières idées<",
        ">Las últimas ideas<"),
    "The site has its own face, is quick, and shows how it was made.": (
        "У сайта своё лицо, он быстрый и показывает, как он был сделан.",
        "Le site a son propre visage, il est rapide et montre comment il a été fait.",
        "El sitio tiene cara propia, es rápido y muestra cómo se hizo."),
    "A heading font, a pie recipe, smooth page changes, high contrast and this page.": (
        "Шрифт заголовков, рецепт пирога, плавная смена страниц, высокий контраст и эта страница.",
        "Une police pour les titres, une recette de tarte, des transitions douces, un contraste élevé et cette page.",
        "Una fuente para los títulos, una receta de tarta, cambios de página suaves, alto contraste y esta página."),
    ">Before and after<": (
        ">Было и стало<",
        ">Avant et après<",
        ">Antes y después<"),
    ">The first screen<": (
        ">Первый экран<",
        ">Le premier écran<",
        ">La primera pantalla<"),
    ">The menu<": (
        ">Меню<",
        ">Le menu<",
        ">El menú<"),
    ">The 404 page<": (
        ">Страница 404<",
        ">La page 404<",
        ">La página 404<"),
    ">Before<": (
        ">Было<",
        ">Avant<",
        ">Antes<"),
    ">After<": (
        ">Стало<",
        ">Après<",
        ">Después<"),
    "First screen after task 1, with a plain system font": (
        "Первый экран после задания 1, с обычным системным шрифтом",
        "Premier écran après la tâche 1, avec une police système ordinaire",
        "Primera pantalla tras la tarea 1, con una fuente normal del sistema"),
    "First screen now, with a language switcher and its own font": (
        "Первый экран сейчас, с переключателем языков и своим шрифтом",
        "Premier écran aujourd’hui, avec un sélecteur de langue et sa propre police",
        "Primera pantalla ahora, con selector de idioma y fuente propia"),
    "Menu after task 1: a line under every dish": (
        "Меню после задания 1: линия под каждым блюдом",
        "Menu après la tâche 1 : une ligne sous chaque plat",
        "Menú tras la tarea 1: una línea bajo cada plato"),
    "Menu now: no lines, with V and GF marks": (
        "Меню сейчас: без линий, с пометками V и GF",
        "Menu aujourd’hui : sans lignes, avec les marques V et GF",
        "Menú ahora: sin líneas, con marcas V y GF"),
    "404 page after task 3: only in English": (
        "Страница 404 после задания 3: только на английском",
        "Page 404 après la tâche 3 : seulement en anglais",
        "Página 404 tras la tarea 3: solo en inglés"),
    "404 page now: with a language switcher": (
        "Страница 404 сейчас: с переключателем языков",
        "Page 404 aujourd’hui : avec un sélecteur de langue",
        "Página 404 ahora: con selector de idioma"),
    ">All tasks, records and code on GitHub (in Russian)<": (
        ">Все задания, записи и код на GitHub (на русском)<",
        ">Toutes les tâches, les notes et le code sur GitHub (en russe)<",
        ">Todas las tareas, los registros y el código en GitHub (en ruso)<"),
})

LANG_NAV_EN = """  <nav class="lang" aria-label="Language">
    <a href="./" hreflang="en" lang="en" aria-current="page">EN</a>
    <a href="ru/" hreflang="ru" lang="ru">RU</a>
    <a href="fr/" hreflang="fr" lang="fr">FR</a>
    <a href="es/" hreflang="es" lang="es">ES</a>
  </nav>"""


LANG_NAV_LEGAL_EN = """  <nav class="lang" aria-label="Language">
    <a href="legal.html" hreflang="en" lang="en" aria-current="page">EN</a>
    <a href="ru/legal.html" hreflang="ru" lang="ru">RU</a>
    <a href="fr/legal.html" hreflang="fr" lang="fr">FR</a>
    <a href="es/legal.html" hreflang="es" lang="es">ES</a>
  </nav>"""

LANG_NAV_MENU_EN = LANG_NAV_LEGAL_EN.replace("legal.html", "menu.html")

MENU_START = "    <!-- Меню отсюда до конца копирует perevod.py из index.html: здесь не менять -->\n"
MENU_END = "    <!-- /меню -->\n"


def copy_menu():
    """Копирует разделы меню из index.html в menu.html"""
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    m = re.search(r'^      <div class="menu-columns">\n.*?^      </div>\n', index, re.S | re.M)
    if not m:
        sys.exit('в index.html нет <div class="menu-columns">')
    page = (ROOT / "menu.html").read_text(encoding="utf-8")
    if MENU_START not in page or MENU_END not in page:
        sys.exit("в menu.html нет пометок, между которыми стоит меню")
    before, rest = page.split(MENU_START)
    after = rest.split(MENU_END)[1]
    (ROOT / "menu.html").write_text(before + MENU_START + m.group(0) + MENU_END + after, encoding="utf-8")
    print("готово: menu.html")


def lang_nav(cur, page=""):
    """Переключатель для страницы в папке cur/: свой язык тёмный, остальные - ссылки.
    page - имя файла ("" для главной, "legal.html" для правил, "menu.html" для печати)"""
    rows = []
    for code in LANGS:
        folder = "./" if code == cur else ("../" if code == "en" else f"../{code}/")
        href = page if (code == cur and page) else folder + page
        mark = ' aria-current="page"' if code == cur else ""
        rows.append(f'    <a href="{href}" hreflang="{code}" lang="{code}"{mark}>{code.upper()}</a>')
    return '  <nav class="lang" aria-label="Language">\n' + "\n".join(rows) + "\n  </nav>"


def build(src, i, code, name, table, nav_en, page):
    out = src
    url_en = SITE + page
    # Сначала служебное: язык страницы, переключатель, адреса файлов
    fixed = [
        ('<html lang="en">', f'<html lang="{code}">'),
        (nav_en, lang_nav(code, page)),
        (f'<meta property="og:url" content="{url_en}">', f'<meta property="og:url" content="{SITE}{code}/{page}">'),
        ('href="images/', 'href="../images/'),
    ]
    # Шрифт заголовков лежит в fonts/ рядом с английскими страницами
    fixed += [('href="fonts/', 'href="../fonts/'), ('url("fonts/', 'url("../fonts/')]
    if name in ("index.html", "recipe.html", "how.html"):
        fixed += [('src="images/', 'src="../images/'), ('srcset="images/', 'srcset="../images/')]
    for en, tr in fixed:
        if en not in out:
            sys.exit(f"в {name} нет: {en}")
        out = out.replace(en, tr)
    # Потом текст: длинные фразы раньше коротких, чтобы короткая не испортила длинную
    for en in sorted(table, key=len, reverse=True):
        if en not in out:
            sys.exit(f"в {name} нет фразы: {en}\nпоправь её в perevod.py и запусти снова")
        out = out.replace(en, table[en][i])
    return out


def main():
    copy_menu()
    menu = (ROOT / "menu.html").read_text(encoding="utf-8")
    tm = {**{en: tr for en, tr in T.items() if en in menu}, **TM_SVOI}
    pages = [("index.html", T, LANG_NAV_EN, ""), ("legal.html", TL, LANG_NAV_LEGAL_EN, "legal.html"),
             ("menu.html", tm, LANG_NAV_MENU_EN, "menu.html"),
             ("recipe.html", TR, LANG_NAV_LEGAL_EN.replace("legal.html", "recipe.html"), "recipe.html"),
             ("how.html", TH, LANG_NAV_LEGAL_EN.replace("legal.html", "how.html"), "how.html")]
    for name, table, nav_en, page in pages:
        src = (ROOT / name).read_text(encoding="utf-8")
        for i, code in enumerate(["ru", "fr", "es"]):
            (ROOT / code).mkdir(exist_ok=True)
            (ROOT / code / name).write_text(build(src, i, code, name, table, nav_en, page), encoding="utf-8")
            print(f"готово: {code}/{name}")


if __name__ == "__main__":
    main()
