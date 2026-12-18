# Contributing

Pull requests, reproducibility checks, and corrections are welcome.

1. Run `python -m unittest discover -s tests -v` before opening a PR.
2. Keep `data/` and `web/data/` strictly in sync (never commit raw `.tif`, `.fits.gz`, `.IMG`, or credentials).
3. Clearly separate deterministic code/measurements from any AI-assisted drafting or editing.
4. For scientific corrections (e.g., new ground-based RV constraints or DPAC errata), include the exact paper/DOI or TAP query used to verify.
