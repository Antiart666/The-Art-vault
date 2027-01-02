import ast
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
from urllib.robotparser import RobotFileParser


SCRIPT = Path(__file__).with_name("bygg_galleriet.py")


class GalleryBuildTest(unittest.TestCase):
    def test_google_verification_file_survives_build(self):
        name = "googlec60cbe2d5f543c36.html"
        verification = SCRIPT.with_name(name)
        expected = verification.read_bytes()
        self.assertEqual(expected.rstrip(b"\r\n"), f"google-site-verification: {name}".encode())

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copy(SCRIPT, root / SCRIPT.name)
            shutil.copy(verification, root / name)
            for asset in ("style.css", "app.js"):
                (root / asset).write_text("", encoding="utf-8")
            for _ in range(2):
                subprocess.run(
                    ["python", str(root / SCRIPT.name)], cwd=root, check=True,
                    capture_output=True, text=True,
                )
                self.assertEqual((root / name).read_bytes(), expected)

    def test_bilingual_presentation_survives_build(self):
        class PresentationParser(HTMLParser):
            def __init__(self):
                super().__init__()
                self.language = None
                self.in_paragraph = False
                self.paragraphs = {"sv": [], "en": []}
                self.signature_after_english = False

            def handle_starttag(self, tag, attrs):
                attrs = dict(attrs)
                if tag == "div" and attrs.get("class") == "about-language":
                    self.language = attrs["lang"]
                if tag == "p" and self.language:
                    self.in_paragraph = True
                    self.paragraphs[self.language].append("")
                if tag == "img" and attrs.get("class") == "about-signature":
                    self.signature_after_english = (
                        self.paragraphs["en"][-1] == "/ Antichrister"
                        and attrs.get("src") == "logga gild.png"
                    )

            def handle_data(self, data):
                if self.in_paragraph:
                    self.paragraphs[self.language][-1] += data

            def handle_endtag(self, tag):
                if tag == "p":
                    self.in_paragraph = False
                if tag == "div":
                    self.language = None

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copy(SCRIPT, root / SCRIPT.name)
            for asset in ("style.css", "app.js"):
                (root / asset).write_text("", encoding="utf-8")
            subprocess.run(
                ["python", str(root / SCRIPT.name)], cwd=root, check=True,
                capture_output=True, text=True,
            )
            index = (root / "index.html").read_text(encoding="utf-8")
            self.assertIn('href="om-antiart.html"', index)
            self.assertIn('src="logga med bild.png?v=2"', index)
            self.assertNotIn('class="about-language"', index)
            self.assertNotIn('class="about-signature"', index)
            home_intro = index.split('<main class="home-galleries">', 1)[1].split(
                '<div class="home-grid">', 1)[0]
            self.assertIn('<h1 class="visually-hidden">The Art Vault</h1>', home_intro)
            self.assertNotIn('<p', home_intro)
            about = (root / "om-antiart.html").read_text(encoding="utf-8")
            header = about.split("</header>", 1)[0]
            for url in ("index.html", "antiart_tavlor_paintings.html",
                        "antiart_tavlor_miniart.html", "antiart_tavlor_diverse.html",
                        "gastbok.html"):
                self.assertIn(f'href="{url}"', header)
            self.assertLess(about.index('lang="sv"', about.index('class="about-language"')),
                            about.index('lang="en"', about.index('class="about-language"')))
            parser = PresentationParser()
            parser.feed(about)
            self.assertEqual(parser.paragraphs["sv"], [
                "Hej, vad roligt att du har hittat hit!",
                "På den här sidan har jag samlat de tavlor och annat som jag har skapat under de senaste åren. Sedan barnsben har jag haft ett stort intresse för bild, både rörlig och stilla. Inspirationen är lika delar Monty Python, allsköns popkultur, skräckfilm, litteratur och annan konst.",
                "Jag målar främst med akryl för att få fram de bilder jag ser i huvudet. Det blir en salig blandning av montage, absurda sammankopplingar och landskap som ofta innehåller något oväntat. Trots att de flesta av mina tavlor är små till storleken är motiven desto större. Jag hoppas att du som tittar på mina bilder får anledning att le lite – och upptäcka det stora i det lilla formatet.",
                "Skriv gärna något i gästboken!",
                "/ Antichrister",
            ])
            self.assertEqual(parser.paragraphs["en"], [
                "Hi, so glad you found your way here!",
                "On this page, I've gathered the paintings and other creations I've made over the past few years. Ever since childhood, I've had a deep fascination with imagery, both moving and still. My inspiration is equal parts Monty Python, all manner of pop culture, horror cinema, literature, and other art.",
                "I work primarily in acrylics to bring the images I see in my head to life. The result is a wild mix of montages, absurd juxtapositions, and landscapes that often hide something unexpected. Even though most of my paintings are small in size, the subjects are all the bigger. I hope that as you look through my work, you'll find reason to smile—and discover something grand in the small format.",
                "Feel free to leave a note in the guestbook!",
                "/ Antichrister",
            ])
            self.assertTrue(parser.signature_after_english)

    def test_stylesheet_cache_version_changes_with_css(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copy(SCRIPT, root / SCRIPT.name)
            (root / "style.css").write_text("before", encoding="utf-8")
            (root / "app.js").write_text("", encoding="utf-8")

            def build_versions():
                subprocess.run(
                    ["python", str(root / SCRIPT.name)], cwd=root, check=True,
                    capture_output=True, text=True,
                )
                versions = []
                for page in ("index.html", "val_anti.html", "om-antiart.html"):
                    html = (root / page).read_text(encoding="utf-8")
                    match = re.search(r'href="style\.css\?v=([0-9a-f]+)"', html)
                    self.assertIsNotNone(match, page)
                    versions.append(match.group(1))
                self.assertEqual(len(set(versions)), 1)
                return versions[0]

            original = build_versions()
            (root / "style.css").write_text("after", encoding="utf-8")
            self.assertNotEqual(original, build_versions())

    def test_order_and_paintings_deduplication(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = SCRIPT.read_text(encoding="utf-8")
            (root / SCRIPT.name).write_text(
                source.replace("VISA_LOSTROM = False", "VISA_LOSTROM = True"),
                encoding="utf-8",
            )
            for asset in ("style.css", "app.js"):
                (root / asset).write_text("", encoding="utf-8")

            def git(*args, env=None):
                return subprocess.run(
                    ["git", *args], cwd=root, env=env, check=True,
                    capture_output=True, text=True,
                )

            def image(path, content):
                file = root / path
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(content)
                return file

            def commit(timestamp):
                env = os.environ.copy()
                env.update({
                    "GIT_AUTHOR_NAME": "Test",
                    "GIT_AUTHOR_EMAIL": "test@example.com",
                    "GIT_COMMITTER_NAME": "Test",
                    "GIT_COMMITTER_EMAIL": "test@example.com",
                    "GIT_AUTHOR_DATE": f"@{timestamp} +0000",
                    "GIT_COMMITTER_DATE": f"@{timestamp} +0000",
                })
                git("add", "Antiart_tavlor", "Loströms_miniatyrer")
                git("commit", "-m", "images", env=env)

            git("init", "-q")
            image("Antiart_tavlor/Mixed_Media/same.jpg", b"old")
            image("Antiart_tavlor/Mixed_Media/duplicate.jpg", b"same content")
            image("Antiart_tavlor/Mixed_Media/old.jpg", b"old unique")
            image("Antiart_tavlor/Mixed_Media/Washday of the gods (1).jpg", b"washday")
            image("Antiart_tavlor/Mixed_Media/A ride in the sky2.jpg", b"sky")
            image("Antiart_tavlor/Original/Scooter of the gods.jpg", b"scooter")
            image("Antiart_tavlor/Miniart/Im outta here.jpg", b"im outta here")
            image("Antiart_tavlor/Diverse/Bang bang  (1).jpg", b"bang bang")
            image("Antiart_tavlor/Miniart/small.jpg", b"miniart")
            image("Loströms_miniatyrer/Miniart/other.jpg", b"other miniart")
            image("Loströms_miniatyrer/Bord/older.jpg", b"older")
            commit(1700000000)

            image("Antiart_tavlor/Original/same.jpg", b"different content")
            image("Antiart_tavlor/Paintings/new #name.jpg", b"same content")
            image("Antiart_tavlor/Mixed_Media/Pew pew!.jpg", b"pew")
            image("Loströms_miniatyrer/Bord/newer.jpg", b"newer")
            commit(1700000100)
            untracked = image("Antiart_tavlor/Original/untracked.jpg", b"untracked")
            os.utime(untracked, (1800000000, 1800000000))

            subprocess.run(
                ["python", str(root / SCRIPT.name)], cwd=root, check=True,
                capture_output=True, text=True,
            )

            robots = RobotFileParser()
            robots.parse((root / "robots.txt").read_text(encoding="utf-8").splitlines())
            for bot in ("GPTBot", "ChatGPT-User", "CCBot", "anthropic-ai", "ClaudeBot",
                        "Google-Extended", "Applebot-Extended", "Bytespider", "FacebookBot"):
                self.assertFalse(robots.can_fetch(bot, "/image.jpg"), bot)
            for bot in ("Googlebot", "Googlebot-Image", "Bingbot"):
                self.assertTrue(robots.can_fetch(bot, "/image.jpg"), bot)
            self.assertEqual(robots.site_maps(), ["https://the-art-vault-six.vercel.app/sitemap.xml"])

            for page in root.glob("*.html"):
                page_html = page.read_text(encoding="utf-8")
                head = page_html.split("<head>", 1)[1].split("</head>", 1)[0]
                self.assertIn('<meta name="robots" content="noai, noimageai">', head, page.name)
                self.assertIn('<meta name="copyright" content="© Antichrister / Antiart. All rights reserved.">', head, page.name)
                footer = page_html.split('<footer class="site-footer">', 1)[1].split("</footer>", 1)[0]
                self.assertTrue(footer.strip().endswith(
                    '<p class="footer-copyright">© 2027 Antiart / Antichrister. All rights reserved. No AI training permitted.</p>'
                ), page.name)

            for page in ("index.html", "om-antiart.html", "val_anti.html", "val_suss.html",
                         "antiart_tavlor_paintings.html", "miniatyrer_bord.html",
                         "gastbok.html"):
                page_html = (root / page).read_text(encoding="utf-8")
                self.assertIn('id="visitor-count"', page_html, page)
                footer = page_html.split('<footer class="site-footer">', 1)[1].split("</footer>", 1)[0]
                self.assertIn(
                    '<a href="https://the-vault-of-antichrister.vercel.app/" target="_blank" rel="noopener noreferrer">'
                    '<span class="footer-icon"><img class="footer-vault-logo" src="vault-logo.png" alt="The Vault of Antichrister" /></span>'
                    '<span aria-hidden="true">The Vault of Antichrister</span></a>',
                    footer, page,
                )
                self.assertIn(
                    '<a href="https://www.instagram.com/antichrister_antiart/" target="_blank" rel="noopener noreferrer">\n'
                    '              <span class="footer-icon">\n'
                    '                <svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 24 24" '
                    'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
                    'stroke-linejoin="round" aria-hidden="true">\n'
                    '                  <rect x="2" y="2" width="20" height="20" rx="5" ry="5"></rect>\n'
                    '                  <path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z"></path>\n'
                    '                  <line x1="17.5" y1="6.5" x2="17.51" y2="6.5"></line>\n'
                    '                </svg>\n'
                    '              </span>\n'
                    '              <span>antichrister_antiart</span>\n'
                    '            </a>',
                    footer, page,
                )
                self.assertIn('href="gastbok.html"', page_html, page)
                self.assertIn('<meta name="color-scheme" content="dark" />', page_html, page)
                self.assertNotIn('data-theme-toggle', page_html, page)
            guestbook = (root / "gastbok.html").read_text(encoding="utf-8")
            index = (root / "index.html").read_text(encoding="utf-8")
            self.assertIn(
                '<a class="hub-card" href="antiart_tavlor_paintings.html">'
                '<img src="Antiart_tavlor/Original/Scooter of the gods.jpg"',
                index,
            )
            self.assertIn('<body class="theme-anti hub-anti">', index)
            self.assertIn(
                '<a class="hub-card" href="om-antiart.html">\n'
                '                <img src="antichrister.jpg" alt="Porträtt, Antiart" decoding="async" />\n'
                '                <h2 class="hub-card-title">Om Antiart'
                '<img class="arrow-logo" src="logga gild.png" alt="Nästa" /></h2>\n'
                '            </a>',
                index,
            )
            self.assertNotIn("Läs mer om Antiart", index)
            self.assertIn('content="0; url=index.html"', (root / "val_anti.html").read_text(encoding="utf-8"))
            for page, active in (
                ("index.html", "index.html"),
                ("antiart_tavlor_paintings.html", "antiart_tavlor_paintings.html"),
                ("antiart_tavlor_miniart.html", "antiart_tavlor_miniart.html"),
                ("gastbok.html", "gastbok.html"),
                ("miniatyrer_bord.html", "miniatyrer_bord.html"),
            ):
                page_html = (root / page).read_text(encoding="utf-8")
                header = page_html.split("</header>", 1)[0]
                for url in ("index.html", "antiart_tavlor_paintings.html",
                            "antiart_tavlor_miniart.html", "antiart_tavlor_diverse.html",
                            "gastbok.html"):
                    self.assertIn(f'href="{url}"', header, page)
                self.assertIn(f'aria-current="page" href="{active}"', header, page)
                self.assertNotIn('class="desktop-sidebar"', page_html, page)
                self.assertNotIn('class="bottom-nav"', page_html, page)
                self.assertNotIn('id="drawer"', page_html, page)
            self.assertNotIn("hub-anti", (root / "antiart_tavlor_paintings.html").read_text(encoding="utf-8"))
            self.assertNotIn("hub-anti", (root / "val_suss.html").read_text(encoding="utf-8"))
            for marker in ('id="guestbook-form"', 'id="guestbook-prev"',
                           'id="guestbook-next"', 'alt="Föregående sida"',
                           'alt="Nästa sida"'):
                self.assertIn(marker, guestbook)

            def gallery(filename):
                html = (root / filename).read_text(encoding="utf-8")
                match = re.search(r"const currentGallery = (.*?);</script>", html)
                self.assertIsNotNone(match)
                images = ast.literal_eval(match.group(1))
                cards = re.findall(r'<div class="gallery-media"><img src="([^"]+)"', html)
                self.assertEqual(cards, [item["src"] for item in images])
                return [item["src"] for item in images]

            self.assertEqual(gallery("antiart_tavlor_paintings.html"), [
                "Antiart_tavlor/Mixed_Media/Washday of the gods (1).jpg",
                "Antiart_tavlor/Original/Scooter of the gods.jpg",
                "Antiart_tavlor/Mixed_Media/Pew pew!.jpg",
                "Antiart_tavlor/Original/untracked.jpg",
                "Antiart_tavlor/Paintings/new %23name.jpg",
                "Antiart_tavlor/Original/same.jpg",
                "Antiart_tavlor/Mixed_Media/A ride in the sky2.jpg",
                "Antiart_tavlor/Mixed_Media/old.jpg",
            ])
            for page, title, src in (
                ("antiart_tavlor_paintings.html", "A ride in the sky 2",
                 "Antiart_tavlor/Mixed_Media/A ride in the sky2.jpg"),
                ("antiart_tavlor_miniart.html", "I'm outta here",
                 "Antiart_tavlor/Miniart/Im outta here.jpg"),
                ("antiart_tavlor_diverse.html", "Bang bang (1)",
                 "Antiart_tavlor/Diverse/Bang bang  (1).jpg"),
            ):
                page_html = (root / page).read_text(encoding="utf-8")
                self.assertIn(f'<div class="gallery-title">{title}</div>', page_html)
                self.assertIn(f'src="{src}"', page_html)
            self.assertEqual(gallery("miniatyrer_bord.html"), [
                "Loströms_miniatyrer/Bord/newer.jpg",
                "Loströms_miniatyrer/Bord/older.jpg",
            ])
            note = "De flesta motiven är ca 6 x 9 cm stora – därav namnet Miniart."
            html = (root / "antiart_tavlor_miniart.html").read_text(encoding="utf-8")
            self.assertLess(html.index("<h1>Miniart</h1>"), html.index(note))
            self.assertLess(html.index(note), html.index('<section class="gallery-grid">'))
            for other_page in ("antiart_tavlor_paintings.html", "miniatyrer_miniart.html"):
                self.assertNotIn(note, (root / other_page).read_text(encoding="utf-8"))

            (root / "storlekar.txt").write_text(
                "# Mått\nsame.jpg = 40x50 cm\nold.jpg = \n"
                "new #name.jpg = 10 x 20 & <30> cm\n",
                encoding="utf-8",
            )
            subprocess.run(
                ["python", str(root / SCRIPT.name)], cwd=root, check=True,
                capture_output=True, text=True,
            )
            html = (root / "antiart_tavlor_paintings.html").read_text(encoding="utf-8")
            self.assertIn('<div class="gallery-size">40x50 cm</div>', html)
            self.assertIn('<div class="gallery-size">10 x 20 &amp; &lt;30&gt; cm</div>', html)
            self.assertEqual(html.count('class="gallery-size"'), 2)
            images = json.loads(re.search(r"const currentGallery = (.*?);</script>", html).group(1))
            by_title = {item["title"]: item for item in images}
            self.assertEqual(by_title["same"]["size"], "40x50 cm")
            self.assertEqual(by_title["new #name"]["size"], "10 x 20 & <30> cm")
            self.assertNotIn("size", by_title["old"])
            self.assertNotIn("size", by_title["untracked"])

            # Dolt läge: inga länkar från Antiart, men även dolda sidor byggs om.
            (root / SCRIPT.name).write_text(
                source.replace("VISA_LOSTROM = True", "VISA_LOSTROM = False"),
                encoding="utf-8",
            )
            (root / "val_suss.html").write_text("orörd", encoding="utf-8")
            (root / "miniatyrer_bord.html").write_text("orörd", encoding="utf-8")
            subprocess.run(
                ["python", str(root / SCRIPT.name)], cwd=root, check=True,
                capture_output=True, text=True,
            )
            for page in ("val_suss.html", "miniatyrer_bord.html"):
                page_html = (root / page).read_text(encoding="utf-8")
                self.assertNotEqual(page_html, "orörd")
                self.assertNotIn('class="desktop-sidebar"', page_html)
                self.assertIn('href="antiart_tavlor_paintings.html"', page_html)
            for page in ("index.html", "val_anti.html", "antiart_tavlor_paintings.html"):
                html = (root / page).read_text(encoding="utf-8")
                self.assertNotIn('href="val_suss.html"', html)
            index = (root / "index.html").read_text(encoding="utf-8")
            self.assertIn('href="antiart_tavlor_miniart.html"', index)

            # Dolda sidor och omdirigeringar hör inte hemma i sidkartan.
            sitemap = (root / "sitemap.xml").read_text(encoding="utf-8")
            self.assertIn("/antiart_tavlor_paintings.html</loc>", sitemap)
            for hidden in ("val_anti", "val_suss", "miniatyrer_bord", "mixed_media"):
                self.assertNotIn(hidden, sitemap)

            (root / "Antiart_tavlor/Original/Scooter of the gods.jpg").unlink()
            result = subprocess.run(
                ["python", str(root / SCRIPT.name)], cwd=root,
                capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Omslagsbilden saknas", result.stderr)


if __name__ == "__main__":
    unittest.main()
