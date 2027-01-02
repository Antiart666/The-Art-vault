import hashlib
import html
import json
import os
import subprocess
from urllib.parse import quote


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)


def slug_folder(folder_name):
    folder_slug = folder_name.lower().replace(" ", "_")
    if folder_slug == "loströms_miniatyrer":
        return "miniatyrer"
    return folder_slug


def slug_page(folder_name, cat_name):
    return f"{slug_folder(folder_name)}_{cat_name.lower().replace(' ', '_')}.html"


def display_category(cat_name):
    return cat_name.replace("_", " ")


def sort_text(value):
    return value.casefold()


TARGETS = ["Antiart_tavlor", "Loströms_miniatyrer", "Utställning_Wadköping"]

# Sätt till True och kör skriptet igen för att visa Loströms Miniatyrer
# (inklusive Utställning Wadköping). False döljer länkarna till deras sidor.
VISA_LOSTROM = False

# Mapparna i listan visas tillsammans i ett galleri under Antiart.
PAINTINGS_FOLDERS = ["Mixed_Media", "Original", "Paintings"]
PAINTINGS_COVER = "Antiart_tavlor/Original/Scooter of the gods.jpg"

# Filnamn i önskad visningsordning; övriga målningar behåller sin vanliga ordning.
PAINTINGS_FIRST = [
    "Washday of the gods (1).jpg",
    "Diver among infinite stars.jpg",
    "Scooter of the gods.jpg",
    "Legs in vortex.jpg",
    "Pew pew!.jpg",
    "the icequeeen is a poser.jpg",
    "Abstract hell - The Throne.jpg",
    "Abstact hell Firestorm.jpg",
    "Clash at the lighthouse.jpg",
    "Skip the sunrise.jpg",
    "There goes the neighbourhood.jpg",
    "Varde Ljus.jpg",
    "The mighty foot of the Lord!.jpg",
    "Gigants playing in nature.jpg",
    "Goatzilla.jpg",
    "I love Hjo!.jpg",
    "Sänka skepp.jpg",
    "Into the woods.jpg",
    "Light after death 1.jpg",
    "Light after death 2.jpg",
    "Kärlek över Stjärnstigen 5, Laxå!.jpg",
    "Love at the lake.jpg",
    "Making the clouds.jpg",
    "Morfar Ture och jag på Ålandsvägen 86 i Laxå.jpg",
    "Pocketing the sunball.jpg",
    "Rome 1 - Paraplytallar vid circus maximus.jpg",
    "Rome 2 - Via Guliana.jpg",
    "Rom 3 - Flygning över Pantheon.jpg",
    "Rom 4 - Vila vid Forum Romanum.jpg",
    "Slaget vid Hönö.jpg",
    "What happens in the wood stays in the woods!.jpg",
]

DISPLAY_TITLE_OVERRIDES = {
    "Antiart_tavlor/Mixed_Media/the icequeeen is a poser.jpg": "The ice queen is a poser",
    "Antiart_tavlor/Original/Abstact hell Firestorm.jpg": "Abstract hell Firestorm",
    "Antiart_tavlor/Mixed_Media/Abstact hell #3.jpg": "Abstract hell #3",
    "Antiart_tavlor/Mixed_Media/Gigants playing in nature.jpg": "Giants playing in nature",
    "Antiart_tavlor/Mixed_Media/A bent man empowers a gigant leap for a woman!.jpg": "A bent man empowers a giant leap for a woman!",
    "Antiart_tavlor/Original/The last AI guards envying the Tree of knowlage.jpg": "The last AI guards envying the Tree of knowledge",
    "Antiart_tavlor/Mixed_Media/Monster in autum.jpg": "Monster in autumn",
    "Antiart_tavlor/Mixed_Media/Sorry to disturbe yor art!.jpg": "Sorry to disturb your art!",
    "Antiart_tavlor/Mixed_Media/When none hears the the tree falls in hte forset, they emerge! Ver 2.jpg": "When no one hears the tree fall in the forest, they emerge! Ver 2",
    "Antiart_tavlor/Mixed_Media/Dont skip legday.jpg": "Don't skip leg day",
    "Antiart_tavlor/Mixed_Media/Reading at Draculas castle.jpg": "Reading at Dracula's castle",
    "Antiart_tavlor/Mixed_Media/As long as we are entertained we don´t care about anyone else.png": "As long as we are entertained we don't care about anyone else",
    "Antiart_tavlor/Mixed_Media/STOPP! Min kropp...jpg": "STOPP! Min kropp...",
    "Antiart_tavlor/Mixed_Media/A ride in the sky2.jpg": "A ride in the sky 2",
    "Antiart_tavlor/Mixed_Media/A yuletide icebath.jpg": "A yuletide ice bath",
    "Antiart_tavlor/Mixed_Media/Rome 1 - Paraplytallar vid circus maximus.jpg": "Rome 1 - Paraplytallar vid Circus Maximus",
    "Antiart_tavlor/Miniart/Im outta here.jpg": "I'm outta here",
    "Antiart_tavlor/Miniart/Troble in paradise.jpg": "Trouble in paradise",
    "Antiart_tavlor/Miniart/a helping hand.jpg": "A helping hand",
    "Antiart_tavlor/Miniart/a helping hand 2.jpg": "A helping hand 2",
    "Antiart_tavlor/Miniart/small abstract.jpg": "Small abstract",
    "Antiart_tavlor/Miniart/walking on sunshine.jpg": "Walking on sunshine",
    "Antiart_tavlor/Diverse/Bang bang  (1).jpg": "Bang bang (1)",
    "Antiart_tavlor/Diverse/Bang bang  (2).jpg": "Bang bang (2)",
    "Antiart_tavlor/Diverse/Bang bang  (3).jpg": "Bang bang (3)",
    "Antiart_tavlor/Diverse/Powerslave1.jpg": "Powerslave 1",
    "Antiart_tavlor/Diverse/Powerslave2.jpg": "Powerslave 2",
    "Antiart_tavlor/Diverse/bi i bild.jpg": "Bi i bild",
    "Antiart_tavlor/Diverse/ziggy 1.jpg": "Ziggy 1",
}


def load_sizes():
    sizes = {}
    try:
        size_file = open("storlekar.txt", encoding="utf-8-sig")
    except FileNotFoundError:
        return sizes
    with size_file:
        for line_number, line in enumerate(size_file, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            name, separator, size = line.partition("=")
            name = name.strip()
            if not separator or not name or name in sizes:
                raise ValueError(f"Ogiltig eller duplicerad rad i storlekar.txt: {line_number}")
            sizes[name] = size.strip()
    return sizes


def image_timestamp(path):
    result = subprocess.run(
        ["git", "log", "-1", "--format=%ct", "--", path],
        check=True, capture_output=True, text=True,
    )
    return int(result.stdout.strip()) if result.stdout.strip() else os.path.getmtime(path)


def image_sort_key(image):
    return (-image["timestamp"], sort_text(image["title"]), image["path"])


def merge_paintings(categories):
    paintings = []
    for folder in PAINTINGS_FOLDERS:
        paintings.extend(categories.pop(folder, []))
    if paintings:
        unique = []
        names = set()
        hashes = set()
        for image in sorted(paintings, key=image_sort_key):
            name = os.path.basename(image["path"])
            with open(image["path"], "rb") as image_file:
                digest = hashlib.sha256(image_file.read()).digest()
            if name in names or digest in hashes:
                continue
            names.add(name)
            hashes.add(digest)
            unique.append(image)
        priority = {name: index for index, name in enumerate(PAINTINGS_FIRST)}
        unique.sort(key=lambda image: priority.get(os.path.basename(image["path"]), len(priority)))
        categories["Paintings"] = unique


ICON_HEAD = """<meta name="robots" content="noai, noimageai">
    <meta name="copyright" content="© Antichrister / Antiart. All rights reserved.">
    <link rel="icon" type="image/png" href="favicon.png">
    <link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png">
    <link rel="manifest" href="manifest.json">
    <meta name="theme-color" content="#0d1117">
    <meta name="apple-mobile-web-app-title" content="The Art Vault">"""


SITE_URL = "https://the-art-vault-six.vercel.app"

DESCRIPTIONS = {
    "index.html": "Antiarts konstgalleri: akrylmålningar, miniart och diverse konst. Titta runt i The Art Vault och skriv gärna i gästboken.",
    "om-antiart.html": "Om Antiart – konstnären bakom The Art Vault, som främst målar i akryl: montage, absurda sammankopplingar och oväntade landskap.",
    "gastbok.html": "Gästboken i Antiarts konstgalleri The Art Vault. Läs hälsningar eller lämna en egen.",
    "antiart_tavlor_paintings.html": "Paintings – målningar av Antiart, främst i akryl, i konstgalleriet The Art Vault.",
    "antiart_tavlor_miniart.html": "Miniart – Antiarts små konstverk, de flesta cirka 6 x 9 cm, i konstgalleriet The Art Vault.",
    "antiart_tavlor_diverse.html": "Diverse konst av Antiart i konstgalleriet The Art Vault.",
}


def page_url(filename):
    return f"{SITE_URL}/" if filename == "index.html" else f"{SITE_URL}/{quote(filename)}"


def seo_head(filename, title):
    description = DESCRIPTIONS.get(filename, f"{title} – bilder från Antiarts konstgalleri The Art Vault.")
    return (
        f'<meta name="description" content="{html.escape(description)}" />\n'
        f'    <link rel="canonical" href="{page_url(filename)}" />'
    )


def write_search_files(filenames):
    urls = "".join(f"  <url><loc>{page_url(name)}</loc></url>\n" for name in filenames)
    with open("sitemap.xml", "w", encoding="utf-8") as out:
        out.write(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{urls}</urlset>\n"
        )
    with open("robots.txt", "w", encoding="utf-8") as out:
        out.write("User-agent: *\nAllow: /\n\n")
        for bot in ("GPTBot", "ChatGPT-User", "CCBot", "anthropic-ai", "ClaudeBot",
                    "Google-Extended", "Applebot-Extended", "Bytespider", "FacebookBot"):
            out.write(f"User-agent: {bot}\nDisallow: /\n\n")
        out.write(f"Sitemap: {SITE_URL}/sitemap.xml\n")


def redirect_page(filename, target, ts, label, active):
    # Gamla länkar och bokmärken ska fortsätta fungera.
    page = f"""<!DOCTYPE html>
<html lang="sv">
<head>
    <meta charset="UTF-8" />
    <meta name="color-scheme" content="dark" />
    <meta http-equiv="refresh" content="0; url={target}" />
    <title>Sidan har flyttat</title>
    <link rel="canonical" href="{page_url(target)}" />
    {ICON_HEAD}
    <link rel="stylesheet" href="style.css?v={ts}" />
</head>
<body class="theme-anti">
    {app_bar(active)}
    <p>Sidan har flyttat till <a href="{target}">{label}</a>.</p>
{FOOTER_HTML}
    <script src="app.js?v={ts}"></script>
</body>
</html>
"""
    with open(filename, "w", encoding="utf-8") as out:
        out.write(page)


def asset_version():
    # Versionsparametern i sidmallarna ändras automatiskt när en asset ändras.
    digest = hashlib.sha1()
    for name in ("style.css", "app.js"):
        with open(name, "rb") as asset:
            # Samma version oavsett Windows- eller Linux-radslut.
            digest.update(asset.read().replace(b"\r\n", b"\n"))
    return digest.hexdigest()[:8]


def url_path(path):
    # "#", "?" och "%" i filnamn skulle annars tolkas som delar av URL:en.
    return path.replace("%", "%25").replace("#", "%23").replace("?", "%3F")


def arrow_logo(alt):
    # Guldsignaturen används som pil; vänsterpilar spegelvänds i style.css.
    return f'<img class="arrow-logo" src="logga gild.png" alt="{alt}" />'


LIGHTBOX_HTML = f"""
<div id="lightbox">
    <button id="lb-close" class="lb-btn" onclick="closeLightbox()">x</button>
    <button id="lb-prev" class="lb-btn" onclick="changeImg(-1)">{arrow_logo("Föregående")}</button>
    <button id="lb-next" class="lb-btn" onclick="changeImg(1)">{arrow_logo("Nästa")}</button>
    <img id="lb-img" src="" alt="Bild" />
    <div id="lb-caption"></div>
    <div id="lb-size" hidden></div>
    <div id="lb-counter"></div>
</div>
"""

FOOTER_HTML = """
    <footer class="site-footer">
        <nav class="footer-links" aria-label="Externa länkar">
            <a href="https://the-vault-of-antichrister.vercel.app/" target="_blank" rel="noopener noreferrer"><span class="footer-icon"><img class="footer-vault-logo" src="vault-logo.png" alt="The Vault of Antichrister" /></span><span aria-hidden="true">The Vault of Antichrister</span></a>
            <a href="https://www.instagram.com/antichrister_antiart/" target="_blank" rel="noopener noreferrer">
              <span class="footer-icon">
                <svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <rect x="2" y="2" width="20" height="20" rx="5" ry="5"></rect>
                  <path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z"></path>
                  <line x1="17.5" y1="6.5" x2="17.51" y2="6.5"></line>
                </svg>
              </span>
              <span>antichrister_antiart</span>
            </a>
        </nav>
        <span id="visitor-count" aria-live="polite">Besöksräknaren är inte tillgänglig.</span>
        <p class="footer-copyright">© 2027 Antiart / Antichrister. All rights reserved. No AI training permitted.</p>
    </footer>
"""


def app_bar(current_url, extra_items=()):
    items = [
        ("index.html", "Hem"),
        ("antiart_tavlor_paintings.html", "Paintings"),
        ("antiart_tavlor_miniart.html", "Miniart"),
        ("antiart_tavlor_diverse.html", "Diverse"),
        ("gastbok.html", "Gästbok"),
    ]
    if VISA_LOSTROM:
        items.append(("val_suss.html", "Miniatyrer"))
    items.extend((item["url"], display_category(item["cat"])) for item in hub_order(extra_items))

    def nav_link(url, label):
        active = url == current_url
        classes = "btn accent" if active else "btn"
        current = ' aria-current="page"' if active else ""
        return f'<a class="{classes}"{current} href="{url}">{label}</a>'

    links = "\n                ".join(nav_link(url, label) for url, label in items)
    return f"""<header class="top-shell">
        <img src="logga med bild.png?v=2" alt="Logga" class="top-shell-image" decoding="async" />
        <div class="top-shell-controls">
            <nav class="top-nav" aria-label="Huvudnavigation">
                {links}
            </nav>
        </div>
    </header>"""


def build_homepage(ts, anti_items):
    cards = "".join(hub_card(item) for item in hub_order(anti_items))
    return f"""
<!DOCTYPE html>
<html lang="sv">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="color-scheme" content="dark" />
    <title>Antiart – konstgalleri | The Art Vault</title>
    {seo_head('index.html', 'Antiart')}
    {ICON_HEAD}
    <link rel="stylesheet" href="style.css?v={ts}" />
</head>
<body class="theme-anti hub-anti">
    {app_bar('index.html')}
    <main class="home-galleries">
        <h1 class="visually-hidden">The Art Vault</h1>
        <div class="home-grid">
            {cards}
            <a class="hub-card" href="om-antiart.html">
                <img src="antichrister.jpg" alt="Porträtt, Antiart" decoding="async" />
                <h2 class="hub-card-title">Om Antiart{arrow_logo("Nästa")}</h2>
            </a>
        </div>
    </main>
{FOOTER_HTML}
    <script src="app.js?v={ts}"></script>
</body>
</html>
"""


def build_about_page(ts):
    return f"""<!DOCTYPE html>
<html lang="sv">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="color-scheme" content="dark" />
    <title>Om Antiart – The Art Vault</title>
    {seo_head('om-antiart.html', 'Om Antiart')}
    {ICON_HEAD}
    <link rel="stylesheet" href="style.css?v={ts}" />
</head>
<body class="theme-anti">
    {app_bar('om-antiart.html')}
    <main class="about-page">
        <section class="about-story" id="om-antiart" aria-labelledby="about-title">
            <h1 id="about-title">Om Antiart</h1>
            <div class="about-language" lang="sv">
                <p>Hej, vad roligt att du har hittat hit!</p>
                <p>På den här sidan har jag samlat de tavlor och annat som jag har skapat under de senaste åren. Sedan barnsben har jag haft ett stort intresse för bild, både rörlig och stilla. Inspirationen är lika delar Monty Python, allsköns popkultur, skräckfilm, litteratur och annan konst.</p>
                <p>Jag målar främst med akryl för att få fram de bilder jag ser i huvudet. Det blir en salig blandning av montage, absurda sammankopplingar och landskap som ofta innehåller något oväntat. Trots att de flesta av mina tavlor är små till storleken är motiven desto större. Jag hoppas att du som tittar på mina bilder får anledning att le lite – och upptäcka det stora i det lilla formatet.</p>
                <p>Skriv gärna något i gästboken!</p>
                <p>/ Antichrister</p>
            </div>
            <div class="about-language" lang="en">
                <p>Hi, so glad you found your way here!</p>
                <p>On this page, I've gathered the paintings and other creations I've made over the past few years. Ever since childhood, I've had a deep fascination with imagery, both moving and still. My inspiration is equal parts Monty Python, all manner of pop culture, horror cinema, literature, and other art.</p>
                <p>I work primarily in acrylics to bring the images I see in my head to life. The result is a wild mix of montages, absurd juxtapositions, and landscapes that often hide something unexpected. Even though most of my paintings are small in size, the subjects are all the bigger. I hope that as you look through my work, you'll find reason to smile—and discover something grand in the small format.</p>
                <p>Feel free to leave a note in the guestbook!</p>
                <p>/ Antichrister</p>
            </div>
            <img class="about-signature" src="logga gild.png" alt="Antichristers signaturlogga" decoding="async" />
        </section>
    </main>
{FOOTER_HTML}
    <script src="app.js?v={ts}"></script>
</body>
</html>
"""


# ÄNDRA PRESENTATIONSTEXT HÄR. HTML-sidorna skrivs över vid varje bygge.
PRESENTATIONER = {
    "lostrom": ("Om Loströms Miniatyrer", "Här kommer en kort presentation om Loströms Miniatyrer..."),
}

# Ordningen på gallerikorten. Nya kategorier hamnar sist.
HUB_ORDER = ["Paintings", "Miniart", "Diverse", "Bord", "Dioraman", "Samling"]


def hub_card(item):
    # "Samling" är bilder direkt i huvudmappen, så mappnamnet säger mer.
    label = display_category(item["folder"] if item["cat"] == "Samling" else item["cat"])
    return (
        f'<a class="hub-card" href="{item["url"]}">'
        f'<img src="{item["cover"]}" alt="" decoding="async" />'
        f'<span class="hub-card-title">{label}{arrow_logo("Nästa")}</span>'
        '</a>'
    )


def hub_order(items):
    return sorted(items, key=lambda item: HUB_ORDER.index(item["cat"]) if item["cat"] in HUB_ORDER else len(HUB_ORDER))


def artist_hub(filename, body_class, title, subtitle, portrait, artist_key, items, ts):
    cards = "".join(hub_card(item) for item in hub_order(items))
    about_title, about_text = PRESENTATIONER[artist_key]
    html = f"""
<!DOCTYPE html>
<html lang="sv">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="color-scheme" content="dark" />
    <title>{title} – The Art Vault</title>
    {seo_head(filename, title)}
    {ICON_HEAD}
    <link rel="stylesheet" href="style.css?v={ts}" />
</head>
<body class="{body_class}">
    {app_bar(filename, items)}
    <main class="hub">
        <section class="hub-galleries">
            <h1>{title}</h1>
            <p>{subtitle}</p>
            <nav class="hub-grid" aria-label="Gallerier">{cards}</nav>
        </section>
        <aside class="hub-about">
            <img src="{portrait}" alt="Porträtt, {title}" decoding="async" />
            <!-- ÄNDRA PRESENTATIONSTEXT HÄR (i PRESENTATIONER i bygg_galleriet.py) -->
            <h2>{about_title}</h2>
            <p>{about_text}</p>
        </aside>
    </main>
{FOOTER_HTML}
    <script src="app.js?v={ts}"></script>
</body>
</html>
"""
    with open(filename, "w", encoding="utf-8") as out:
        out.write(html)


def build_guestbook(ts):
    page = f"""<!DOCTYPE html>
<html lang="sv">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="color-scheme" content="dark" />
    <title>Gästbok – The Art Vault</title>
    {seo_head('gastbok.html', 'Gästbok')}
    {ICON_HEAD}
    <link rel="stylesheet" href="style.css?v={ts}" />
</head>
<body class="theme-anti">
    {app_bar('gastbok.html')}
    <main class="guestbook">
        <header class="guestbook-heading">
            <h1>Gästbok</h1>
            <p>Välkommen att lämna en hälsning.</p>
        </header>
        <section class="guestbook-page" aria-label="Hälsningar">
            <div class="guestbook-page-content">
                <p id="guestbook-status" role="status">Laddar hälsningar…</p>
                <div id="guestbook-entries"></div>
                <nav class="guestbook-pagination" aria-label="Gästbokens sidor">
                    <button id="guestbook-prev" type="button" disabled>{arrow_logo("Föregående sida")}<span aria-hidden="true">Föregående sida</span></button>
                    <span id="guestbook-page-number">Sida 1</span>
                    <button id="guestbook-next" type="button" disabled><span aria-hidden="true">Nästa sida</span>{arrow_logo("Nästa sida")}</button>
                </nav>
            </div>
        </section>
        <section class="guestbook-write">
            <h2>Skriv en hälsning</h2>
            <p>Hälsningen och namnet visas offentligt. Skriv inga känsliga uppgifter.</p>
            <form id="guestbook-form">
                <label for="guestbook-name">Namn</label>
                <input id="guestbook-name" name="name" type="text" maxlength="80" required />
                <label for="guestbook-message">Hälsning</label>
                <textarea id="guestbook-message" name="message" rows="5" maxlength="1000" required></textarea>
                <button class="btn" type="submit" disabled>Skicka hälsning</button>
            </form>
            <p id="guestbook-form-status" role="status" aria-live="polite"></p>
            <noscript>JavaScript krävs för att läsa och skriva hälsningar.</noscript>
        </section>
    </main>
{FOOTER_HTML}
    <script src="app.js?v={ts}"></script>
</body>
</html>
"""
    return "\n".join(line.rstrip() for line in page.splitlines()) + "\n"


def bygg():
    print("Bygger portal med tydlig artiststruktur...")
    ts = asset_version()
    sizes = load_sizes()
    data = {}
    ext = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".JPG", ".JPEG", ".PNG", ".WEBP")

    for target in TARGETS:
        if not os.path.exists(target):
            continue
        data[target] = {}
        for root, dirs, files in os.walk(target):
            dirs.sort(key=sort_text)
            files = sorted(files, key=sort_text)
            cat_name = os.path.basename(root)
            if cat_name == target:
                cat_name = "Samling"
            found = []
            for file_name in files:
                if file_name.endswith(ext):
                    path = os.path.join(root, file_name)
                    found.append({
                        "src": url_path(path.replace("\\", "/")),
                        "title": os.path.splitext(file_name)[0],
                        "path": path,
                        "timestamp": image_timestamp(path),
                        "size": sizes.get(file_name, ""),
                    })
            if found:
                found.sort(key=image_sort_key)
                data[target][cat_name] = found

    merge_paintings(data.get("Antiart_tavlor", {}))
    for categories in data.values():
        for images in categories.values():
            for image in images:
                relative_path = image["path"].replace("\\", "/")
                if relative_path in DISPLAY_TITLE_OVERRIDES:
                    image["title"] = DISPLAY_TITLE_OVERRIDES[relative_path]

    anti_categories = []
    lostrom_categories = []
    for folder, categories in data.items():
        for cat_name in sorted(categories.keys(), key=lambda name: sort_text(display_category(name))):
            item = {"folder": folder, "cat": cat_name, "url": slug_page(folder, cat_name), "cover": categories[cat_name][0]["src"]}
            if folder == "Antiart_tavlor" and cat_name == "Paintings":
                if not os.path.isfile(PAINTINGS_COVER):
                    raise FileNotFoundError(f"Omslagsbilden saknas: {PAINTINGS_COVER}")
                item["cover"] = url_path(PAINTINGS_COVER)
            if "Antiart" in folder:
                anti_categories.append(item)
            else:
                lostrom_categories.append(item)

    anti_categories.sort(key=lambda item: sort_text(display_category(item["cat"])))
    lostrom_categories.sort(key=lambda item: sort_text(display_category(item["cat"])))

    with open("index.html", "w", encoding="utf-8") as home_file:
        home_file.write(build_homepage(ts, anti_categories))

    with open("om-antiart.html", "w", encoding="utf-8") as about_file:
        about_file.write(build_about_page(ts))

    with open("gastbok.html", "w", encoding="utf-8") as guestbook_file:
        guestbook_file.write(build_guestbook(ts))

    if lostrom_categories:
        artist_hub(
            "val_suss.html",
            "theme-lostrom",
            "Miniatyrer",
            "Miniatyrer med tydligt fokus på dioraman, bord och utställning.",
            "logo_suss.jpg",
            "lostrom",
            lostrom_categories,
            ts,
        )
    redirect_page("val_anti.html", "index.html", ts, "Hem", "index.html")

    for item in anti_categories + lostrom_categories:
        images = data[item["folder"]][item["cat"]]
        is_anti = "Antiart" in item["folder"]
        theme_class = "theme-anti" if is_anti else "theme-lostrom"
        artist_name = "Antiart" if is_anti else "Miniatyrer"

        card_parts = []
        for img in images:
            safe_src = img["src"].replace("'", "\\'")
            safe_title = img["title"].replace("'", "\\'")
            size_html = f'<div class="gallery-size">{html.escape(img["size"])}</div>' if img["size"] else ""
            card_parts.append(
                f'<article class="card gallery-card" onclick="openLightbox(\'{safe_src}\', \'{safe_title}\', currentGallery)">'
                f'<div class="gallery-media"><img src="{img["src"]}" alt="{img["title"]}" loading="lazy" decoding="async" /></div>'
                f'<div class="gallery-title">{img["title"]}</div>'
                f'{size_html}'
                '</article>'
            )
        cards = "".join(card_parts)

        gallery_intro = ""
        if item["folder"] == "Antiart_tavlor" and item["cat"] == "Miniart":
            gallery_intro = (
                '            <header class="gallery-intro">'
                '<h1>Miniart</h1>'
                '<p>De flesta motiven är ca 6 x 9 cm stora – därav namnet Miniart.</p>'
                '</header>\n'
            )

        lightbox_images = [
            {"src": img["src"], "title": img["title"], **({"size": img["size"]} if img["size"] else {})}
            for img in images
        ]
        lightbox_json = json.dumps(lightbox_images, ensure_ascii=True).replace("<", "\\u003c")
        page_html = f"""
<!DOCTYPE html>
<html lang="sv">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="color-scheme" content="dark" />
    <title>{artist_name} - {display_category(item['cat'])} | The Art Vault</title>
    {seo_head(item['url'], f"{artist_name} - {display_category(item['cat'])}")}
    {ICON_HEAD}
    <link rel="stylesheet" href="style.css?v={ts}" />
</head>
<body class="{theme_class}">
    {app_bar(item['url'], () if is_anti else lostrom_categories)}
    <main class="page">
        <section class="content">
{gallery_intro}            <section class="gallery-grid">{cards}</section>
        </section>
    </main>
    {LIGHTBOX_HTML}
{FOOTER_HTML}
    <script src="app.js?v={ts}"></script>
    <script>const currentGallery = {lightbox_json};</script>
</body>
</html>
"""
        with open(item["url"], "w", encoding="utf-8") as out:
            out.write(page_html)

    if "Paintings" in data.get("Antiart_tavlor", {}):
        for old_name in ("Mixed_Media", "Original"):
            redirect_page(slug_page("Antiart_tavlor", old_name), slug_page("Antiart_tavlor", "Paintings"), ts, "Paintings", "antiart_tavlor_paintings.html")

    # Omdirigeringar och dolda sidor ska inte med i sidkartan.
    public_pages = ["index.html", "om-antiart.html", "gastbok.html"]
    public_pages += [item["url"] for item in hub_order(anti_categories)]
    if VISA_LOSTROM and lostrom_categories:
        public_pages.append("val_suss.html")
        public_pages += [item["url"] for item in hub_order(lostrom_categories)]
    write_search_files(public_pages)
    print("Klart! Portalen är ombyggd med artistsektioner och mobilnavigering.")


if __name__ == "__main__":
    bygg()
