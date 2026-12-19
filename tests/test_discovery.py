"""Check the deployment directory and a fresh build independently."""
import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://" + (ROOT / "docs/CNAME").read_text().strip()


class DiscoveryTests(unittest.TestCase):
    def check_output(self, directory: Path) -> None:
        pages = [directory / "index.html", *sorted(directory.glob("papers/*.html"))]
        about = directory / "about.html"
        if about.is_file():
            pages.append(about)
        expected: list[str] = []
        for page in pages:
            relative = "" if page.name == "index.html" else page.relative_to(directory).as_posix()
            url = SITE + "/" + quote(relative)
            expected.append(url)
            head = page.read_text(encoding="utf-8").split("</head>", 1)[0]
            self.assertEqual(re.findall(r'<link rel="canonical" href="([^"]+)">', head), [url])
            self.assertNotRegex(head, r"favicon-(16x16|32x32)\.png")
        urls = ET.parse(directory / "sitemap.xml").findall("{*}url/{*}loc")
        self.assertCountEqual([node.text for node in urls], expected)
        self.assertIn(f"Sitemap: {SITE}/sitemap.xml", (directory / "robots.txt").read_text().splitlines())

    def test_published_directory(self) -> None:
        self.check_output(ROOT / "docs")

    def test_build_and_remove_paper(self) -> None:
        from src.website_generator import WebsiteGenerator

        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            generator = WebsiteGenerator(tmp)
            generator.generate_website([{"arxiv_id": "test/1", "title": "Test", "summary": "Summary",
                                         "authors": ["Author"], "published": "2024-01-01",
                                         "medical_domains": ["Other"], "categories": [], "keywords": [], "relevance_score": 0.8}], {})
            self.check_output(directory)
            (directory / "papers/test_1.html").unlink()
            generator.generate_discovery_files()
            self.check_output(directory)
            (directory / "index.html").unlink()
            with self.assertRaises(FileNotFoundError):
                generator.generate_discovery_files()
