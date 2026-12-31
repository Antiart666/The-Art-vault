import hashlib
import html
import json
import os
import subprocess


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
# (inklusive Utställning Wadköping). False lämnar deras sidor orörda.
VISA_LOSTROM = False

# Mapparna i listan visas tillsammans i ett galleri under Antiart.
PAINTINGS_FOLDERS = ["Mixed_Media", "Original", "Paintings"]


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
        categories["Paintings"] = unique


ICON_HEAD = """<link rel="icon" type="image/png" href="favicon.png">
    <link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png">
    <link rel="manifest" href="manifest.json">
    <meta name="theme-color" content="#0d1117">
    <meta name="apple-mobile-web-app-title" content="The Art Vault">"""


def redirect_page(filename, target, ts):
    # Gamla länkar och bokmärken ska fortsätta fungera.
    html = f"""<!DOCTYPE html>
<html lang="sv">
<head>
    <meta charset="UTF-8" />
    <meta name="color-scheme" content="dark" />
    <meta http-equiv="refresh" content="0; url={target}" />
    <title>Sidan har flyttat</title>
    {ICON_HEAD}
    <link rel="stylesheet" href="style.css?v={ts}" />
</head>
<body class="theme-anti" data-theme="dark">
    <p>Sidan har flyttat till <a href="{target}">Paintings</a>.</p>
{FOOTER_HTML}
    <script src="app.js?v={ts}"></script>
</body>
</html>
"""
    with open(filename, "w", encoding="utf-8") as out:
        out.write(html)


def asset_version():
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
        <span id="visitor-count" aria-live="polite">Besöksräknaren är inte tillgänglig.</span>
    </footer>
"""


def app_bar(active_artist):
    hem_active = "accent" if active_artist == "home" else ""
    anti_active = "accent" if active_artist == "anti" else ""
    guestbook_active = "accent" if active_artist == "guestbook" else ""
    lostrom_active = "accent" if active_artist == "lostrom" else ""
    lostrom_link = (
        f'\n                <a class="btn {lostrom_active}" href="val_suss.html">Miniatyrer</a>'
        if VISA_LOSTROM else ""
    )
    return f"""
    <header class="top-shell">
        <img src="logga med bild.png" alt="Logga" class="top-shell-image" decoding="async" />
        <div class="top-shell-controls">
            <nav class="top-nav" aria-label="Huvudnavigation">
                <a class="btn {hem_active}" href="index.html">Hem</a>{lostrom_link}
                <a class="btn {anti_active}" href="val_anti.html">Antiart</a>
                <a class="btn {guestbook_active}" href="gastbok.html">Gästbok</a>
            </nav>
            <button class="theme-switch" type="button" data-theme-toggle aria-pressed="true" aria-label="Växla ljust och mörkt tema" onclick="toggleTheme()">
                <span class="switch-track"><span class="switch-thumb"></span></span>
                <span class="switch-label">Tema</span>
            </button>
        </div>
    </header>
    """


def artist_sidebar(items, current_url, title):
    links = "".join(
        [
            f'<a class="{"active" if item["url"] == current_url else ""}" href="{item["url"]}">{display_category(item["cat"])}</a>'
            for item in items
        ]
    )
    return f"""
    <aside class="desktop-sidebar">
        <h3>{title}</h3>
        <div class="drawer-links">{links}</div>
        <div class="drawer-links" style="margin-top:10px;">
            <a href="index.html">Hem</a>
        </div>
    </aside>
    """


def artist_drawer(items, current_url, title):
    links = "".join(
        [
            f'<a class="{"active" if item["url"] == current_url else ""}" href="{item["url"]}">{display_category(item["cat"])}</a>'
            for item in items
        ]
    )
    lostrom_link = '\n            <a href="val_suss.html">Miniatyrer nav</a>' if VISA_LOSTROM else ""
    return f"""
    <div id="drawer" class="drawer">
        <h3>{title}</h3>
        <div class="drawer-links">{links}</div>
        <div class="drawer-links" style="margin-top:10px;">
            <a href="index.html">Hem</a>{lostrom_link}
            <a href="val_anti.html">Antiart nav</a>
            <a href="gastbok.html">Gästbok</a>
        </div>
    </div>
    <div id="drawer-backdrop" class="drawer-backdrop" onclick="toggleDrawer(false)"></div>
    """


def bottom_nav(active_name, artist_url):
    return f"""
    <nav class="bottom-nav">
        <a class="{'active' if active_name == 'home' else ''}" href="index.html">Hem</a>
        <a class="{'active' if active_name == 'artist' else ''}" href="{artist_url}">{'Artister' if VISA_LOSTROM else 'Gallerier'}</a>
        <button type="button" onclick="toggleDrawer()">Meny</button>
    </nav>
    """


def build_homepage(ts, anti_items):
    if VISA_LOSTROM:
        title = "Miniatyrer och Antiart"
        artist_url = "val_suss.html"
        drawer_links = """
            <a href="val_suss.html">Miniatyrer</a>
            <a href="val_anti.html">Antiart</a>"""
        main_content = """<section class="home-showcase">
        <div class="home-stage">
            <div class="home-stage-overlay">
                <a class="home-portal-card card-lostrom" href="val_suss.html" aria-label="Öppna Loströms Miniatyrer">
                    <img src="logo_suss.jpg" alt="Loströms Miniatyrer" decoding="async" />
                    <div class="home-portal-copy">
                        <h2>Loströms Miniatyrer</h2>
                        <p>Miniatyrer och dioraman</p>
                    </div>
                </a>
                <a class="home-portal-card card-anti" href="val_anti.html" aria-label="Öppna Antiart">
                    <img src="antichrister.jpg" alt="Antiart" decoding="async" />
                    <div class="home-portal-copy">
                        <h2>Antiart</h2>
                        <p>Måleri &amp; mixed media</p>
                    </div>
                </a>
            </div>
        </div>
    </section>"""
    else:
        title = "Antiart"
        artist_url = "val_anti.html"
        drawer_links = "".join(
            f'\n            <a href="{item["url"]}">{display_category(item["cat"])}</a>'
            for item in hub_order(anti_items)
        )
        cards = "".join(hub_card(item) for item in hub_order(anti_items))
        main_content = f"""<!-- DOLD TILLFÄLLIGT: Loströms Miniatyrer. Sätt VISA_LOSTROM = True i bygg_galleriet.py. -->
    <main class="home-galleries">
        <h1>Gallerier</h1>
        <nav class="home-grid" aria-label="Gallerier">{cards}</nav>
    </main>"""
    return f"""
<!DOCTYPE html>
<html lang="sv">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="color-scheme" content="dark" />
    <title>{title}</title>
    {ICON_HEAD}
    <link rel="stylesheet" href="style.css?v={ts}" />
</head>
<body class="theme-home" data-theme="dark">
    {app_bar('home')}
    <div id="drawer" class="drawer">
        <h3>Portalmeny</h3>
        <div class="drawer-links">
            <a href="index.html">Hem</a>{drawer_links}
            <a href="gastbok.html">Gästbok</a>
        </div>
    </div>
    <div id="drawer-backdrop" class="drawer-backdrop" onclick="toggleDrawer(false)"></div>

    {main_content}

    {bottom_nav('home', artist_url)}
{FOOTER_HTML}
    <script src="app.js?v={ts}"></script>
</body>
</html>
"""


# ÄNDRA PRESENTATIONSTEXT HÄR. HTML-sidorna skrivs över vid varje bygge.
PRESENTATIONER = {
    "anti": ("Om Antiart", "Här kommer en kort presentation om Antiart..."),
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
    <title>{title}</title>
    {ICON_HEAD}
    <link rel="stylesheet" href="style.css?v={ts}" />
</head>
<body class="{body_class}" data-theme="dark">
    {app_bar(artist_key)}
    {artist_drawer(items, '', title + ' arkiv')}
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
    {bottom_nav('artist', filename)}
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
    {ICON_HEAD}
    <link rel="stylesheet" href="style.css?v={ts}" />
</head>
<body class="theme-anti" data-theme="dark">
    {app_bar('guestbook')}
    {artist_drawer([], '', 'Meny')}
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
    {bottom_nav('', 'val_anti.html')}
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

    anti_categories = []
    lostrom_categories = []
    for folder, categories in data.items():
        for cat_name in sorted(categories.keys(), key=lambda name: sort_text(display_category(name))):
            item = {"folder": folder, "cat": cat_name, "url": slug_page(folder, cat_name), "cover": categories[cat_name][0]["src"]}
            if "Antiart" in folder:
                anti_categories.append(item)
            else:
                lostrom_categories.append(item)

    anti_categories.sort(key=lambda item: sort_text(display_category(item["cat"])))
    lostrom_categories.sort(key=lambda item: sort_text(display_category(item["cat"])))

    with open("index.html", "w", encoding="utf-8") as home_file:
        home_file.write(build_homepage(ts, anti_categories))

    with open("gastbok.html", "w", encoding="utf-8") as guestbook_file:
        guestbook_file.write(build_guestbook(ts))

    if VISA_LOSTROM:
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
    artist_hub(
        "val_anti.html",
        "theme-anti",
        "Antiart",
        "Måleri, mixed media och miniart i flera kategorier.",
        "antichrister.jpg",
        "anti",
        anti_categories,
        ts,
    )

    for item in anti_categories + (lostrom_categories if VISA_LOSTROM else []):
        images = data[item["folder"]][item["cat"]]
        is_anti = "Antiart" in item["folder"]
        theme_class = "theme-anti" if is_anti else "theme-lostrom"
        artist_hub_url = "val_anti.html" if is_anti else "val_suss.html"
        artist_name = "Antiart" if is_anti else "Miniatyrer"
        artist_items = anti_categories if is_anti else lostrom_categories
        artist_key = "anti" if is_anti else "lostrom"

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
    <title>{artist_name} - {display_category(item['cat'])}</title>
    {ICON_HEAD}
    <link rel="stylesheet" href="style.css?v={ts}" />
</head>
<body class="{theme_class}" data-theme="dark">
    {app_bar(artist_key)}
    {artist_drawer(artist_items, item['url'], artist_name + ' arkiv')}
    <main class="page">
        {artist_sidebar(artist_items, item['url'], artist_name + ' arkiv')}
        <section class="content">
{gallery_intro}            <section class="gallery-grid">{cards}</section>
        </section>
    </main>
    {bottom_nav('artist', artist_hub_url)}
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
            redirect_page(slug_page("Antiart_tavlor", old_name), slug_page("Antiart_tavlor", "Paintings"), ts)
    print("Klart! Portalen är ombyggd med artistsektioner och mobilnavigering.")


if __name__ == "__main__":
    bygg()
