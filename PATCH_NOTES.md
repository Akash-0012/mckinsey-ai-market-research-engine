# Generic Research Engine & Quality Patch

## Files Changed
1. `services/llm.py` - Exponential backoff with jitter and `Retry-After` handling for Groq rate limits.
2. `services/pdf.py` - Fixed Unicode punctuation `?` replacement bug; added cover page (title, industry, geography, timeframe, date); tightened Evidence Appendix spacing.
3. `workflow/graph.py` - Passes `geography`, `timeframe`, and `industry` to `make_pdf()` and avoids duplicate PDF generation.
4. `agents/validate.py` - Added disk caching (`storage/cache/support_check_cache.json`) and targeted smaller-batch retries for failed semantic support checks.
5. `agents/planner.py` - Removed hardcoded AI assumptions; adapts task planning to commercial vs. non-commercial topics.
6. `agents/aggregate.py` - Made `_is_company_offer_claim()` industry-neutral (EV, cybersecurity, healthcare, renewable energy, etc.).
7. `agents/report.py` - Fixed market-size consistency between cited figures and `Method and Limitations`; adapts sections for non-commercial topics; separates confirmed competitors from preliminary leads.
8. `test_generic_topics.py` - Offline regression tests for PDF punctuation, market-size consistency, and generic topics.

## How to Apply (PowerShell)
1. Extract this ZIP into your project root and choose **Replace/Overwrite**.
2. Optionally remove obsolete root files:
   ```powershell
   Remove-Item -Force -ErrorAction SilentlyContinue "PATCH_README.txt", "patch_lakh_crore.py", "project_source.zip"
   ```
3. Run the offline regression tests:
   ```powershell
   & ".\.venv\Scripts\python.exe" -m pytest test_generic_topics.py test_pdf.py test_report_rules.py
   ```
