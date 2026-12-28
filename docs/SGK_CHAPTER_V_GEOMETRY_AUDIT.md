# Chapter V geometry maintenance — 2026-12-26

Base: 984bd4268c443f1be074ea8df822d7ffbb619148. No release or production deployment.

Scope: numbered exercises 5.1–5.40 of the publicly available 2024 sample KNTT Mathematics 9 volume 1, pp. 83–113. This is not an audit of every example, activity, photograph or subsequent printing. Existing automatic geometry parsers take precedence. New construction rules are restricted to recognized complete exercise statements or three narrowly validated numeric patterns; a bare exercise number is not sufficient. No new UI, tutoring, authentication, or research data changes.

Local verification:
- 39 of 40 numbered source statements produce automatic construction configurations (3 existing; the new rules cover the other 36). Exercise 5.24 is photograph-dependent and deliberately not reconstructed from text alone.
- 55 total views, 52 newly supplied by the fallback construction rules.
- Full pytest suite: 610 passed, 1813 subtests passed; one upstream pytest deprecation warning.
- Chromium static fallback: 104/104 views (52 at two viewport widths). Local Streamlit student journeys: 4/4 (5.6, 5.19, 5.23, 5.40).
- Browser verification blocked the external GeoGebra service intentionally to validate the existing outage fallback. The live remote applet and Gemini image extraction were not verified; command payloads were checked locally.

Release gate: keep this PR draft until production-equivalent live GeoGebra tests, textbook edition/image-dependent cases, coverage of non-numbered activities/examples as required, and CI pass. Do not alter the main branch or release label in this maintenance step. No real student research records were used.

Source reference: https://medialib.qlgd.edu.vn/Uploads/THU_VIEN/shn/2/21/UserFiles/SGK-9-KNTT-T1-BanMau-e4ab4699-4d24-415e-8bde-3b17a66e51ec.pdf
