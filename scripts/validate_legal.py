#!/usr/bin/env python3
"""Forty-point release audit for the public Ads+ legal pages (Python stdlib only)."""
from html.parser import HTMLParser
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
FILES = {"privacy": "privacy.html", "terms": "terms.html"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

def must(condition, message):
    if not condition:
        raise AssertionError(message)

class PageParser(HTMLParser):
    def __init__(self, label):
        super().__init__(convert_charrefs=True)
        self.label = label
        self.tags = []
        self.stack = []
        self.errors = []
        self.ids = {}
        self.links = []
        self.images = []
        self.headings = []
        self.tables = []
        self.current_heading = None
        self.current_table = None
        self.attrs_by_tag = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append(tag)
        self.attrs_by_tag.setdefault(tag, []).append(attrs)
        if "id" in attrs:
            value = attrs["id"]
            self.ids.setdefault(value, 0)
            self.ids[value] += 1
        if tag == "a":
            self.links.append(attrs)
        if tag == "img":
            self.images.append(attrs)
        if tag in ("h1", "h2", "h3"):
            self.current_heading = {"tag": tag, "attrs": attrs, "text": ""}
            self.headings.append(self.current_heading)
        if tag == "table":
            self.current_table = {"headers": [], "rows": 0}
            self.tables.append(self.current_table)
        if tag == "th" and self.current_table is not None:
            self.current_table["headers"].append(attrs)
        if tag == "tr" and self.current_table is not None:
            self.current_table["rows"] += 1
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.tags.append(tag)
        attrs = dict(attrs)
        if "id" in attrs:
            value = attrs["id"]
            self.ids.setdefault(value, 0)
            self.ids[value] += 1

    def handle_endtag(self, tag):
        if tag in VOID:
            self.errors.append("void element closed: " + tag)
            return
        if not self.stack:
            self.errors.append("unexpected close tag: " + tag)
        elif self.stack[-1] == tag:
            self.stack.pop()
        elif tag in self.stack:
            self.errors.append("mis-nested close tag: " + tag)
            while self.stack and self.stack[-1] != tag:
                self.stack.pop()
            if self.stack:
                self.stack.pop()
        else:
            self.errors.append("close tag without opener: " + tag)
        if tag in ("h1", "h2", "h3"):
            self.current_heading = None
        if tag == "table":
            self.current_table = None

    def handle_data(self, data):
        if self.current_heading is not None:
            self.current_heading["text"] += data

def load():
    pages, parsers = {}, {}
    for key, filename in FILES.items():
        path = ROOT / filename
        must(path.is_file(), "required file missing: " + filename)
        content = path.read_text(encoding="utf-8")
        parser = PageParser(key)
        parser.feed(content)
        parser.close()
        if parser.stack:
            parser.errors.append("unclosed tags: " + ", ".join(parser.stack))
        pages[key] = content
        parsers[key] = parser
    return pages, parsers

def meta_map(parser):
    by_name = {}
    by_property = {}
    for item in parser.attrs_by_tag.get("meta", []):
        if "name" in item:
            by_name[item["name"].lower()] = item.get("content", "")
        if "property" in item:
            by_property[item["property"].lower()] = item.get("content", "")
    return by_name, by_property

def section_ids(parser):
    return [h["attrs"].get("id", "") for h in parser.headings if h["tag"] == "h2"]

def toc_links(source):
    m = re.search(r'<nav\b[^>]*id="toc"[^>]*>([\s\S]*?)</nav>', source, re.I)
    if not m:
        return []
    return re.findall(r'<a\b[^>]*href="#([^"]+)"[^>]*>([\s\S]*?)</a>', m.group(1), re.I)

def plain(value):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]*>", "", value))).strip()

def check_01_html_nesting(pages, parsers):
    for key, parser in parsers.items():
        must(not parser.errors, key + ": " + "; ".join(parser.errors))

def check_02_document_skeleton(pages, parsers):
    for key, parser in parsers.items():
        for tag in ("html", "head", "body"):
            must(parser.tags.count(tag) == 1, key + ": expected exactly one " + tag)
        must(parser.tags.count("main") == 1, key + ": expected one main landmark")

def check_03_utf8_content(pages, parsers):
    for key, source in pages.items():
        source.encode("utf-8", errors="strict")
        must("\ufffd" not in source, key + ": replacement character found")

def check_04_unique_ids(pages, parsers):
    for key, parser in parsers.items():
        duplicate = [value for value, count in parser.ids.items() if count > 1]
        must(not duplicate, key + ": duplicate IDs: " + ", ".join(duplicate))

def check_05_language_and_title(pages, parsers):
    for key, parser in parsers.items():
        must(parser.attrs_by_tag["html"][0].get("lang") == "en", key + ": lang must be en")
        must(len(parser.attrs_by_tag.get("title", [])) == 1, key + ": title missing or duplicated")

def check_06_titles_clean(pages, parsers):
    must("<title>Privacy Policy | Ads+</title>" in pages["privacy"], "privacy title is not the public title")
    must("<title>Terms &amp; Conditions | Ads+</title>" in pages["terms"], "terms title is not the public title")
    for key, source in pages.items():
        must(not re.search(r"<title>[^<]*(draft|demo|pre-launch)", source, re.I), key + ": title contains staging language")

def check_07_descriptions(pages, parsers):
    for key, parser in parsers.items():
        names, _ = meta_map(parser)
        must(len(names.get("description", "")) >= 60, key + ": search description missing or too short")

def check_08_canonical_social_metadata(pages, parsers):
    expected = {
        "privacy": "https://policy.adsplusprof.me/privacy.html",
        "terms": "https://policy.adsplusprof.me/terms.html"
    }
    for key, parser in parsers.items():
        links = parser.attrs_by_tag.get("link", [])
        canonical = [x.get("href") for x in links if x.get("rel", "").lower() == "canonical"]
        must(canonical == [expected[key]], key + ": canonical URL missing or incorrect")
        _, props = meta_map(parser)
        for prop in ("og:title", "og:description", "og:url"):
            must(bool(props.get(prop)), key + ": missing " + prop)
        must(props.get("og:url") == expected[key], key + ": og:url mismatch")

def check_09_noindex_gate(pages, parsers):
    for key, parser in parsers.items():
        names, _ = meta_map(parser)
        robots = names.get("robots", "").lower().replace(" ", "")
        must("noindex" in robots and "nofollow" in robots, key + ": search indexing must remain blocked until publication gates close")

def check_10_version_date(pages, parsers):
    for key, source in pages.items():
        must('Version:</strong> 1.2' in source, key + ": expected version 1.2")
        must('Reviewed:</strong> 8 December 2026' in source, key + ": review date stale")

def check_11_one_h1(pages, parsers):
    for key, parser in parsers.items():
        h1 = [x for x in parser.headings if x["tag"] == "h1"]
        must(len(h1) == 1, key + ": exactly one H1 required")

def check_12_section_counts(pages, parsers):
    must(len(section_ids(parsers["privacy"])) == 15, "privacy section count must be 15")
    must(len(section_ids(parsers["terms"])) == 17, "terms section count must be 17")

def check_13_section_ids(pages, parsers):
    for key, parser in parsers.items():
        ids = section_ids(parser)
        must(ids == ["section-" + str(i) for i in range(1, len(ids) + 1)], key + ": section IDs must be sequential")

def check_14_static_toc_matches_sections(pages, parsers):
    for key, parser in parsers.items():
        ids = section_ids(parser)
        links = toc_links(pages[key])
        hrefs = [item[0] for item in links]
        must(hrefs == ids, key + ": static table of contents does not match section order")
        must(all(plain(label) for _, label in links), key + ": empty table-of-contents label")

def check_15_no_duplicate_toc_links(pages, parsers):
    for key in FILES:
        hrefs = [item[0] for item in toc_links(pages[key])]
        must(len(hrefs) == len(set(hrefs)), key + ": duplicate TOC destinations")

def check_16_main_skip_link(pages, parsers):
    for key, source in pages.items():
        must('id="main-content"' in source, key + ": main-content target missing")
        must('class="skip-link" href="#main-content"' in source, key + ": skip link missing")
        must(".skip-link:focus" in source, key + ": visible keyboard skip-link style missing")

def check_17_accessible_navigation(pages, parsers):
    for key, parser in parsers.items():
        labels = [x.get("aria-label") for x in parser.attrs_by_tag.get("nav", [])]
        must("Legal documents" in labels and "Page sections" in labels, key + ": navigation labels missing")
        must(any(x.get("aria-current") == "page" for x in parser.links), key + ": current-page state missing")

def check_18_keyboard_focus(pages, parsers):
    for key, source in pages.items():
        must(":focus-visible" in source, key + ": focus-visible style missing")
        must("outline-offset" in source, key + ": focus indicator offset missing")

def check_19_logo_asset(pages, parsers):
    logo = ROOT / "assets" / "adsplus-logo.svg"
    must(logo.is_file(), "official logo asset missing")
    for key, parser in parsers.items():
        images = [x for x in parser.images if "adsplus-logo.svg" in x.get("src", "")]
        must(len(images) == 1, key + ": expected one official logo")
        must(bool(images[0].get("alt")), key + ": logo alternative text missing")

def check_20_semantic_tables(pages, parsers):
    privacy_tables = parsers["privacy"].tables
    must(len(privacy_tables) == 1, "privacy data table missing or duplicated")
    must(len(privacy_tables[0]["headers"]) == 3, "privacy data table expected three column headers")
    must(all(x.get("scope") == "col" for x in privacy_tables[0]["headers"]), "privacy table headers must use scope=col")
    must(not parsers["terms"].tables, "unexpected unneeded Terms table")

def check_21_local_links(pages, parsers):
    for key, parser in parsers.items():
        for item in parser.links:
            href = item.get("href", "")
            must(bool(href), key + ": empty link target")
            u = urlsplit(href)
            if u.scheme or href.startswith("#"):
                continue
            local = u.path.lstrip("/") if u.path.startswith("/") else u.path
            if local:
                must((ROOT / local).is_file(), key + ": local link or asset missing: " + href)
            if u.fragment:
                must(u.fragment in parser.ids, key + ": broken fragment link: " + href)

def check_22_cross_page_links(pages, parsers):
    must('href="/terms.html"' in pages["privacy"], "privacy page must link to Terms")
    must('href="/privacy.html"' in pages["terms"], "Terms must link to Privacy")

def check_23_external_link_safety(pages, parsers):
    for key, parser in parsers.items():
        for item in parser.links:
            if item.get("target") == "_blank":
                rel = set(item.get("rel", "").lower().split())
                must({"noopener", "noreferrer"}.issubset(rel), key + ": unsafe target=_blank link")

def check_24_responsive_breakpoints(pages, parsers):
    for key, source in pages.items():
        must("@media(max-width:850px)" in source, key + ": tablet breakpoint missing")
        must("@media(max-width:480px)" in source, key + ": phone breakpoint missing")
        must("grid-template-columns:1fr" in source, key + ": narrow-screen grid fallback missing")

def check_25_motion_and_overflow(pages, parsers):
    for key, source in pages.items():
        must("prefers-reduced-motion:reduce" in source, key + ": reduced-motion support missing")
        must("overflow-x:auto" in source, key + ": horizontal overflow handling missing")
        must("position:sticky" in source, key + ": desktop contents navigation layout missing")

def check_26_no_staging_or_placeholder_text(pages, parsers):
    bad = re.compile(r"\b(draft|demo|lorem|placeholder|pre-launch|coming soon|sample policy)\b", re.I)
    for key, source in pages.items():
        text = re.sub(r"<style\b[\s\S]*?</style>|<script\b[\s\S]*?</script>", "", source, flags=re.I)
        text = re.sub(r"<[^>]+>", " ", text)
        must(not bad.search(unescape(text)), key + ": staging/demo/placeholder wording remains in visible text")

def check_27_no_unverified_personal_contact_or_identity(pages, parsers):
    for key, source in pages.items():
        must("mailto:" not in source, key + ": unverified email address published")
        must("shouryepratapsingh@gmail.com" not in source, key + ": personal email exposed")
        must("Laxmi Devi" not in source, key + ": unverified personal identity published")
        must("date of birth" not in source.lower() or "date-of-birth field" in source.lower(),
             key + ": private personal DOB wording needs review")

def check_28_privacy_operator_status(pages, parsers):
    source = pages["privacy"].lower()
    must("legal name, legal form" in source or "full legal name" in source, "privacy page must request operator legal identity")
    must("have not yet been supplied" in source, "privacy page must not imply operator identity is verified")
    must("ads+ product name is not" in source, "privacy page must distinguish product brand from legal person")

def check_29_privacy_contacts_and_grievance(pages, parsers):
    source = pages["privacy"].lower()
    must("official, monitored privacy contact" in source, "privacy contact disclosure missing")
    must("not yet been supplied" in source, "privacy contact status missing")
    must("grievance officer has not been formally appointed" in source, "Grievance Officer status missing")
    must("name, designation and monitored contact details" in source, "Grievance Officer publication details missing")

def check_30_personal_data_inventory(pages, parsers):
    source = pages["privacy"].lower()
    categories = ("account and identity", "authentication and session", "phone and otp", "extension/device",
                  "supported ai page context", "ad delivery and impression", "click and network security",
                  "advertiser and campaign", "rewards and payout", "support and feedback")
    for value in categories:
        must(value in source, "privacy data inventory missing category: " + value)

def check_31_provider_inventory_and_no_unverified_sentry(pages, parsers):
    source = pages["privacy"].lower()
    for value in ("neon", "render", "google", "firebase", "msg91", "upstash", "smtp"):
        must(value in source, "privacy provider/integration missing: " + value)
    must("sentry" not in source, "unverified Sentry provider reference remains")
    must("actual provider" in source or "has not been identified" in source, "SMTP provider uncertainty missing")

def check_32_extension_permissions_and_platforms(pages, parsers):
    source = pages["privacy"].lower()
    for value in ("chatgpt", "claude", "gemini", "browsing history permission", "tabs permission", "extension storage"):
        must(value in source, "extension disclosure missing: " + value)
    must("broad all-sites access" in source, "host permission scope missing")

def check_33_conversation_content_and_source_qualification(pages, parsers):
    source = pages["privacy"].lower()
    must("do not contain prompt text or ai response text" in source, "prompt/response payload statement missing")
    must("claude adapter reads the latest user-message element's text locally" in source, "Claude local DOM reading not explained")
    must("not a completed live network/security audit" in source, "source review vs live network audit caveat missing")
    must("packaged production extension" in source, "production extension verification caveat missing")

def check_34_retention_and_erasure_accuracy(pages, parsers):
    source = pages["privacy"].lower()
    must("30-day device-token expiry" in source, "device-token expiry detail missing")
    must("24-hour serve expiry" in source, "serve expiry detail missing")
    must("do not themselves delete the associated database rows" in source, "expiry-vs-deletion caveat missing")
    must("no complete production retention/deletion schedule" in source, "retention schedule status missing")
    must("official monitored request channel have not yet been verified" in source, "deletion request channel uncertainty missing")

def check_35_security_claims_are_qualified(pages, parsers):
    source = pages["privacy"].lower()
    must("sha-256 hashing" in source, "token hash safeguard description missing")
    must("not an independent security certification" in source, "security claims need qualification")
    for value in ("encryption at rest", "database key management", "backup protection", "tls configuration"):
        must(value in source, "unverified security control not qualified: " + value)

def check_36_indian_legal_dates_and_sources(pages, parsers):
    for key, source in pages.items():
        for value in ("8 December 2026", "13 November 2026", "13 May 2027", "G.S.R. 843(E)", "G.S.R. 846(E)"):
            must(value in source, key + ": legal commencement detail missing: " + value)
        for url in ("egazette.gov.in/WriteReadData/2025/267647.pdf", "egazette.gov.in/WriteReadData/2025/267650.pdf"):
            must(url in source, key + ": official Gazette link missing: " + url)

def check_37_spdi_certin_and_ecommerce_timeline(pages, parsers):
    privacy = pages["privacy"].lower()
    terms = pages["terms"].lower()
    must("spdi rules, 2011" in privacy and "one month" in privacy, "SPDI grievance mechanism missing")
    must("180-day in-india ict log requirement" in privacy, "CERT-In log rule not explained")
    must("not a blanket rule requiring every personal-data record" in privacy, "CERT-In rule overgeneralised")
    must("1 january 2027" in terms and "gsr 789(e)" in terms, "E-Commerce Amendment effective date missing")

def check_38_age_assurance_and_user_eligibility(pages, parsers):
    privacy = pages["privacy"].lower()
    terms = pages["terms"].lower()
    must("intended only for people aged 18 or older" in terms, "Terms age eligibility missing")
    must("date-of-birth field" in privacy and "does not establish a working age-verification control" in privacy,
         "age-assurance implementation status missing")
    must("must implement and test an age-assurance gate" in terms, "age-assurance launch control missing")

def check_39_platform_ads_and_campaign_billing(pages, parsers):
    terms = pages["terms"].lower()
    for value in ("chatgpt", "claude", "gemini", "sponsored"):
        must(value in terms, "Terms platform/ad label missing: " + value)
    must("separate from ai-generated answers" in terms, "sponsored placement separation missing")
    must("separate cpc charge was not found" in terms, "CPM/CPC code mismatch not disclosed")
    must("must not offer or activate cpc campaigns" in terms, "CPC release blocker missing")
    must("must not sell cpm campaigns" in terms, "CPM release blocker missing")

def check_40_rewards_payments_and_2027_ecommerce(pages, parsers):
    terms = pages["terms"].lower()
    for value in ("65%", "5,000 milliseconds", "client-reported", "30-day availability date",
                  "₹20", "manual/admin processing", "does not guarantee that a publisher will receive a particular amount"):
        must(value.lower() in terms, "publisher reward/payout disclosure missing: " + value)
    must("did not establish a live advertiser payment gateway" in terms and "must not collect advertiser payments" in terms,
         "advertiser payment/refund blocker missing")
    must("refund" in terms and "expected processing period" in terms, "checkout refund disclosure gate missing")
    for value in ("national consumer helpline", "lowest price during the 30 days", "same font size",
                  "dark patterns guidelines, 2023", "annual self-audit", "complaint as recorded"):
        must(value in terms, "2027 conditional E-Commerce requirement missing: " + value)
    must("if ads+ is an e-commerce entity" in terms, "e-commerce obligations need conditional classification")

def main():
    pages, parsers = load()
    checks = [
        ("Privacy HTML tag nesting", lambda pages, parsers: must(not parsers["privacy"].errors, "privacy: " + "; ".join(parsers["privacy"].errors))),
        ("Terms HTML tag nesting", lambda pages, parsers: must(not parsers["terms"].errors, "terms: " + "; ".join(parsers["terms"].errors))),
        ("HTML document skeleton", check_02_document_skeleton),
        ("UTF-8 text integrity", check_03_utf8_content),
        ("Unique HTML IDs", check_04_unique_ids),
        ("Language and title elements", check_05_language_and_title),
        ("Clean public page titles", check_06_titles_clean),
        ("Description metadata", check_07_descriptions),
        ("Canonical and social preview metadata", check_08_canonical_social_metadata),
        ("Search-index publication gate", check_09_noindex_gate),
        ("Version and review date", check_10_version_date),
        ("Single H1 hierarchy", check_11_one_h1),
        ("Section counts", check_12_section_counts),
        ("Sequential section IDs", check_13_section_ids),
        ("TOC and section alignment", check_14_static_toc_matches_sections),
        ("Unique TOC destinations", check_15_no_duplicate_toc_links),
        ("Main landmark and skip link", check_16_main_skip_link),
        ("Accessible navigation labels", check_17_accessible_navigation),
        ("Keyboard focus indicators", check_18_keyboard_focus),
        ("Official logo and alt text", check_19_logo_asset),
        ("Semantic privacy data table", check_20_semantic_tables),
        ("Internal link and fragment validity", check_21_local_links),
        ("Privacy/Terms cross-links", check_22_cross_page_links),
        ("Safe external links", check_23_external_link_safety),
        ("Responsive layout breakpoints", check_24_responsive_breakpoints),
        ("Reduced motion and overflow", check_25_motion_and_overflow),
        ("No draft/demo/placeholder wording", check_26_no_staging_or_placeholder_text),
        ("No unverified personal contact or identity", check_27_no_unverified_personal_contact_or_identity),
        ("Privacy operator identity disclosure", check_28_privacy_operator_status),
        ("Privacy contact and Grievance Officer", check_29_privacy_contacts_and_grievance),
        ("Personal-data inventory completeness", check_30_personal_data_inventory),
        ("Provider inventory and Sentry exclusion", check_31_provider_inventory_and_no_unverified_sentry),
        ("Extension permission and platform scope", check_32_extension_permissions_and_platforms),
        ("AI conversation content/source caveat", check_33_conversation_content_and_source_qualification),
        ("Retention and deletion accuracy", check_34_retention_and_erasure_accuracy),
        ("Qualified security claims", check_35_security_claims_are_qualified),
        ("DPDP dates and official Gazette links", check_36_indian_legal_dates_and_sources),
        ("SPDI, CERT-In and E-Commerce timeline", check_37_spdi_certin_and_ecommerce_timeline),
        ("Age eligibility and assurance gate", check_38_age_assurance_and_user_eligibility),
        ("Platform, ad labelling and campaign billing", check_39_platform_ads_and_campaign_billing),
        ("Rewards, payments and 2027 E-Commerce rules", check_40_rewards_payments_and_2027_ecommerce),
    ]
    failed = []
    for index, (label, function) in enumerate(checks, 1):
        try:
            function(pages, parsers)
            print("PASS %02d/40 %s" % (index, label))
        except Exception as exc:
            failed.append((index, label, str(exc)))
            print("FAIL %02d/40 %s: %s" % (index, label, exc))
    if failed:
        print("FAILED: %d of 40 release checks" % len(failed))
        sys.exit(1)
    print("SUCCESS: 40/40 release checks passed")

if __name__ == "__main__":
    main()
