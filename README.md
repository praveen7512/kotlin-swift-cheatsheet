# Kotlin → Swift Cheatsheet

A side-by-side Kotlin vs Swift cheatsheet for Kotlin developers learning Swift, with short Hinglish notes.
Live: https://praveen7512.github.io/kotlin-swift-cheatsheet/

## What's inside

- **Quick symbol map**: Kotlin symbols mapped to their Swift equivalents (`val` → `let`, `?:` → `??`, and so on)
- **34 topics** (15 language topics + 14 Compose vs SwiftUI deep-dive sections + 5 Android → iOS app architecture sections): variables, types and collections, optionals, control flow, functions, closures, structs vs classes,
  protocols, enums, generics, error handling, coroutines vs async/await, visibility, ARC, Compose vs SwiftUI
- **Top 10 gotchas for Kotlin devs**
- Search (press `/` to focus), a sticky table of contents, back-to-top, copy buttons, and syntax highlighting

## Structure

```
index.html                    # the whole page (content, CSS, JS inline)
assets/highlight.min.js       # highlight.js 11.11.1 (vendored, no CDN at runtime)
assets/kotlin.min.js          # highlight.js Kotlin grammar
assets/swift.min.js           # highlight.js Swift grammar
assets/highlight-dark.min.css # GitHub Dark syntax theme
.nojekyll                     # tells GitHub Pages to serve files as-is
```

`build/gen.py` regenerates `index.html` from the canvas Page source (local copy `.source.canvas.tsx`, not committed). This is a plain static site. It has no build step and no dependencies, and it uses no canvas kit.

## Run locally

```bash
python3 -m http.server 8000
# open http://localhost:8000/
```

## Deploy

Push to `main`. GitHub Pages serves from `main`, `/` (root).

Note: the code snippets are illustrative and have not been compiled.
