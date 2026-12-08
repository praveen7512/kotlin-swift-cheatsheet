import json, html, re, os, subprocess
OUT = "/workspace/ai-assistant-project/kotlin-swift-cheatsheet-site"
# Source of truth: the canvas Page source (.source.canvas.tsx, local copy, gitignored).
# Extract the SECTIONS / GOTCHAS / QUICK_MAP data literals by evaluating them with node.
_src = open(os.path.join(OUT, ".source.canvas.tsx"), encoding="utf-8").read()
_data = _src[_src.index("type Sec"):_src.index("export default function App")]
_data = re.sub(r"^type Sec = \{[\s\S]*?\};\n", "", _data)
for _t in ["SECTIONS: Sec[]", "GOTCHAS: string[]", "QUICK_MAP: string[][]"]:
    _data = _data.replace("const " + _t + " =", "const " + _t.split(":")[0] + " =")
_js = "/tmp/ks_extract.mjs"
open(_js, "w", encoding="utf-8").write("globalThis.__data=(()=>{" + _data + "\nreturn {SECTIONS, GOTCHAS, QUICK_MAP};})();\n")
_out = subprocess.run(["node", "--experimental-strip-types", "-e",
                       "import('" + _js + "').then(()=>process.stdout.write(JSON.stringify(globalThis.__data)))"],
                      capture_output=True, text=True, check=True).stdout
d = json.loads(_out)
N_TOPICS = len(d["SECTIONS"])
N_COMPOSE = len([x for x in d["SECTIONS"] if x["id"].startswith("compose-")])
N_ARCH = len([x for x in d["SECTIONS"] if x["id"].startswith("arch-")])
SUMMARY = f"{N_TOPICS} topics ({N_COMPOSE} Compose vs SwiftUI, {N_ARCH} Android → iOS architecture) + top 10 gotchas. Kuch dhoondhna ho toh search box mein likho."
SECTIONS, GOTCHAS, QUICK_MAP = d["SECTIONS"], d["GOTCHAS"], d["QUICK_MAP"]

fixes = []
def fix(s):
    o = s
    s = s.replace("${'$'}{", "${")
    if s != o: fixes.append((o, s))
    return s

for s in SECTIONS:
    for k in ("kotlin", "swift", "note", "title", "keys"):
        s[k] = fix(s[k])
GOTCHAS = [fix(g) for g in GOTCHAS]
QUICK_MAP = [[fix(c) for c in r] for r in QUICK_MAP]
print("artifact fixes:", len(fixes))
for o, n in fixes: print("  ", repr(o[:120]), "->", repr(n[:120]))

def esc(s): return html.escape(s, quote=True)

def inline(s):
    """Render `backtick` spans as <code>."""
    parts = re.split(r"(`[^`]*`)", s)
    out = []
    for p in parts:
        if len(p) >= 2 and p.startswith("`") and p.endswith("`"):
            out.append("<code>" + esc(p[1:-1]) + "</code>")
        else:
            out.append(esc(p))
    return "".join(out)

def copy_btn():
    return '<button class="copy" type="button" aria-label="Copy code">Copy</button>'

def code_pane(lang, label, code):
    return f'''<div class="pane pane-{lang}">
  <div class="pane-head"><span class="lang-badge">{label}</span>{copy_btn()}</div>
  <pre><code class="language-{lang}">{esc(code)}</code></pre>
</div>'''

toc_items = [("quick-map", "Quick symbol map", False)]
def group_of(sid):
    if sid.startswith("compose-"):
        return "compose"
    if sid.startswith("arch-"):
        return "arch"
    return None
GROUP_LABELS = {"compose": "Compose vs SwiftUI (deep dive)", "arch": "Android → iOS app architecture"}
for s in SECTIONS:
    toc_items.append((s["id"], f'{s["n"]}. {s["title"]}', group_of(s["id"])))
toc_items.append(("gotchas", "Top 10 gotchas for Kotlin devs", None))
_toc_lines = []
_groups_done = set()
for i, l, grp in toc_items:
    if grp and grp not in _groups_done:
        _toc_lines.append(f'      <li class="toc-group">{esc(GROUP_LABELS[grp])}</li>')
        _groups_done.add(grp)
    _toc_lines.append(f'      <li><a href="#{i}" data-toc="{i}">{esc(l)}</a></li>')
toc_html = "\n".join(_toc_lines)

sections_html = []
for s in SECTIONS:
    table_text = " ".join(
        t["caption"] + " " + " ".join(t["columns"]) + " " + " ".join(" ".join(r) for r in t["rows"])
        for t in s.get("tables", [])
    )
    search_text = (s["title"] + " " + s["keys"] + " " + s["note"] + " " + table_text).lower()
    if s["id"] == "compose-basics":
        sections_html.append('''<div class="group-banner" id="compose-vs-swiftui" data-only-empty>
  <h2>Jetpack Compose vs SwiftUI: deep dive</h2>
  <p>Compose (BOM 2024+, Material3) aur SwiftUI (iOS 17+) ka poora side-by-side comparison: basics, layouts, modifiers, components, state, ViewModel, lists, navigation, side effects, theming, animations, image loading, performance, aur ek mini todo app.</p>
</div>''')
    if s["id"] == "arch-app-lifecycle":
        sections_html.append('''<div class="group-banner group-banner-arch" id="android-ios-architecture" data-only-empty>
  <h2>Android → iOS app architecture</h2>
  <p>Android (Kotlin) developer ke liye iOS app architecture ka map: app lifecycle aur screen lifecycle, Activity / Fragment / Intent / deep links, screens ke beech data passing, aur <code>@Environment</code> vs CompositionLocal vs Hilt. Mapping tables + side-by-side code + Hinglish notes.</p>
</div>''')
    tables_html = ""
    for t in s.get("tables", []):
        head = "".join(f"<th>{inline(c)}</th>" for c in t["columns"])
        body = "\n".join("          <tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in t["rows"])
        tables_html += f'''  <div class="map-table">
    <h3>{inline(t["caption"])}</h3>
    <div class="table-scroll"><table>
        <thead><tr>{head}</tr></thead>
        <tbody>
{body}
        </tbody>
    </table></div>
  </div>
'''
    sections_html.append(f'''<section class="card topic" id="{s["id"]}" data-search="{esc(search_text)}">
  <h2><a class="anchor" href="#{s["id"]}">{esc(s["n"])}. {esc(s["title"])}</a></h2>
{tables_html}  <div class="compare">
{code_pane("kotlin", s.get("leftLabel", "Kotlin"), s["kotlin"])}
{code_pane("swift", s.get("rightLabel", "Swift"), s["swift"])}
  </div>
  <p class="note"><span class="note-label">Note</span> {inline(s["note"])}</p>
</section>''')
sections_html = "\n\n".join(sections_html)

qm_rows = "\n".join(f'        <tr><td>{inline(k)}</td><td>{inline(v)}</td></tr>' for k, v in QUICK_MAP)
gotcha_items = "\n".join(f'    <li>{inline(g)}</li>' for g in GOTCHAS)
gotcha_search = ("top 10 gotchas " + " ".join(GOTCHAS)).lower()

CSS = r'''
:root{
  --bg:#0b0f14; --bg2:#0f141b; --card:#121922; --card2:#161e29; --border:#243040;
  --text:#e6edf3; --muted:#9aa7b5; --accent:#7aa2ff; --kotlin:#b48cff; --swift:#ff9f5a;
  --note-bg:#14202e; --note-border:#2c4a6e; --warn-bg:#2a2112; --warn-border:#7a5a1e; --warn:#f5c76b;
  --code-bg:#0d1117; --radius:14px;
  --mono:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;
  --sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Inter,"Helvetica Neue",Arial,sans-serif;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:84px}
body{margin:0;background:var(--bg);color:var(--text);font-family:var(--sans);line-height:1.6;font-size:16px}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
code{font-family:var(--mono);font-size:.9em;background:#1c2533;border:1px solid #2a3647;border-radius:6px;padding:.05em .35em;color:#ffd9a8}

.topbar{position:sticky;top:0;z-index:20;background:rgba(11,15,20,.88);backdrop-filter:blur(10px);border-bottom:1px solid var(--border)}
.topbar-inner{max-width:1320px;margin:0 auto;padding:12px 20px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
.brand{font-weight:700;font-size:1.15rem;color:var(--text);white-space:nowrap}
.brand .k{color:var(--kotlin)} .brand .s{color:var(--swift)}
.search-wrap{flex:1 1 280px;position:relative;min-width:200px}
.search-wrap svg{position:absolute;left:12px;top:50%;transform:translateY(-50%);opacity:.6}
#search{width:100%;padding:10px 40px 10px 38px;border-radius:10px;border:1px solid var(--border);background:var(--card);color:var(--text);font-size:1rem;outline:none}
#search:focus{border-color:var(--accent);box-shadow:0 0 0 3px rgba(122,162,255,.18)}
#clear{position:absolute;right:8px;top:50%;transform:translateY(-50%);background:transparent;border:0;color:var(--muted);font-size:1.2rem;cursor:pointer;display:none;padding:2px 8px}

.layout{max-width:1320px;margin:0 auto;padding:24px 20px 80px;display:grid;grid-template-columns:260px minmax(0,1fr);gap:28px}
.sidebar{position:sticky;top:84px;align-self:start;max-height:calc(100vh - 100px);overflow:auto;padding-right:6px}
.sidebar h3{margin:0 0 8px;font-size:.8rem;text-transform:uppercase;letter-spacing:.08em;color:var(--muted)}
.toc{list-style:none;margin:0;padding:0}
.toc li a{display:block;padding:6px 10px;border-radius:8px;color:#c3cdd8;font-size:.93rem;border-left:2px solid transparent}
.toc li a:hover{background:var(--card);text-decoration:none;color:var(--text)}
.toc li a.active{color:var(--text);background:var(--card2);border-left-color:var(--accent)}
.toc-mobile{display:none}

.hero{margin-bottom:22px}
.hero h1{margin:0 0 8px;font-size:2.2rem;line-height:1.2;letter-spacing:-.01em}
.hero p{margin:0;color:var(--muted);font-size:1.05rem}
.hero .legend{margin-top:14px;display:flex;gap:10px;flex-wrap:wrap}
.pill{font-size:.82rem;padding:3px 10px;border-radius:999px;border:1px solid var(--border);color:var(--muted)}
#status{margin:10px 0 0;color:var(--muted);font-size:.95rem}

.card{background:var(--card);border:1px solid var(--border);border-radius:var(--radius);padding:20px 22px;margin:0 0 22px}
.card h2{margin:0 0 14px;font-size:1.35rem}
.card h2 .anchor{color:var(--text)}
.card h2 .anchor:hover{text-decoration:none;color:var(--accent)}

.compare{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:0;border:1px solid var(--border);border-radius:12px;overflow:hidden}
.pane{min-width:0;background:var(--code-bg);display:flex;flex-direction:column}
.pane + .pane{border-left:1px solid var(--border)}
.pane-head{display:flex;justify-content:space-between;align-items:center;padding:7px 12px;background:var(--card2);border-bottom:1px solid var(--border)}
.lang-badge{font-weight:700;font-size:.82rem;letter-spacing:.04em;text-transform:uppercase}
.pane-kotlin .lang-badge{color:var(--kotlin)}
.pane-swift .lang-badge{color:var(--swift)}
.copy{background:transparent;border:1px solid var(--border);color:var(--muted);border-radius:6px;padding:2px 9px;font-size:.78rem;cursor:pointer}
.copy:hover{color:var(--text);border-color:var(--accent)}
pre{margin:0;overflow-x:auto;flex:1}
pre code.hljs, pre code{display:block;background:transparent;border:0;padding:14px 16px;font-family:var(--mono);font-size:.88rem;line-height:1.55;tab-size:4;white-space:pre;color:#c9d1d9}

.note{margin:14px 0 0;padding:12px 14px;background:var(--note-bg);border:1px solid var(--note-border);border-left:4px solid var(--accent);border-radius:10px}
.note-label{font-weight:700;color:var(--accent);margin-right:6px;font-size:.85rem;text-transform:uppercase;letter-spacing:.05em}

table{width:100%;border-collapse:collapse;font-size:.98rem}
th,td{text-align:left;padding:9px 12px;border-bottom:1px solid var(--border);vertical-align:top}
thead th{color:var(--muted);font-size:.82rem;text-transform:uppercase;letter-spacing:.06em}
th.k{color:var(--kotlin)} th.s{color:var(--swift)}
tbody tr:hover{background:var(--card2)}

.callout{padding:12px 14px;background:var(--warn-bg);border:1px solid var(--warn-border);border-left:4px solid var(--warn);border-radius:10px;margin-bottom:14px}
.callout strong{color:var(--warn)}
ol.gotchas{margin:0;padding-left:1.4em}
ol.gotchas li{margin:8px 0;padding-left:4px}
ol.gotchas li::marker{color:var(--warn);font-weight:700}

.empty{display:none;text-align:center;color:var(--muted);padding:40px 10px}
.hidden{display:none !important}

#top-btn{position:fixed;right:22px;bottom:22px;width:46px;height:46px;border-radius:50%;border:1px solid var(--border);background:var(--card2);color:var(--text);font-size:1.2rem;cursor:pointer;box-shadow:0 6px 20px rgba(0,0,0,.4);opacity:0;pointer-events:none;transition:opacity .2s}
#top-btn.show{opacity:1;pointer-events:auto}
#top-btn:hover{border-color:var(--accent)}

footer{max-width:1320px;margin:0 auto;padding:0 20px 40px;color:var(--muted);font-size:.88rem}

.toc-group{margin:12px 0 4px;padding:4px 10px;font-size:.75rem;text-transform:uppercase;letter-spacing:.08em;color:var(--swift);border-top:1px solid var(--border)}
.group-banner{margin:34px 0 22px;padding:20px 22px;border-radius:var(--radius);border:1px solid var(--border);background:linear-gradient(135deg,rgba(180,140,255,.12),rgba(255,159,90,.12))}
.group-banner h2{margin:0 0 6px;font-size:1.5rem}
.group-banner p{margin:0;color:var(--muted)}

.map-table{margin:0 0 18px}
.map-table h3{margin:0 0 8px;font-size:1rem;color:var(--muted);font-weight:600}
.table-scroll{overflow-x:auto;border:1px solid var(--border);border-radius:10px}
.map-table table{min-width:520px}
.map-table thead th{background:var(--card2)}
.group-banner-arch{background:linear-gradient(135deg,rgba(122,162,255,.14),rgba(120,220,170,.12))}

@media (max-width:980px){
  .layout{grid-template-columns:1fr;gap:16px}
  .sidebar{display:none}
  .toc-mobile{display:block;background:var(--card);border:1px solid var(--border);border-radius:12px;margin-bottom:18px}
  .toc-mobile summary{cursor:pointer;padding:12px 16px;font-weight:600}
  .toc-mobile .toc{padding:0 8px 10px;columns:2;column-gap:10px}
  .toc-mobile .toc li{break-inside:avoid}
}
@media (max-width:760px){
  .compare{grid-template-columns:1fr}
  .pane + .pane{border-left:0;border-top:1px solid var(--border)}
  .hero h1{font-size:1.7rem}
  .card{padding:16px}
  .toc-mobile .toc{columns:1}
}
'''

JS = (r'''
(function () {
  "use strict";
  var SUMMARY_TEXT = __SUMMARY__;
  var input = document.getElementById("search");
  var clearBtn = document.getElementById("clear");
  var status = document.getElementById("status");
  var topics = Array.prototype.slice.call(document.querySelectorAll("[data-search]"));
  var onlyWhenEmpty = Array.prototype.slice.call(document.querySelectorAll("[data-only-empty]"));
  var emptyMsg = document.getElementById("no-results");

  function applyFilter() {
    var q = input.value.trim().toLowerCase();
    var topicHits = 0, gotchaHits = 0;
    topics.forEach(function (el) {
      var hit = q === "" || el.getAttribute("data-search").toLowerCase().indexOf(q) !== -1;
      el.classList.toggle("hidden", !hit);
      if (hit) { if (el.id === "gotchas") gotchaHits++; else topicHits++; }
    });
    onlyWhenEmpty.forEach(function (el) { el.classList.toggle("hidden", q !== ""); });
    clearBtn.style.display = q === "" ? "none" : "block";
    if (q === "") {
      status.textContent = SUMMARY_TEXT;
      emptyMsg.style.display = "none";
    } else {
      var n = topicHits + gotchaHits;
      status.textContent = n + " section mile.";
      emptyMsg.style.display = n === 0 ? "block" : "none";
    }
  }
  input.addEventListener("input", applyFilter);
  clearBtn.addEventListener("click", function () { input.value = ""; applyFilter(); input.focus(); });
  document.addEventListener("keydown", function (e) {
    if (e.key === "/" && document.activeElement !== input) { e.preventDefault(); input.focus(); }
    if (e.key === "Escape" && document.activeElement === input) { input.value = ""; applyFilter(); }
  });

  // Copy buttons
  document.querySelectorAll(".copy").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var code = btn.closest(".pane").querySelector("pre code");
      var text = code.textContent;
      function done() { btn.textContent = "Copied!"; setTimeout(function () { btn.textContent = "Copy"; }, 1400); }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, function () { fallback(text); done(); });
      } else { fallback(text); done(); }
    });
  });
  function fallback(text) {
    var ta = document.createElement("textarea");
    ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
    document.body.appendChild(ta); ta.select();
    try { document.execCommand("copy"); } catch (e) {}
    document.body.removeChild(ta);
  }

  // Back to top
  var topBtn = document.getElementById("top-btn");
  function onScroll() { topBtn.classList.toggle("show", window.scrollY > 400); }
  window.addEventListener("scroll", onScroll, { passive: true });
  topBtn.addEventListener("click", function () { window.scrollTo({ top: 0, behavior: "smooth" }); });
  onScroll();

  // TOC active state
  var tocLinks = Array.prototype.slice.call(document.querySelectorAll("[data-toc]"));
  var byId = {};
  tocLinks.forEach(function (a) { (byId[a.getAttribute("data-toc")] = byId[a.getAttribute("data-toc")] || []).push(a); });
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) {
          tocLinks.forEach(function (a) { a.classList.remove("active"); });
          (byId[en.target.id] || []).forEach(function (a) { a.classList.add("active"); });
        }
      });
    }, { rootMargin: "-80px 0px -70% 0px", threshold: 0 });
    document.querySelectorAll("main section[id]").forEach(function (s) { io.observe(s); });
  }
  document.querySelectorAll(".toc-mobile .toc a").forEach(function (a) {
    a.addEventListener("click", function () { a.closest("details").open = false; });
  });

  // Syntax highlighting (local highlight.js)
  if (window.hljs) {
    document.querySelectorAll("pre code").forEach(function (el) { window.hljs.highlightElement(el); });
  }
})();
''')

page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kotlin → Swift Cheatsheet</title>
<meta name="description" content="Kotlin aati hai, toh Swift ko usi se map karke seekho. Side-by-side Kotlin vs Swift cheatsheet with Hinglish notes.">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><rect width='64' height='64' rx='14' fill='%230b0f14'/><text x='32' y='42' font-size='30' text-anchor='middle' font-family='sans-serif' fill='%23ff9f5a'>K→S</text></svg>">
<link rel="stylesheet" href="assets/highlight-dark.min.css">
<style>{CSS}</style>
</head>
<body>
<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="#top"><span class="k">Kotlin</span> → <span class="s">Swift</span> Cheatsheet</a>
    <div class="search-wrap">
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
      <input id="search" type="search" placeholder="Search… e.g. optional, actor, struct  (press /)" autocomplete="off" aria-label="Search topics">
      <button id="clear" type="button" aria-label="Clear search">×</button>
    </div>
  </div>
</header>

<div class="layout" id="top">
  <aside class="sidebar" aria-label="Table of contents">
    <h3>Contents</h3>
    <ul class="toc">
{toc_html}
    </ul>
  </aside>

  <main>
    <div class="hero">
      <h1>Kotlin → Swift Cheatsheet</h1>
      <p>Kotlin aati hai, toh Swift ko usi se map karke seekho. Har section mein Kotlin aur Swift ka code saath-saath hai, aur neeche ek Hinglish gotcha note.</p>
      <div class="legend"><span class="pill">{N_TOPICS} topics</span><span class="pill">{N_COMPOSE} Compose vs SwiftUI</span><span class="pill">{N_ARCH} Android → iOS architecture</span><span class="pill">Quick symbol map</span><span class="pill">Top 10 gotchas</span><span class="pill">Side-by-side code</span></div>
      <p id="status" aria-live="polite">{SUMMARY}</p>
    </div>

    <details class="toc-mobile" data-only-empty>
      <summary>📑 Contents</summary>
      <ul class="toc">
{toc_html}
      </ul>
    </details>

    <section class="card" id="quick-map" data-only-empty>
      <h2><a class="anchor" href="#quick-map">Quick symbol map</a></h2>
      <table>
        <thead><tr><th class="k">Kotlin</th><th class="s">Swift</th></tr></thead>
        <tbody>
{qm_rows}
        </tbody>
      </table>
    </section>

{sections_html}

    <section class="card" id="gotchas" data-search="{esc(gotcha_search)}">
      <h2><a class="anchor" href="#gotchas">Top 10 gotchas for Kotlin devs</a></h2>
      <div class="callout"><strong>Sabse pehle ye 3 yaad rakho:</strong> Structs copy hote hain, argument labels call site pe likhne padte hain, aur ARC cycles ke liye <code>[weak self]</code>.</div>
      <ol class="gotchas">
{gotcha_items}
      </ol>
    </section>

    <div class="empty" id="no-results">Koi section nahi mila. Doosra keyword try karo.</div>
  </main>
</div>

<footer>Kotlin → Swift Cheatsheet · Code snippets are illustrative and were not compiled.</footer>

<button id="top-btn" type="button" aria-label="Back to top" title="Back to top">↑</button>

<script src="assets/highlight.min.js"></script>
<script src="assets/kotlin.min.js"></script>
<script src="assets/swift.min.js"></script>
<script>{JS}</script>
</body>
</html>
'''
page = page.replace("__SUMMARY__", json.dumps(SUMMARY, ensure_ascii=False))
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(page)
print("wrote index.html", len(page))
