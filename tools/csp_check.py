#!/usr/bin/env python3
"""Checks every published page's Content-Security-Policy and referrer tags, and every published file
for kerja-dev. Standard library only; reads files, changes nothing; needs no git checkout.

  python3 -I tools/csp_check.py [<site folder>]   (this repo by default)
  python3 -I tools/csp_check.py --publish         also fails while the Umami website ID is the placeholder

It walks the folder and checks what GitHub Pages would publish (everything with a .nojekyll file;
otherwise all but names starting with "." or "_" and the `exclude:` list of _config.yml).

Fails (exit 1) when a page:
- hasn't exactly one CSP meta and one referrer meta, before any link, script, style or img tag;
- has a referrer other than exactly "no-referrer";
- has a CSP that isn't exactly the one README.md's "Security" part gives for it (directives in that
  order, whitespace aside): the base policy, with the SHA-256 of each of the page's own inline
  <style> blocks in style-src (none listed when it has none); plus style-src-attr 'unsafe-inline'
  on Welcome (index.html, id/index.html) only; and on Get Kerja (download/index.html,
  id/download/index.html) only, kerja-prod's function after connect-src 'self' (and on the stop page, stop/index.html,
  only, kerja-prod's card-reminder function: card-reminder); then, on every page,
  Umami's collector URL, https://gateway.umami.is/api/send, last in connect-src (5402, Q534). So any
  other source, keyword or directive fails (https:, data: or * in script-src, script-src-attr, style-src-elem, 'unsafe-eval',
  form-action *, a missing directive…);
- has an inline script, an on…= attribute or a javascript: URL;
- has style="" attributes on a page whose policy doesn't allow them, or Welcome's allowance with no
  style attribute to need it;
- has a form whose data-endpoint isn't kerja-prod's function;
- loads anything from another site (src, srcset, a stylesheet, preload, icon or manifest href);
- has a target="_blank" link without rel="noopener";
- has a static Umami tracker tag (a <script> loading umami.js): only assets/site.js adds it, after its
  storage check (decision 5431, fail closed);
- has data-umami-event on a link (Umami would hold the tap until its collector answers; links count
  with data-count, through site.js, Q535) or with any name but menu-open, or data-umami-event-* data;
- has a data-count other than the link events, or data-count-* data other than "at" and "lang", or a
  value that isn't a short lowercase word (no data a visitor types or owns);
- (Our promise, EN and ID) hasn't exactly one visitor opt-out line (data-optout-line) with its two
  hidden <button type="button">s, or has data-count or data-umami-event on that line, on any element
  around it or in it (the opt-out must send nothing, decision 5412); or has one on another page;
- (the session link page, s/ and id/s/, SESSION_LINK, decision 5503, and since 1.6 the invite link page, i/
  and id/i/, its twin: TTTTTTTTTTTTT 2) has any <script> (site.js included:
  no Umami there), data-count or data-umami-event, or a menu or menu button: nothing runs and nothing is
  counted on it;
- (the short link page, app/, APP_LINK: https://trykerja.com/app for Instagram's bio, AAAAAAAAAAAAAAA 2) breaks
  any of the session link page's rules, or hasn't exactly one refresh meta, exactly APP_REFRESH (to Kerja's
  App Store page), or a robots meta other than exactly noindex, or is listed in sitemap.xml; and any other page
  with a refresh meta fails.
And when assets/umami.js isn't byte for byte the pinned Umami release (its SHA-256, UMAMI_SHA256: the
copy may not be edited; README.md, "Website statistics", says how to update it). And when assets/site.js,
which alone loads the tracker:
- hasn't exactly one TRACKER config whose entries are exactly src and attrs and, in order,
  data-website-id (Kerja's, UMAMI_WEBSITE_ID; the old placeholder passes only without --publish),
  data-host-url (the collector), data-do-not-track="true", data-domains="trykerja.com",
  data-exclude-search="true" and data-exclude-hash="true", each a double-quoted string, with src
  "umami.js?v=<the file's stamp>"; and that is byte for byte the pinned one, stamp aside (TRACKER_SHA256);
- hasn't exactly one "[tracker-loader]" block, byte for byte the reviewed one (LOADER_SHA256: the storage
  test, the opt-out check, then the tag).
And when any published script but umami.js, or site.js outside those two blocks, contains (as written,
comments included; FORBIDDEN_JS, decision 5438): TRACKER; createElement( with anything but a written-out
element name other than script, any case or spacing; createElementNS(; createElement inside a string;
document.write/writeln, innerHTML, outerHTML, insertAdjacentHTML, createContextualFragment, srcdoc; eval,
Function(, import(, a worker, setTimeout/setInterval with a string; .src =, setAttribute (NS, Node) with
anything but a written-out aria-* name, toggleAttribute, .dataset, Object.assign/defineProperty. These
readable checks say why something changed; what makes the check exact is the next rule.
And when a published file is a .htm, .xhtml, .xht or .shtml document (pages are .html only, PAGE_TYPES), or
when any published file that is neither a page nor a script (SVG, XML, JSON, TXT, CSS, pictures, fonts,
anything else, read as bytes) contains <script (any case, with or without a namespace prefix), an on…=
attribute in a tag, javascript:, <foreignObject, <iframe, <embed, <object or <?xml-stylesheet (NO_SCRIPT,
decision 5442).
And when a published script (site.js, apply.js, umami.js, story.js and the two vendor files) isn't byte for
byte its pin in JS_PINS (any change updates its pin in the same reviewed commit; stamp.py never touches the
pins), when Pages would publish any other .js, .mjs or .cjs file, or when a page loads a script other than
site.js and apply.js (decision 5440), except Welcome (index.html, id/index.html), which may also load the
vendor files and story.js (WELCOME_SCRIPTS, the rework's A3).
The vendor files (the rework's A3): GSAP 3.15.1's gsap.min.js and ScrollTrigger.min.js, in assets/vendor/
only, each byte for byte the release from npm (VENDOR_PINS, which JS_PINS uses), never edited. Like umami.js,
they are exempt from FORBIDDEN_JS (any vendor library trips it); nothing else is. assets/vendor/ holds those
two files and their licence notice (VENDOR_NOTICE) and nothing else; the notice must be there.
And when a page has an inline <script> other than structured data (the rework's A7): only
<script type="application/ld+json"> with no other attribute, whose text holds no "<", parses as JSON, uses only
the types Organization, MobileApplication and FAQPage (with Offer, Question and Answer inside them), has no
rating, review or other count, no JSON number at all, an Offer price of exactly "0" and operatingSystem "iOS",
and whose every text value (names, descriptions, questions, answers) is shown on the page, word for word.
URLs and schema terms are the only values exempt (LD_FREE_KEYS).
And when any published text file (HTML, JS, CSS, SVG, XML, JSON, TXT) names kerja-dev's project ref,
in any case, or a published stylesheet loads from another site (url()) or uses @import.
And when Apple's app-site-association (.well-known/apple-app-site-association, decision 5500) is missing,
wouldn't be published (_config.yml's include: lists .well-known), isn't JSON or isn't byte for byte its pin
(AASA_SHA256), or when Pages would publish any other file under .well-known.
"""
import base64
import hashlib
import json
import os
import re
import sys
from html.parser import HTMLParser

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
PUBLISH = "--publish" in sys.argv
ROOT = os.path.abspath(ARGS[0] if ARGS else os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEV_REF = re.compile(r"oiyjmnsaqefrpfrbopjy", re.I)  # kerja-dev's project ref: never published (decision 5300)
PROD_FUNCTION = "https://eppqufcgcwhoprwzfhxy.supabase.co/functions/v1/submit-application"  # kerja-prod's
WELCOME = {"index.html", "id/index.html"}
JOIN = {"download/index.html", "id/download/index.html"}
# The stop page (card-reminder; the auditor's 16:31Z, decision 7528): https://trykerja.com/stop/#<token>, from the
# reminder email. Its connect-src adds only kerja-prod's card-reminder function, its host copied from the JOIN set's
# function (never typed); it loads stop/stop.js alone (no site.js, so no Umami); noindex; never in sitemap.xml; its
# button's data-endpoint is that function.
STOP = {"stop/index.html"}
STOP_FUNCTION = PROD_FUNCTION.rsplit("/", 1)[0] + "/card-reminder"
STOP_JS = "stop/stop.js"
REFERRER = "no-referrer"
RESOURCE_TAGS = ("link", "script", "style", "img", "picture", "source")
TEXT_TYPES = (".html", ".htm", ".js", ".mjs", ".css", ".svg", ".xml", ".json", ".txt", ".webmanifest")
# Website statistics (decisions 5402 to 5405): Umami 3.4.1's tracker, from the official image
# ghcr.io/umami-software/umami:3.4.1, /app/public/script.js (tools/umami_fetch.py gets it again).
UMAMI_FILE = "assets/umami.js"
UMAMI_VERSION = "3.4.1"
UMAMI_SHA256 = "654f12c7548be726eba5b71d5ef8bffc2a41a39a0053e2a49a847869ccd7ac3f"
# Every published script, pinned by its full SHA-256 (decision 5440): a changed byte in any of them fails,
# and Pages may publish no other script. Any change to one of these files updates its pin here, in the same
# reviewed commit. tools/stamp.py never touches these pins. (Updating the tracker changes umami.js and,
# through TRACKER.src's stamp, site.js: both pins change in that commit.)
# The vendor files (the rework's A3): GSAP 3.15.1 from npm (registry.npmjs.org/gsap/-/gsap-3.15.1.tgz, integrity
# sha512-63yjWRFWj3QRP1UOuD8kcidCcy3nxb1mMRpwHr/xJRvPfm9GtWOXFAYUiL0ro1fgPq2nY53LR+98pAgy9BumBg==), dist/ files
# byte for byte. tools/vendor_fetch.py gets them again and compares. Never edited; exempt from FORBIDDEN_JS.
VENDOR_DIR = "assets/vendor/"
GSAP_VERSION = "3.15.1"
VENDOR_PINS = {
    "assets/vendor/gsap.min.js": "3d1bea374ab1b703cc5c4105358eec63c4465efdc573931dc116e34a0a190c1b",
    "assets/vendor/ScrollTrigger.min.js": "b5bb360661f478f0ff6ffa11500d8ce5e2b6aaf6f7288237cdca3aac9548035a",
}
VENDOR_NOTICE = "assets/vendor/GSAP-LICENSE.txt"
STORY_JS = "assets/story.js"  # Welcome's story (ours): pinned, and scanned by FORBIDDEN_JS like every script of ours
JS_PINS = {
    "assets/site.js": "1bb78a6591357ec0faf095432fba9a2acfe6e615dbd071d3f9a8acd39071be11",
    "assets/apply.js": "7fd353e331df5b4693bf92c1f1e9bfc4e1f60a61f08c55c0471c95a1a3588079",
    "assets/umami.js": UMAMI_SHA256,
    STORY_JS: "656ee3e9cc75c4394b8179e5611ff274bf0f57c78ceb4c0fffec35a96599ae65",
    STOP_JS: "2f521375482f6323c225b3ac3ca403dc9e734d68c9a69c63eacfa632226c8a58",  # card-reminder: the stop page's one script
    **VENDOR_PINS,
}
SCRIPT_TYPES = (".js", ".mjs", ".cjs")
# Apple's app-site-association (decision 5500): a session link, https://trykerja.com/s/#<13 characters>, and, since
# 1.6 (Q1290), an invite link, https://trykerja.com/i/#<13 characters>, and, since card-reminder (decision 7528), the
# reminder email's link, exactly https://trykerja.com/card/, open Kerja (app.kerja and app.kerja.dev). Jekyll leaves out dot names, so _config.yml's include: publishes
# .well-known; this file must be published, be JSON, be the only published file under .well-known, and be
# byte for byte its pin. Any change to it updates AASA_SHA256 in the same reviewed commit.
AASA_FILE = ".well-known/apple-app-site-association"
AASA_SHA256 = "e1363c24f2fc652d17b285d8642b4d81c9bc68753a47bc7d8e9a9d658da84944"  # /s/, /i/ and, since card-reminder, /card/ (decision 7528)
# What each published file is (decision 5442). Pages: .html only, with every page check. Scripts: SCRIPT_TYPES,
# pinned in JS_PINS. Other document types a browser would render with scripts may not be published at all.
# Every other published file (SVG, XML, JSON, TXT, CSS, pictures, fonts, anything else) may contain no script
# or script attribute: NO_SCRIPT, read as bytes (latin-1), so binary files are covered too.
PAGE_TYPES = (".html",)
NO_DOCUMENT_TYPES = (".htm", ".xhtml", ".xht", ".shtml")
NO_SCRIPT = [
    (re.compile(r"<\s*(?:[\w.-]+:)?script\b", re.I), "<script (any case, with or without a namespace prefix)"),
    (re.compile(r"<[^<>]*?\son[a-z]+\s*=", re.I), "an on…= attribute"),
    (re.compile(r"javascript\s*:", re.I), "javascript:"),
    (re.compile(r"<\s*(?:[\w.-]+:)?(foreignobject|iframe|embed|object)\b", re.I), "<foreignObject, <iframe, <embed or <object"),
    (re.compile(r"<\?\s*xml-stylesheet", re.I), "an <?xml-stylesheet instruction (XSLT could add a script)"),
]
PAGE_SCRIPTS = {"assets/site.js", "assets/apply.js"}  # the only scripts a page may load; site.js adds umami.js
WELCOME_SCRIPTS = PAGE_SCRIPTS | set(VENDOR_PINS) | {STORY_JS}  # Welcome alone (EN and ID) may also load these (A3)
# Structured data (the rework's A7): <script type="application/ld+json"> only, these types only, no numbers, no
# ratings or reviews, every text value shown on the page. LD_FREE_KEYS are the only values not checked against
# the page's words: URLs and schema terms.
LD_TYPE = "application/ld+json"
LD_TOP_TYPES = {"Organization", "MobileApplication", "FAQPage"}
LD_INNER_TYPES = {"Offer", "Question", "Answer"}
LD_FORBIDDEN_KEYS = {"aggregaterating", "review", "reviews", "ratingvalue", "ratingcount", "reviewcount", "bestrating",
                     "worstrating", "interactionstatistic", "numberofemployees", "award", "contentrating"}
LD_FREE_KEYS = {"@context", "@type", "@id", "url", "sameAs", "logo", "image", "priceCurrency", "applicationCategory",
                "operatingSystem", "price", "inLanguage", "availability", "installUrl", "downloadUrl"}
COLLECTOR = "https://gateway.umami.is"  # Umami Cloud's collector origin: the tracker's data-host-url
COLLECTOR_URL = COLLECTOR + "/api/send"  # the one address it posts to: connect-src allows exactly this (Q534, 5409)
UMAMI_WEBSITE_ID = "b33e8625-5183-4fd3-973d-9e1feb90f868"  # trykerja.com in Zayd's Umami Cloud account (5421); public, not a secret
PLACEHOLDER_ID = "00000000-0000-0000-0000-000000000000"  # the branch's stand-in before the account (5405)
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
TRACKER_ATTRS = {"data-host-url": COLLECTOR, "data-do-not-track": "true", "data-domains": "trykerja.com",
                 "data-exclude-search": "true", "data-exclude-hash": "true"}
SITE_JS = "assets/site.js"  # the one file that adds the tracker, after its storage test (decision 5431)
LOADER_SHA256 = "39ea8da4763abd6dae4770a285331de6edc4af11a1d145fa90465bf0c9a12ee8"  # site.js's [tracker-loader] block
LOADER_BLOCK = re.compile(r"[ \t]*// \[tracker-loader\].*?// \[/tracker-loader\]\n", re.S)
# site.js's TRACKER config, byte for byte, with its ?v= stamp written as STAMP (so tools/stamp.py can keep
# the stamp current; the stamp itself is checked against assets/umami.js, which UMAMI_SHA256 pins) (5438).
TRACKER_SHA256 = "580272da35ead5486a0a74ac926e1bbb369ba4d17b19cbabd8e918ce7796db1f"
TRACKER_BLOCK = re.compile(r"^  var TRACKER = \{\n.*?^  \};\n", re.S | re.M)
STAMPED = re.compile(r"umami\.js\?v=[0-9a-f]{8}")
# In every published script but umami.js, and in site.js outside its two pinned blocks (the TRACKER config
# and the [tracker-loader]), none of these may appear: each could add or run a script, or change the
# tracker's config or tag after the loader (decision 5438). The text is scanned as it is, comments included.
FORBIDDEN_JS = [
    (re.compile(r"\bTRACKER\b"), "TRACKER used outside its config and the loader"),
    (re.compile(r"create\s*element\s*ns\s*\(", re.I), "createElementNS("),
    (re.compile(r"""["'`][^"'`\n]*create\s*element[^"'`\n]*["'`]""", re.I), "createElement named in a string"),
    (re.compile(r"\bdocument\s*\.\s*write(ln)?\b", re.I), "document.write / writeln"),
    (re.compile(r"\b(inner|outer)html\b", re.I), "innerHTML / outerHTML"),
    (re.compile(r"\binsertadjacenthtml\b", re.I), "insertAdjacentHTML"),
    (re.compile(r"\bcreatecontextualfragment\b", re.I), "createContextualFragment"),
    (re.compile(r"\bsrcdoc\b", re.I), "srcdoc"),
    (re.compile(r"\bFunction\s*\("), "Function( / new Function("),
    (re.compile(r"\beval\b"), "eval"),
    (re.compile(r"\bimport\s*\("), "import("),
    (re.compile(r"\bimportScripts\b|\b(Shared)?Worker\s*\(|\bserviceWorker\b"), "a worker"),
    (re.compile(r"\bset(Timeout|Interval)\s*\(\s*[\"'`]"), "setTimeout / setInterval with a string"),
    (re.compile(r"\.\s*src\s*=(?!=)"), "src set"),
    (re.compile(r"\bset\s*attribute(ns|node|nodens)?\s*\(\s*(?![\"']aria-)", re.I), "setAttribute other than an aria-* name written out"),
    (re.compile(r"\btoggleattribute\b", re.I), "toggleAttribute"),
    (re.compile(r"\.\s*dataset\b"), "dataset"),
    (re.compile(r"\bObject\s*\.\s*(assign|defineProperty|defineProperties)\b"), "Object.assign / defineProperty"),
]
CREATE_ELEMENT = re.compile(r"create\s*element\s*\(\s*([^)]*?)\s*\)", re.I)
ELEMENT_NAME = re.compile(r"""^(["'])([A-Za-z][A-Za-z0-9-]*)\1$""")


def forbidden(text):
    """What text may not do (FORBIDDEN_JS), and createElement( with anything but a written-out name other than script."""
    found = [label for rx, label in FORBIDDEN_JS if rx.search(text)]
    for arg in CREATE_ELEMENT.findall(text):
        m = ELEMENT_NAME.match(arg)
        if not m or m.group(2).lower() == "script":
            found.append(f"createElement({arg})")
    return found
BUTTON_EVENTS = {"menu-open"}  # data-umami-event: Umami counts a button without holding it (index.ts:370)
LINK_EVENTS = {"get-kerja", "lang-switch", "instagram"}  # data-count, counted by site.js
COUNT_DATA = {"data-count-at", "data-count-lang"}
WORD = re.compile(r"^[a-z][a-z0-9_-]{0,23}$")
PROMISE = {"promise/index.html", "id/promise/index.html"}  # where the visitors' opt-out lives (decision 5412)
# The session link page (decisions 5501 to 5503): what a browser shows for https://trykerja.com/s/#<code>. It loads
# no script at all, so its CSP is the base policy with no style hash (it has no inline <style>), as for any page.
# Since 1.6, the invite link page, https://trykerja.com/i/#<code>, is its twin (TTTTTTTTTTTTT 2), with the same rules.
SESSION_LINK = {"s/index.html", "id/s/index.html", "i/index.html", "id/i/index.html"}
# The short link page (AAAAAAAAAAAAAAA 2): https://trykerja.com/app, for Instagram's bio, sends the browser to Kerja's
# App Store page (eas.json's ascAppId) with a refresh meta, no script; a visible link for browsers that ignore it.
# The session link page's rules, plus: that one refresh, noindex, and not in sitemap.xml. No other page refreshes.
APP_LINK = {"app/index.html"}
APP_REFRESH = "0; url=https://apps.apple.com/app/id6819042558"


def expected_csp(page, style_hashes):
    connect = ("'self'" + (" " + PROD_FUNCTION if page in JOIN else "")
               + (" " + STOP_FUNCTION if page in STOP else "") + " " + COLLECTOR_URL)  # card-reminder: STOP's
    directives = [
        "default-src 'self'",
        "script-src 'self'",
        " ".join(["style-src 'self'"] + sorted(style_hashes)),
    ]
    if page in WELCOME:
        directives.append("style-src-attr 'unsafe-inline'")
    directives += [
        "img-src 'self' data:",
        "font-src 'self'",
        "connect-src " + connect,
        "form-action 'none'",
        "base-uri 'none'",
        "object-src 'none'",
    ]
    return directives


def normalized(policy):
    return [" ".join(d.split()) for d in policy.split(";") if d.strip()]


def config_lists():
    exclude, include, current = [], [], None
    path = os.path.join(ROOT, "_config.yml")
    if os.path.exists(path):
        for raw in open(path, encoding="utf-8"):
            line = raw.split("#", 1)[0].rstrip()
            m = re.match(r"^(\w+):\s*(.*)$", line)
            if m:
                current = m.group(1)
                if m.group(2).startswith("["):
                    items = [x.strip().strip("'\"") for x in m.group(2).strip("[]").split(",") if x.strip()]
                    (exclude if current == "exclude" else include if current == "include" else []).extend(items)
                continue
            m = re.match(r"^\s+-\s+(.+)$", line)
            if m and current in ("exclude", "include"):
                (exclude if current == "exclude" else include).append(m.group(1).strip().strip("'\"").rstrip("/"))
    return exclude, include


NOJEKYLL = os.path.exists(os.path.join(ROOT, ".nojekyll"))
EXCLUDE, INCLUDE = config_lists()


def published(rel):
    parts = rel.split("/")
    if parts[0] == ".git":
        return False
    if NOJEKYLL:
        return True
    for i in range(len(parts)):
        prefix = "/".join(parts[: i + 1])
        if prefix in INCLUDE:
            continue
        if prefix in EXCLUDE or parts[i].startswith((".", "_", "#")) or parts[i].endswith("~"):
            return False
    return True


def walk():
    out = []
    for d, dirs, names in os.walk(ROOT):
        dirs[:] = sorted(x for x in dirs if x != ".git" and x != "node_modules")
        for n in sorted(names):
            rel = os.path.relpath(os.path.join(d, n), ROOT).replace(os.sep, "/")
            if published(rel):
                out.append(rel)
    return out


VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Page(HTMLParser):
    """Every start tag with its attributes, and the indexes of the elements open around it."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags, self.parents, self.stack = [], [], []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        self.parents.append(list(self.stack))
        if tag not in VOID:
            self.stack.append(len(self.tags) - 1)

    def handle_startendtag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        self.parents.append(list(self.stack))

    def handle_endtag(self, tag):
        for k in range(len(self.stack) - 1, -1, -1):
            if self.tags[self.stack[k]][0] == tag:
                del self.stack[k:]
                break


class Words(HTMLParser):
    """The page's words as a reader sees them: every text outside <script>, <style> and <head>."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip, self.parts = 0, []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head", "template"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head", "template") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def squash(text):
    return " ".join(text.split())


LD_BLOCK = re.compile(r"<script\b([^>]*)>(.*?)</script\s*>", re.S | re.I)


def check_ld(page, src):
    """Structured data (A7): what's wrong with this page's <script type="application/ld+json"> blocks."""
    out = []
    blocks = [(attrs, body) for attrs, body in LD_BLOCK.findall(src) if "src=" not in attrs.replace(" ", "")]
    if not blocks:
        return out
    w = Words()
    w.feed(src)
    shown = squash("".join(w.parts))
    for attrs, body in blocks:
        if squash(attrs) != f'type="{LD_TYPE}"':
            continue  # an inline script of another kind: the page loop fails it
        if "<" in body:
            out.append("structured data holds a \"<\"")
            continue
        try:
            data = json.loads(body)
        except ValueError as e:
            out.append(f"structured data isn't JSON ({e})")
            continue
        nodes = data.get("@graph") if isinstance(data, dict) and "@graph" in data else data
        nodes = nodes if isinstance(nodes, list) else [nodes]
        for node in nodes:
            if not isinstance(node, dict) or node.get("@type") not in LD_TOP_TYPES:
                out.append(f"structured data type {node.get('@type') if isinstance(node, dict) else node!r} isn't Organization, MobileApplication or FAQPage")
            elif node.get("@type") == "MobileApplication":
                offers = node.get("offers")
                if node.get("operatingSystem") != "iOS":
                    out.append("MobileApplication's operatingSystem isn't \"iOS\"")
                if not isinstance(offers, dict) or offers.get("@type") != "Offer" or offers.get("price") != "0":
                    out.append("MobileApplication needs one Offer with price exactly \"0\"")

        def walk_ld(v, key, depth):
            if isinstance(v, bool) or v is None:
                return
            if isinstance(v, (int, float)):
                out.append(f"structured data holds a number ({key}: {v}): no number may be in it")
            elif isinstance(v, list):
                for x in v:
                    walk_ld(x, key, depth)
            elif isinstance(v, dict):
                t = v.get("@type")
                if t is not None and not (t in LD_TOP_TYPES and depth == 0 or t in LD_INNER_TYPES):
                    out.append(f"structured data type {t!r} isn't allowed here")
                for k, x in v.items():
                    if k.lower() in LD_FORBIDDEN_KEYS:
                        out.append(f"structured data has {k!r}: no rating, review or count")
                    walk_ld(x, k, depth + 1)
            elif isinstance(v, str):
                if key in LD_FREE_KEYS:
                    if key in ("url", "sameAs", "logo", "image", "installUrl", "downloadUrl", "@id") and not v.startswith("https://"):
                        out.append(f"structured data's {key} isn't an https:// URL: {v!r}")
                elif squash(v) not in shown:
                    out.append(f"structured data's {key} isn't shown on the page word for word: {v[:60]!r}")

        for node in nodes:
            walk_ld(node, "", 0)
    return out


problems = []
notes = set()


def fail(path, msg):
    problems.append(f"FAIL  {path}: {msg}")


FILES = walk()
for page in [f for f in FILES if f.lower().endswith(PAGE_TYPES)]:
    src = open(os.path.join(ROOT, page), encoding="utf-8").read()
    p = Page()
    p.feed(src)
    metas = [(i, a) for i, (t, a) in enumerate(p.tags) if t == "meta"]
    csp_tags = [(i, a) for i, a in metas if (a.get("http-equiv") or "").lower() == "content-security-policy"]
    ref_tags = [(i, a) for i, a in metas if (a.get("name") or "").lower() == "referrer"]
    if len(csp_tags) != 1:
        fail(page, f"{len(csp_tags)} CSP meta tags (one expected)")
        continue
    if len(ref_tags) != 1:
        fail(page, f"{len(ref_tags)} referrer meta tags (one expected)")
    elif (ref_tags[0][1].get("content") or "").strip().lower() != REFERRER:
        fail(page, f"referrer is {ref_tags[0][1].get('content')!r}, not {REFERRER!r}")
    first_resource = next((i for i, (t, _) in enumerate(p.tags) if t in RESOURCE_TAGS), len(p.tags))
    if csp_tags[0][0] > first_resource or (ref_tags and ref_tags[0][0] > first_resource):
        fail(page, "a resource tag comes before the CSP or referrer meta")
    # The policy, exactly.
    blocks = re.findall(r"<style[^>]*>(.*?)</style>", src, re.S)
    hashes = {"'sha256-" + base64.b64encode(hashlib.sha256(b.encode("utf-8")).digest()).decode() + "'" for b in blocks}
    want = expected_csp(page, hashes)
    got = normalized(csp_tags[0][1].get("content", ""))
    if got != want:
        extra = [d for d in got if d not in want]
        missing = [d for d in want if d not in got]
        detail = (f"; not allowed: {extra}" if extra else "") + (f"; expected: {missing}" if missing else "")
        fail(page, "the CSP isn't exactly the allowed one" + (detail or "; directives out of order"))
    # Scripts and handlers. The one inline script allowed is structured data (A7), checked below.
    for t, a in p.tags:
        if t == "script" and "src" not in a and a != {"type": LD_TYPE}:
            fail(page, "an inline <script> (only <script type=\"application/ld+json\"> with no other attribute is allowed)")
        for k, v in a.items():
            if k.startswith("on"):
                fail(page, f"an inline handler {k}= on <{t}>")
            if v and k in ("href", "src", "action", "formaction") and v.strip().lower().startswith("javascript:"):
                fail(page, f"a javascript: URL on <{t}>")
        if t == "a" and (a.get("target") or "").lower() == "_blank" and "noopener" not in (a.get("rel") or "").lower().split():
            fail(page, "a target=_blank link without rel=noopener")
    # Style attributes: only on Welcome, which must have them.
    attrs = sum(1 for _, a in p.tags if "style" in a)
    if attrs and page not in WELCOME:
        fail(page, f"{attrs} style attribute(s), and this page's policy doesn't allow them")
    if page in WELCOME and not attrs:
        fail(page, "style-src-attr 'unsafe-inline' with no style attribute to need it")
    # The form's endpoint.
    for t, a in p.tags:
        if t == "form" and a.get("data-endpoint") and a["data-endpoint"] != PROD_FUNCTION:
            fail(page, "the form's data-endpoint isn't kerja-prod's function")
    # Nothing loaded from another site.
    for t, a in p.tags:
        urls = []
        if t in ("img", "script", "source", "iframe", "embed", "audio", "video", "track"):
            urls += [a.get("src") or ""]
            urls += [u.strip().split(" ")[0] for u in (a.get("srcset") or "").split(",") if u.strip()]
        if t == "link" and set((a.get("rel") or "").lower().split()) & {"stylesheet", "preload", "icon", "apple-touch-icon", "modulepreload", "manifest"}:
            urls += [a.get("href") or ""]
        for u in urls:
            if re.match(r"^\s*(https?:)?//", u, re.I):
                fail(page, f"<{t}> loads from another site: {u.split('?')[0]}")
    # No static tracker tag: only site.js adds it, after its storage test (decision 5431).
    scripts = [(i, a) for i, (t, a) in enumerate(p.tags) if t == "script" and a.get("src")]
    if any("umami" in a["src"].split("?")[0].lower() for _, a in scripts):
        fail(page, "a static Umami tracker tag: only assets/site.js may add it, after its storage test")
    for _, a in scripts:
        target = os.path.normpath(os.path.join(os.path.dirname(page), a["src"].split("?")[0].split("#")[0])).replace(os.sep, "/").lstrip("/")
        if a["src"].startswith("/"):
            target = a["src"].split("?")[0].lstrip("/")
        allowed = WELCOME_SCRIPTS if page in WELCOME else ({STOP_JS} if page in STOP else PAGE_SCRIPTS)  # card-reminder
        if target not in allowed:
            fail(page, f"loads a script it may not load: {a['src'].split('?')[0]} (Welcome alone may load the vendor files and story.js; every page site.js and apply.js)")
    # Structured data (A7): JSON, the allowed types, no numbers or ratings, every text value shown on the page.
    for problem in check_ld(page, src):
        fail(page, problem)
    events = 0
    # The click events: Umami's attribute on buttons only (it holds links), data-count on links; known
    # names, and only short lowercase words as their data.
    for t, a in p.tags:
        if "data-umami-event" in a:
            events += 1
            if t == "a":
                fail(page, f"a link with data-umami-event={a['data-umami-event']!r}: Umami would hold the tap (use data-count)")
            elif a["data-umami-event"] not in BUTTON_EVENTS:
                fail(page, f"an unknown button event {a['data-umami-event']!r}")
        if "data-count" in a:
            events += 1
            if a["data-count"] not in LINK_EVENTS:
                fail(page, f"an unknown link event {a['data-count']!r}")
        for k, v in a.items():
            if k.startswith("data-umami-event-"):
                fail(page, f"event data {k}={v!r} isn't allowed on data-umami-event")
            if k.startswith("data-count-") and (k not in COUNT_DATA or not WORD.match(v or "") or "data-count" not in a):
                fail(page, f"event data {k}={v!r} isn't allowed")
    # The visitors' opt-out (5412): once on each Our promise page, nowhere else; two hidden <button
    # type="button">s (site.js shows them); and nothing on it, around it or in it that would send.
    lines = [i for i, (t, a) in enumerate(p.tags) if "data-optout-line" in a]
    if page in PROMISE and len(lines) != 1:
        fail(page, f"{len(lines)} opt-out lines (one expected)")
    if page not in PROMISE and lines:
        fail(page, "an opt-out line outside Our promise")
    for i in lines:
        inside = [j for j in range(len(p.tags)) if i in p.parents[j]]
        buttons = [p.tags[j] for j in inside if p.tags[j][0] == "button"]
        if sorted(a.get("data-optout") or "" for _, a in buttons) != ["count", "stop"] or any(a.get("type") != "button" or "hidden" not in a for _, a in buttons):
            fail(page, "the opt-out line needs exactly its two hidden <button type=\"button\"> (stop, count)")
        for j in p.parents[i] + [i] + inside:
            if {"data-count", "data-umami-event"} & set(p.tags[j][1]):
                fail(page, f"the opt-out would send: <{p.tags[j][0]}> on, around or in it carries data-count or data-umami-event")
    # The session link page (decision 5503): nothing runs and nothing is counted there. No <script> at all
    # (not even site.js, so no Umami), no data-count or data-umami-event, and no menu (its button needs site.js).
    if page in SESSION_LINK | APP_LINK:
        for t, a in p.tags:
            if t == "script":
                fail(page, f"a <script> ({(a.get('src') or 'inline').split('?')[0]}): the session link page loads no script")
            if {"data-count", "data-umami-event"} & set(a):
                fail(page, f"<{t}> carries data-count or data-umami-event: the session link page counts nothing")
            if t == "dialog" or {"menu", "menu-btn"} & set((a.get("class") or "").split()):
                fail(page, f"a menu (<{t}>): the session link page has none")
    # The stop page (card-reminder, decision 7528): stop.js alone, nothing counted, noindex, not in sitemap.xml, and its
    # button posts to kerja-prod's card-reminder function only.
    if page in STOP:
        loads = [(a.get("src") or "inline").split("?")[0] for t, a in p.tags if t == "script"]
        if loads != ["stop.js"]:
            fail(page, f"scripts {loads}: the stop page loads stop.js alone (no site.js, so no Umami)")
        for t, a in p.tags:
            if {"data-count", "data-umami-event"} & set(a):
                fail(page, f"<{t}> carries data-count or data-umami-event: the stop page counts nothing")
            if "data-endpoint" in a and a["data-endpoint"] != STOP_FUNCTION:
                fail(page, "a data-endpoint that isn't kerja-prod's card-reminder function")
        if [a.get("data-endpoint") for t, a in p.tags if t == "button" and "data-endpoint" in a] != [STOP_FUNCTION]:
            fail(page, "not exactly one button posting to kerja-prod's card-reminder function")
        robots = [(a.get("content") or "").strip().lower() for _, a in metas if (a.get("name") or "").lower() == "robots"]
        if robots != ["noindex"]:
            fail(page, f"robots meta(s) {robots}, not exactly one 'noindex'")
        if "/" + page[: -len("index.html")] in open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read():
            fail(page, "listed in sitemap.xml")
    # The short link page (AAAAAAAAAAAAAAA 2): one refresh, to Kerja's App Store page; noindex; never in the sitemap.
    refreshes = [a for _, a in metas if (a.get("http-equiv") or "").lower() == "refresh"]
    if page in APP_LINK:
        if [a.get("content") for a in refreshes] != [APP_REFRESH]:
            fail(page, f"refresh meta(s) {[a.get('content') for a in refreshes]}, not exactly one {APP_REFRESH!r}")
        robots = [(a.get("content") or "").strip().lower() for _, a in metas if (a.get("name") or "").lower() == "robots"]
        if robots != ["noindex"]:
            fail(page, f"robots meta(s) {robots}, not exactly one 'noindex'")
        if "/" + page[: -len("index.html")] in open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read():
            fail(page, "listed in sitemap.xml")
    elif refreshes:
        fail(page, "a refresh meta: only the short link page (app/) refreshes")
    if not any(m.startswith(f"FAIL  {page}:") for m in problems):
        lds = sum(1 for t, a in p.tags if t == "script" and a == {"type": LD_TYPE})
        print(f"ok    {page}: CSP exactly as allowed, referrer {REFERRER}, {len(blocks)} inline style block(s) hashed, {attrs} style attribute(s), no static tracker tag, {events} click event(s)"
              + (f", {lds} structured data block(s), each shown on the page" if lds else "")
              + (", no script, no menu (the session link page)" if page in SESSION_LINK else "")
              + (", stop.js alone, nothing counted, noindex, not in sitemap.xml, posting to the card-reminder function (the stop page)" if page in STOP else "")
              + (", no script, no menu, one refresh to Kerja's App Store page, noindex, not in sitemap.xml (the short link page)" if page in APP_LINK else ""))
for page in sorted(APP_LINK - set(FILES)):
    fail(page, "missing: https://trykerja.com/app would answer 404")

# kerja-dev in any published text file; stylesheets load nothing from elsewhere.
for f in FILES:
    if not f.lower().endswith(TEXT_TYPES):
        continue
    text = open(os.path.join(ROOT, f), encoding="utf-8", errors="replace").read()
    if DEV_REF.search(text):
        fail(f, "kerja-dev's project ref is in a published file")
    if f.endswith(".css"):
        for u in re.findall(r"url\(\s*['\"]?([^'\")]+)", text):
            if re.match(r"^\s*(https?:)?//", u, re.I):
                fail(f, f"url() from another site: {u}")
        if re.search(r"@import", text, re.I):
            fail(f, "@import")

# The tracker's copy: byte for byte the pinned release, never edited.
umami_path = os.path.join(ROOT, UMAMI_FILE)
if not os.path.isfile(umami_path):
    fail(UMAMI_FILE, "missing")
else:
    got = hashlib.sha256(open(umami_path, "rb").read()).hexdigest()
    if got != UMAMI_SHA256:
        fail(UMAMI_FILE, f"SHA-256 {got} isn't Umami {UMAMI_VERSION}'s {UMAMI_SHA256}: the copy may not be edited")
    else:
        print(f"ok    {UMAMI_FILE}: Umami {UMAMI_VERSION}, SHA-256 {UMAMI_SHA256}")

# The loader: site.js alone adds the tracker, with the pinned config, after the reviewed storage test.
site_path = os.path.join(ROOT, SITE_JS)
if not os.path.isfile(site_path):
    fail(SITE_JS, "missing")
else:
    js = open(site_path, encoding="utf-8").read()
    stamp = hashlib.sha256(open(umami_path, "rb").read()).hexdigest()[:8] if os.path.isfile(umami_path) else "?"
    configs = TRACKER_BLOCK.findall(js)
    if len(configs) != 1 or js.count("var TRACKER") != 1:
        fail(SITE_JS, f"{len(configs)} TRACKER configs (exactly one expected, starting '  var TRACKER = {{')")
    else:
        block = configs[0]
        # Readable checks first, so a failure says which part changed.
        props = re.findall(r"""^\s*(["']?)([^"'\s:]+)\1\s*:\s*(.*?),?\s*$""", block, re.M)
        keys = [k for _, k, _ in props]
        want_keys = ["src", "attrs", "data-website-id"] + list(TRACKER_ATTRS)
        if keys != want_keys:
            fail(SITE_JS, f"TRACKER's entries are {keys}, not exactly {want_keys}")
        values = {k: v for _, k, v in props}
        if values.get("src") != f'"umami.js?v={stamp}"':
            fail(SITE_JS, f"TRACKER.src is {values.get('src')}, not \"umami.js?v={stamp}\" (run tools/stamp.py)")
        for k, v in TRACKER_ATTRS.items():
            if k in values and values[k] != f'"{v}"':
                fail(SITE_JS, f"TRACKER's {k} is {values[k]}, not \"{v}\"")
        wid = (values.get("data-website-id") or "").strip('"')
        if wid == PLACEHOLDER_ID:
            if PUBLISH:
                fail(SITE_JS, "the Umami website ID is still the placeholder (README.md, \"Website statistics\")")
            else:
                notes.add("the Umami website ID is the placeholder: replace it before publishing (README.md, \"Website statistics\")")
        elif wid != UMAMI_WEBSITE_ID:
            fail(SITE_JS, f"TRACKER's data-website-id isn't Kerja's Umami website ID ({UMAMI_WEBSITE_ID})")
        # Then every byte, the stamp aside.
        got = hashlib.sha256(STAMPED.sub("umami.js?v=STAMP", block).encode("utf-8")).hexdigest()
        if got != TRACKER_SHA256:
            fail(SITE_JS, f"the TRACKER config changed (SHA-256 {got}, stamp aside): re-test it, then update TRACKER_SHA256")
    loaders = LOADER_BLOCK.findall(js)
    if len(loaders) != 1:
        fail(SITE_JS, f"{len(loaders)} [tracker-loader] blocks (one expected)")
    else:
        got = hashlib.sha256(loaders[0].encode("utf-8")).hexdigest()
        if got != LOADER_SHA256:
            fail(SITE_JS, f"the [tracker-loader] block changed (SHA-256 {got}): re-test it, then update LOADER_SHA256")
    rest = js
    for b in configs[:1] + loaders[:1]:
        rest = rest.replace(b, "")
    for what in forbidden(rest):
        fail(SITE_JS, f"outside its pinned TRACKER config and [tracker-loader]: {what}")
    if not any(m.startswith(f"FAIL  {SITE_JS}:") for m in problems):
        print(f"ok    {SITE_JS}: adds the tracker (umami.js?v={stamp}, Kerja's website ID, the six attributes) only from the pinned storage-tested loader")
# Every published file that is neither a page nor a script: no document type that could run a script, and no
# script or script attribute inside (decision 5442).
for f in FILES:
    low = f.lower()
    if low.endswith(NO_DOCUMENT_TYPES):
        fail(f, f"a published {os.path.splitext(f)[1]} document: pages are .html only (PAGE_TYPES)")
        continue
    if low.endswith(PAGE_TYPES) or low.endswith(SCRIPT_TYPES):
        continue
    data = open(os.path.join(ROOT, f), "rb").read().decode("latin-1")
    for rx, what in NO_SCRIPT:
        if rx.search(data):
            fail(f, f"{what} in a published file that isn't a page: only .html pages and the pinned scripts may hold script")

# Every published script by its full SHA-256 (JS_PINS), and no other script published (decision 5440).
for f in FILES:
    if f.lower().endswith(SCRIPT_TYPES) and f not in JS_PINS:
        fail(f, "a published script with no pin: Pages may publish only the scripts in JS_PINS")
for f, want in JS_PINS.items():
    path = os.path.join(ROOT, f)
    if not os.path.isfile(path):
        fail(f, "missing")
        continue
    got = hashlib.sha256(open(path, "rb").read()).hexdigest()
    if got != want:
        fail(f, f"SHA-256 {got} isn't its pin {want}: a change to a published script must update its pin in JS_PINS, in the same reviewed commit")
    elif f != UMAMI_FILE:
        print(f"ok    {f}: SHA-256 {got}, as pinned")
for f in FILES:
    if f.endswith((".js", ".mjs")) and f not in (SITE_JS, UMAMI_FILE) and f not in VENDOR_PINS:
        for what in forbidden(open(os.path.join(ROOT, f), encoding="utf-8", errors="replace").read()):
            fail(f, f"{what}: only site.js's pinned loader may add a script")

# The vendor folder (A3): exactly the pinned GSAP files and their licence notice; nothing else, nowhere else.
for f in FILES:
    if f.startswith(VENDOR_DIR) and f not in VENDOR_PINS and f != VENDOR_NOTICE:
        fail(f, f"published under {VENDOR_DIR}, where only the pinned GSAP {GSAP_VERSION} files and {VENDOR_NOTICE} may be")
if VENDOR_NOTICE not in FILES:
    fail(VENDOR_NOTICE, "missing: the vendor files' licence notice must be published beside them")
elif not any(m.startswith(f"FAIL  {VENDOR_DIR}") for m in problems):
    print(f"ok    {VENDOR_DIR}: GSAP {GSAP_VERSION}'s {len(VENDOR_PINS)} files, byte for byte, and their licence notice; nothing else")

# Apple's app-site-association: published through _config.yml's include:, JSON, byte for byte its pin, and
# the only published file under .well-known (decision 5500).
aasa_path = os.path.join(ROOT, AASA_FILE)
if not os.path.isfile(aasa_path):
    fail(AASA_FILE, "missing")
else:
    aasa = open(aasa_path, "rb").read()
    if AASA_FILE not in FILES:
        fail(AASA_FILE, "Pages wouldn't publish it: _config.yml's include: must list .well-known")
    try:
        json.loads(aasa.decode("utf-8"))
    except ValueError:
        fail(AASA_FILE, "not JSON")
    got = hashlib.sha256(aasa).hexdigest()
    if got != AASA_SHA256:
        fail(AASA_FILE, f"SHA-256 {got} isn't its pin {AASA_SHA256}: a change to it must update AASA_SHA256, in the same reviewed commit")
    if not any(m.startswith(f"FAIL  {AASA_FILE}:") for m in problems):
        print(f"ok    {AASA_FILE}: published, JSON, SHA-256 {got}, as pinned")
for f in FILES:
    if f.startswith(".well-known/") and f != AASA_FILE:
        fail(f, f"published under .well-known, where only {AASA_FILE} may be")

for line in problems:
    print(line)
for line in sorted(notes):
    print("NOTE  " + line)
print(f"checked {len(FILES)} published files: " + ("all pass" if not problems else f"{len(problems)} problem(s)"))
sys.exit(1 if problems else 0)
