# cyber

*The Vanishing Perimeter*, an interactive guide to enterprise security, with the Enterprise Cyber Risk Watch Map.

The website is a set of static HTML pages in [`docs/`](docs/), served by GitHub Pages and embedded in
[kuthiala.com/cyber](https://www.kuthiala.com/cyber) (Google Sites).

## What the site has

- A start page with the cover, then one page per part of the book: primer, chapters 1 to 11, glossary, acronyms, sources and further reading.
- A contents rail on every page (a drawer on phones and narrow embeds) that lists the current chapter's sections.
- The interactive risk watch map (`map.html`), with 17 risk areas. Each area card links to the chapters that explain it, and each chapter has an "On the risk map" box that links back to its areas.
- Glossary links that show the definition in a pop-up, with a link to the full glossary entry.
- A **↩ Back to …** button that appears after any jump inside the text (a glossary term, a See also link, a map card) and returns the reader to the exact spot they left.
- Search across headings, glossary terms and map areas.
- The full book as a PDF (`the-vanishing-perimeter.pdf`).

Everything stays inside its own frame, so the site works when embedded in Google Sites. Links to outside sources open in a new tab.

## Layout

| Path | What it is |
| --- | --- |
| `src/book.html` | The web edition of the book, as one page. This is the source for the chapter pages. |
| `src/risk-map.html` | The risk watch map, as one page. |
| `src/maps/`, `src/the-vanishing-perimeter.pdf` | Images used by chapter 10, and the PDF. |
| `build/build.py` | Splits the book into pages and adds the navigation, cross-links and search data. |
| `build/assets/` | The site's own CSS and JavaScript. |
| `docs/` | The built website. Do not edit by hand: rebuild it instead. |

## Rebuild after a change

Edit the files in `src/` or `build/`, then run:

```sh
python3 build/build.py
```

It needs only Python 3. It prints the number of pages built and lists any broken internal links. Commit `src/`, `build/` and `docs/` together.

To preview locally: `cd docs && python3 -m http.server 8000`, then open http://localhost:8000.

## Publish with GitHub Pages

One time, in the repository's **Settings → Pages**: under *Build and deployment*, choose *Deploy from a branch*, branch `main`, folder `/docs`, and save. The site is then live at https://akuthiala.github.io/cyber/ and updates a minute or two after each push to `main`.

## Embed in Google Sites (kuthiala.com/cyber)

1. In Google Sites, open the kuthiala.com site in the editor.
2. **Pages** panel → **+** → **New page**, name it `cyber` (its address becomes `/cyber`).
3. On the new page: **Insert** → **Embed** → **Embed code**, paste the following and click **Next**, then **Insert**:

   ```html
   <iframe src="https://akuthiala.github.io/cyber/" style="width:100%;height:1400px;border:0" title="The Vanishing Perimeter"></iframe>
   ```

   Or use **Embed → By URL**, paste `https://akuthiala.github.io/cyber/` and pick *Whole page*.
4. Drag the embed's corner handles to make it full width and tall (about 1,200 to 1,500 px works well).
5. **Publish**.

The ⤢ button in the site's top bar opens the current page in a full browser window, for readers who want more room.

### Optional: a full-screen address such as cyber.kuthiala.com

1. At the DNS provider for kuthiala.com, add a record: type `CNAME`, host `cyber`, value `akuthiala.github.io`.
2. In **Settings → Pages → Custom domain**, enter `cyber.kuthiala.com`, save, and tick **Enforce HTTPS** once the certificate is issued.
3. Update the embed in Google Sites to use `https://cyber.kuthiala.com/`.

## Working on the site with Claude Code

This repository is connected to Claude Code. In a Claude Code session (for example at [claude.ai/code](https://claude.ai/code)) with `akuthiala/cyber` selected, describe the change you want, such as "add a quiz at the end of chapter 3" or "update the risk map with a new area". Claude edits `src/` or `build/`, runs `python3 build/build.py`, checks the result in a browser and opens a pull request. Merging the pull request publishes the change.
