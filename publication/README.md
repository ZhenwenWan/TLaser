# TLaser bilingual Pages sources

Run `python publication/build_pages.py` after `python -m tlaser1d validate` passes.
When changing the legacy download guides, first run `python publication/build_launch_guides.py`
(requires the documentation tools `reportlab` and `pypdf`), then rebuild the pages.
Copy the contents of `publication/site/` to the existing Pages checkout:

* `TLaser.html`, `TLaser_CN.html` — the project with both applications.
* `TLaser3D.html`, `TLaser3D_CN.html` — the original full TLaser pages, renamed.
* `TLaser3D_User_Guide.html`, `TLaser3D_User_Guide_CN.html` — source-install guides.
* `TLaser1D.html`, `TLaser1D_CN.html` — redirects to the dedicated project pages.
* `Projects/TLaser1D/` — PDetector-style bilingual pages, stylesheet, user guides,
  scientific overview and numerical validation summary.
* `TLaser_User_Manual*.md/pdf` — bilingual source-install manuals.

The host's `styles.css`, other projects and existing media remain unchanged.
Update only the existing TLaser portfolio card with
`python publication/update_index.py --site-root <Pages-checkout>`; no other index cards change.
Use the Pages repository as the preview server root so shared stylesheet/index links resolve.
Run `python publication/check_pages.py --site-root <Pages-checkout>` to check internal assets.
TLaser source is public. Publish the generated site tree, with repository links,
clone instructions and `python3.12 -m venv .venv`. Public pages and guides do not
link dated application bundles or source ZIPs. Optional maintainer packaging
recipes remain available separately under `distribution/`. The checker verifies
all TLaser HTML documents, nested guides, public source access and local links,
plus the PDetector pages when present in the site checkout. Static Pages does not
host Streamlit computation. Keep the shared stylesheet and demonstration media.
Treat the legacy manual PDFs as binary in the Pages checkout (`TLaser_User_Manual*.pdf binary`
in `.gitattributes`) so newline conversion cannot corrupt their cross-reference offsets.
