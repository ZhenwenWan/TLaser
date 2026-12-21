# TLaser bilingual Pages sources

Run `python publication/build_pages.py` after `python -m tlaser1d validate` passes.
Copy exactly these seven assets to the existing `ZhenwenWan/Pages` repository:

* `TLaser.html`, `TLaser_CN.html` — the project with both applications.
* `TLaser3D.html`, `TLaser3D_CN.html` — retained coupled-model app.
* `TLaser1D.html`, `TLaser1D_CN.html` — five-layer app, workflows and evidence.
* `TLaser1D_overview.png` — baseline scientific figure.

The host's `styles.css`, other projects and existing media remain unchanged.
Update only the existing TLaser portfolio card with
`python publication/update_index.py --site-root <Pages-checkout>`; no other index cards change.
Use the Pages repository as the preview server root so shared stylesheet/index links resolve.
Run `python publication/check_pages.py --site-root <Pages-checkout>` to check internal assets.
External repository guide links target the release on main: merge the TLaser code PR before
the coordinated Pages PR. Static Pages does not host Streamlit computation.
