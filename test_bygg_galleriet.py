import ast
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("bygg_galleriet.py")


class GalleryBuildTest(unittest.TestCase):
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
                for page in ("index.html", "val_anti.html"):
                    html = (root / page).read_text(encoding="utf-8")
                    match = re.search(r'href="style\.css\?v=([0-9a-f]+)"', html)
                    self.assertIsNotNone(match, page)
                    versions.append(match.group(1))
                self.assertEqual(versions[0], versions[1])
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
            image("Antiart_tavlor/Miniart/small.jpg", b"miniart")
            image("Loströms_miniatyrer/Miniart/other.jpg", b"other miniart")
            image("Loströms_miniatyrer/Bord/older.jpg", b"older")
            commit(1700000000)

            image("Antiart_tavlor/Original/same.jpg", b"different content")
            image("Antiart_tavlor/Paintings/new #name.jpg", b"same content")
            image("Loströms_miniatyrer/Bord/newer.jpg", b"newer")
            commit(1700000100)
            untracked = image("Antiart_tavlor/Original/untracked.jpg", b"untracked")
            os.utime(untracked, (1800000000, 1800000000))

            subprocess.run(
                ["python", str(root / SCRIPT.name)], cwd=root, check=True,
                capture_output=True, text=True,
            )

            for page in ("index.html", "val_anti.html", "val_suss.html",
                         "antiart_tavlor_paintings.html", "miniatyrer_bord.html",
                         "gastbok.html"):
                page_html = (root / page).read_text(encoding="utf-8")
                self.assertIn('id="visitor-count"', page_html, page)
                self.assertIn('href="gastbok.html"', page_html, page)
                self.assertIn('<meta name="color-scheme" content="dark" />', page_html, page)
                self.assertNotIn('data-theme-toggle', page_html, page)
            guestbook = (root / "gastbok.html").read_text(encoding="utf-8")
            index = (root / "index.html").read_text(encoding="utf-8")
            self.assertIn('<body class="theme-anti hub-anti">', index)
            self.assertIn("<h2>Om Antiart</h2>", index)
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
                "Antiart_tavlor/Original/untracked.jpg",
                "Antiart_tavlor/Paintings/new %23name.jpg",
                "Antiart_tavlor/Original/same.jpg",
                "Antiart_tavlor/Mixed_Media/old.jpg",
            ])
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


if __name__ == "__main__":
    unittest.main()
