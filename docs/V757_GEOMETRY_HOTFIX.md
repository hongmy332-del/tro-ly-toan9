# V7.5.7 — GeoGebra line-circle natural-language regression

Baseline: V7.5 `7fdb3a74`; observed by teacher on Streamlit. The exact
reported synthetic problem combines a circle and line in a single sentence,
uses "một khoảng", omits the redundant centre in the question, then requests
a diagram and help. The prior bounded grammar rejected it as unsupported.
No problem datum was missing; no GeoGebra service outage was established.

The hotfix accepts bounded joined/separate line-circle statements, explicit
distance phrases and a short allowlist of complete standalone drawing/help
requests. Additional geometric data, contradictions and mismatched named
objects remain rejected. Actual radius, perpendicular distance and line
label are passed to the unchanged structured renderer. No relative-position
answer is inserted as text. The Geometry Constraint Engine itself, AI model
policy, research protocol and scoring data stay unchanged.

Validation: exact reported input, 216 variations (including 0, inside,
tangent and outside distance cases, decimal radii and alternative labels),
14 negative cases, and rendered Streamlit iframe checks at desktop and phone
width. Offline/CI intentionally does not load external GeoGebra; the actual
external applet must still be verified on the official deployment.
