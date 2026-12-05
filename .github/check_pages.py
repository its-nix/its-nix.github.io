from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class LocalLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in {"href", "src"} and value:
                url = urlsplit(value)
                if url.path and not url.scheme and not url.netloc:
                    self.paths.append(unquote(url.path))


root = Path.cwd()
for required in ["index.html", "privacy/index.html"]:
    if not (root / required).is_file():
        raise SystemExit(f"Missing published page: {required}")

for page in root.rglob("*.html"):
    links = LocalLinks()
    links.feed(page.read_text(encoding="utf-8"))
    links.close()
    for path in links.paths:
        target = root / path.lstrip("/") if path.startswith("/") else page.parent / path
        if target.is_dir():
            target = target / "index.html"
        if not target.resolve().is_relative_to(root) or not target.is_file():
            raise SystemExit(f"{page.relative_to(root)}: invalid local target {path}")
