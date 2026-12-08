#!/usr/bin/env python3
"""Ten-pass static QA for the Ads+ pre-launch legal pages. Python standard library only."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import sys

ROOT = Path(__file__).resolve().parents[1]
FILES = ("privacy.html", "terms.html")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

class PageParser(HTMLParser):
    def __init__(self, name):
        super().__init__(convert_charrefs=True)
        self.name = name
        self.stack = []
        self.errors = []
        self.ids = set()
        self.tags = []
        self.links = []
        self.images = []
        self.headings = []
        self.attrs_by_tag = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append(tag)
        self.attrs_by_tag.setdefault(tag, []).append(attrs)
        if "id" in attrs:
            value = attrs["id"]
            if value in self.ids:
                self.errors.append("duplicate id " + repr(value))
            self.ids.add(value)
        if tag == "a":
            self.links.append(attrs)
        if tag == "img":
            self.images.append(attrs)
        if tag in ("h1", "h2", "h3"):
            self.headings.append((tag, attrs))
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.tags.append(tag)
        attrs = dict(attrs)
        if "id" in attrs:
            if attrs["id"] in self.ids:
                self.errors.append("duplicate id " + repr(attrs["id"]))
            self.ids.add(attrs["id"])

    def handle_endtag(self, tag):
        if tag in VOID:
            self.errors.append("void element unexpectedly closed: " + tag)
            return
        if not self.stack:
            self.errors.append("unexpected closing tag: " + tag)
        elif self.stack[-1] == tag:
            self.stack.pop()
        elif tag in self.stack:
            self.errors.append("mis-nested closing tag: " + tag)
            while self.stack and self.stack[-1] != tag:
                self.stack.pop()
            if self.stack:
                self.stack.pop()
        else:
            self.errors.append("closing tag without opener: " + tag)

def require(condition, message):
    if not condition:
        raise AssertionError(message)

def load():
    pages, parsers = {}, {}
    for name in FILES:
        path = ROOT / name
        require(path.is_file(), "missing file: " + name)
        source = path.read_text(encoding="utf-8")
        parser = PageParser(name)
        parser.feed(source)
        parser.close()
        if parser.stack:
            parser.errors.append("unclosed tags: " + ", ".join(parser.stack))
        pages[name] = source
        parsers[name] = parser
    return pages, parsers

def pass_1_html_structure(pages, parsers):
    for name, parser in parsers.items():
        require(not parser.errors, name + ": " + "; ".join(parser.errors))
        require(parser.tags.count("html") == 1 and parser.tags.count("head") == 1 and parser.tags.count("body") == 1,
                name + ": incorrect document skeleton")
        require(sum(1 for tag, _ in parser.headings if tag == "h1") == 1, name + ": exactly one H1 required")
        require(sum(1 for tag, _ in parser.headings if tag == "h2") >= 10, name + ": missing section headings")
        require("id=\"main-content\"" in pages[name], name + ": main landmark id missing")

def pass_2_metadata_freshness(pages, parsers):
    for name, source in pages.items():
        parser = parsers[name]
        meta = {item.get("name", "").lower(): item.get("content", "") for item in parser.attrs_by_tag.get("meta", [])}
        require(parser.attrs_by_tag["html"][0].get("lang") == "en", name + ": language not set")
        require(bool(parser.attrs_by_tag.get("title")), name + ": title missing")
        require(bool(meta.get("description")) and bool(meta.get("viewport")), name + ": description or viewport missing")
        require("noindex" in meta.get("robots", "") and "nofollow" in meta.get("robots", ""), name + ": draft must stay noindex,nofollow")
        require("Version:</strong> 1.1" in source and "Reviewed:</strong> 8 December 2026" in source,
                name + ": version/review date is stale")

def pass_3_accessibility(pages, parsers):
    for name, source in pages.items():
        parser = parsers[name]
        require('class="skip-link" href="#main-content"' in source, name + ": skip link missing")
        require(":focus-visible" in source and ".skip-link:focus" in source, name + ": keyboard focus indicator missing")
        nav_labels = [item.get("aria-label") for item in parser.attrs_by_tag.get("nav", [])]
        require("Legal documents" in nav_labels and "Page sections" in nav_labels, name + ": accessible navigation labels missing")
        require(all(bool(item.get("alt")) for item in parser.images), name + ": image alternative text missing")
        require(all(bool(item.get("scope")) for item in parser.attrs_by_tag.get("th", [])), name + ": table header scope missing")
        require(any(item.get("aria-current") == "page" for item in parser.links), name + ": current document state missing")
        toc = parser.attrs_by_tag.get("nav", [])
        section_nav = next((x for x in toc if x.get("aria-label") == "Page sections"), {})
        require(section_nav.get("id") == "toc", name + ": static section navigation missing")

def pass_4_responsive_and_motion(pages, parsers):
    for name, source in pages.items():
        require("@media(max-width:850px)" in source and "@media(max-width:480px)" in source,
                name + ": mobile breakpoints missing")
        require("prefers-reduced-motion:reduce" in source, name + ": reduced-motion support missing")
        require("overflow-x:auto" in source, name + ": overflow-safe mobile layout missing")
        require("position:sticky" in source, name + ": desktop TOC styling missing")

def pass_5_links_and_assets(pages, parsers):
    for name, parser in parsers.items():
        for item in parser.links:
            href = item.get("href", "")
            require(bool(href), name + ": empty link")
            if item.get("target") == "_blank":
                rel = set(item.get("rel", "").lower().split())
                require({"noopener", "noreferrer"}.issubset(rel), name + ": external new-tab link missing safe rel")
            parsed = urlsplit(href)
            if parsed.scheme or href.startswith("#"):
                continue
            local = parsed.path.lstrip("/") if parsed.path.startswith("/") else parsed.path
            if local:
                require((ROOT / local).is_file(), name + ": broken local link " + href)
            if parsed.fragment:
                require(parsed.fragment in parser.ids, name + ": broken fragment " + href)
        for item in parser.images:
            src = item.get("src", "")
            if src:
                local = src.lstrip("/") if src.startswith("/") else src
                require((ROOT / local).is_file(), name + ": missing image asset " + src)
        require('href="/privacy.html"' in pages[name] and 'href="/terms.html"' in pages[name],
                name + ": cross-document navigation missing")

def pass_6_personal_privacy_and_contacts(pages, parsers):
    forbidden = ("shouryepratapsingh@gmail.com", "Laxmi", "10 December 2026", "person who is under 18")
    for name, source in pages.items():
        for value in forbidden:
            require(value not in source, name + ": private/unconfirmed personal detail found: " + value)
        require("not yet been confirmed" in source or "not yet been formally appointed" in source,
                name + ": unverified official contact or appointment must remain a launch gate")
        require("Grievance Officer" in source, name + ": grievance officer process missing")
    require("aged 18 or older" in pages["terms.html"], "customer eligibility rule missing")
    require("founder" not in pages["privacy.html"].lower(), "founder identity/age must not be disclosed")

def pass_7_privacy_data_accuracy(pages, parsers):
    source = pages["privacy.html"].lower()
    for value in ("chatgpt", "claude", "gemini", "neon", "render", "firebase", "msg91", "upstash", "30-day", "24-hour"):
        require(value in source, "privacy data/provider disclosure missing: " + value)
    require("do not contain prompt text or ai response text" in source, "prompt/response payload statement missing")
    require("not a completed live" in source or "not a completed" in source, "source-only/live-audit caveat missing")
    require("encryption at rest" in source and "not an independent security certification" in source,
            "security limitations not described")
    require("cert-in" in source and "not a blanket" in source, "CERT-In retention must not be generalized")

def pass_8_legal_timeline_and_citations(pages, parsers):
    for name, source in pages.items():
        for value in ("8 December 2026", "13 November 2026", "13 May 2027", "1 January 2027",
                      "G.S.R. 843(E)", "G.S.R. 846(E)", "G.S.R. 789(E)"):
            require(value in source, name + ": legal timeline reference missing: " + value)
        for url in ("egazette.gov.in/WriteReadData/2025/267647.pdf",
                    "egazette.gov.in/WriteReadData/2025/267650.pdf",
                    "E%20Commerce%20Amendment%20Rules%202026"):
            require(url in source, name + ": primary legal source link missing: " + url)
        require("SPDI Rules" in source and "CERT-In" in source, name + ": current-law assessment missing")

def pass_9_product_terms_accuracy(pages, parsers):
    source = pages["terms.html"].lower()
    for value in ("65%", "5,000 milliseconds", "30 days", "₹20", "manual/admin processing",
                  "separate cpc charge was not found", "client-reported"):
        require(value in source, "product terms missing or inconsistent: " + value)
    require("not a live earnings guarantee" in source, "reward guarantee disclaimer missing")
    require("must not collect advertiser payments" in source and "refund" in source,
            "advertiser checkout/refund blocker missing")
    require("campaign pricing model" in source or "pricing model" in source, "campaign pricing status missing")

def pass_10_launch_gates(pages, parsers):
    for name, source in pages.items():
        lower = source.lower()
        require("pre-launch draft only" in lower, name + ": draft warning missing")
        require("before launch" in lower, name + ": launch gates missing")
        require("not yet been verified" in lower or "not yet been confirmed" in lower,
                name + ": unverified facts presented as confirmed")
        require("noindex,nofollow" in lower, name + ": search indexing block missing")
        require("not approved by" in lower or "not a completed legal review" in lower,
                name + ": legal review status missing")

def main():
    pages, parsers = load()
    passes = [
        ("HTML structure and nesting", pass_1_html_structure),
        ("metadata and document freshness", pass_2_metadata_freshness),
        ("accessibility and navigation", pass_3_accessibility),
        ("mobile layout and reduced motion", pass_4_responsive_and_motion),
        ("internal links and bundled assets", pass_5_links_and_assets),
        ("personal privacy and contact disclosures", pass_6_personal_privacy_and_contacts),
        ("source-based privacy and security accuracy", pass_7_privacy_data_accuracy),
        ("Indian legal timeline and official citations", pass_8_legal_timeline_and_citations),
        ("Ads+ billing and reward accuracy", pass_9_product_terms_accuracy),
        ("launch gates and draft status", pass_10_launch_gates),
    ]
    failed = []
    for index, (label, function) in enumerate(passes, 1):
        try:
            function(pages, parsers)
            print("PASS %d/10 %s" % (index, label))
        except Exception as exc:
            failed.append((index, label, str(exc)))
            print("FAIL %d/10 %s: %s" % (index, label, exc))
    if failed:
        print("FAILED: %d of 10 audit passes" % len(failed))
        sys.exit(1)
    print("SUCCESS: 10/10 static audit passes")

if __name__ == "__main__":
    main()
