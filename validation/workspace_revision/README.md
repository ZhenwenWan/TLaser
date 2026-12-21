# TLaser1D workspace revision

All 89 repository tests and the delivered numerical audit passed with no failures or skips. After preserving workspace selection across languages, the bilingual render and interaction checks passed again. Controls were exercised for simulator input application, native-model verification, calibration initial estimates and target editing. Unit conversion, positive uncertainty checks, model identity changes, domain guards and stale results are covered.

A live Chrome verification at internal loss 1040 m^-1 independently solved the native simulator and passed all four gates: current RMS 0.00649%, maximum 0.00931%; power RMS 0.00128%, maximum 0.00398%. This is one-device numerical agreement, not measured-device validation.

Chrome review covered editable simulator controls, response overlays/error plots, Chinese calibration and inverse campaign result views, and both language versions of the revised public pages. Ten HTML documents and 80 local links passed publication checks. The public family access block and four statistic tiles were removed. The source repository remains private.

The simulator equations, delivered model fingerprint and training/acceptance gates are unchanged. Existing external TLaser3D runtime requirements remain unchanged.

Compatibility refinement: Streamlit 1.68 batches form edits differently from the workstation version. Verification settings now update outside a form, immediately marking old comparisons stale while keeping native solves button-driven. The final bilingual interaction tests passed with both Streamlit 1.61.1 and 1.68.0 in isolated environments.
