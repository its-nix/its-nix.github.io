from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class LocalLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = []
        self.open_sections = []
        self.seen_sections = []
        self.text_sections = set()
        self.svg_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag == "svg":
            self.svg_depth += 1
        parents = {"html": None, "head": "html", "title": "head", "body": "html"}
        if not self.svg_depth and tag in parents:
            parent = self.open_sections[-1] if self.open_sections else None
            if parent != parents[tag] or tag in self.seen_sections:
                raise ValueError(f"Unexpected <{tag}>")
            self.open_sections.append(tag)
            self.seen_sections.append(tag)
        for key, value in attrs:
            if key in {"href", "src"} and value:
                url = urlsplit(value)
                if url.path and not url.scheme and not url.netloc:
                    self.paths.append(unquote(url.path))

    def handle_endtag(self, tag):
        if self.svg_depth:
            if tag == "svg":
                self.svg_depth -= 1
            return
        if tag in {"html", "head", "title", "body"}:
            if not self.open_sections or self.open_sections.pop() != tag:
                raise ValueError(f"Unexpected </{tag}>")

    def handle_data(self, data):
        if self.open_sections and data.strip():
            self.text_sections.add(self.open_sections[-1])


root = Path.cwd()
for required in ["index.html", "privacy/index.html"]:
    if not (root / required).is_file():
        raise SystemExit(f"Missing published page: {required}")

for page in root.rglob("*.html"):
    links = LocalLinks()
    try:
        links.feed(page.read_text(encoding="utf-8"))
        links.close()
    except ValueError as error:
        raise SystemExit(f"{page.relative_to(root)}: {error}") from error
    if (links.open_sections or links.seen_sections != ["html", "head", "title", "body"]
            or not {"title", "body"} <= links.text_sections):
        raise SystemExit(f"{page.relative_to(root)}: incomplete HTML document")
    for path in links.paths:
        # GitHub Pages publishes main:/ at https://its-nix.github.io/.
        target = root / path.lstrip("/") if path.startswith("/") else page.parent / path
        if path.endswith("/") or target.is_dir():
            target = target / "index.html"
        if not target.resolve().is_relative_to(root) or not target.is_file():
            raise SystemExit(f"{page.relative_to(root)}: invalid local target {path}")
