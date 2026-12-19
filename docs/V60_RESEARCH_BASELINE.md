# V6 Research: baseline and acceptance plan

Baseline deployed revision: 6f9bdbc35c6212ecb9562f78d0a64bd8440d3895.
Manual simulated-student test session: 2026-12-12, six scenarios, 20 learner turns (4+3+4+3+3+3). Source: screenshots and conversation recorded by project supervisor; raw CSV and independent ratings not verified. Not student efficacy data.

| Case | Observed baseline |
|---|---|
| KT01 | Incorrect external-intersection claim detected, corrected, T3 recognized; final presentation feedback incomplete (provisional 19/20). |
| KT02 | Correct conclusion with missing evidence recognized; full reasoning accepted (provisional 20/20). |
| KT03 | Tangent problem: no diagram, first fallback response, intermediate conclusion classified as concluded. |
| KT04 | Correct sequential B17/B15 guidance; diagram remains from part a and state is not per-part. |
| KT05 | Internal tangency: first incorrect conclusion not detected, second response exposes answer, third correct reasoning accepted. |
| KT06 | Correct arc and sector results; last response returns to arc check, exploring state retained, no diagram. |

| ID | Acceptance requirement | Status on initial V6 branch |
|---|---|---|
| L01 | Feedback addresses reasoning, completeness, presentation | Open |
| L02 | Record safe fallback cause; reproduce outage vs quality rejection | Open, not diagnosed from screenshots |
| L03 | Tangent diagram from explicit given values | Prototype, browser validation pending |
| L04 | Hint addresses actual given facts and latest learner step | Open |
| L05 | Intermediate vs final conclusion classified correctly | Open |
| L06 | Distinct diagrams for each subproblem; automatic synchronization | Manual choice prototype, automatic sync open |
| L07 | T1–T3 tracked per subproblem | Open |
| L08 | Reject wrong B17 external tangency at first review | Candidate patch; end-to-end regression pending |
| L09 | Guide correction before revealing answer | Candidate narrow patch; broader policy open |
| L10 | Arc/sector diagram | Prototype, browser validation pending |
| L11 | Recognize verified complete B15 solution across turns | Open |
| L12 | Avoid asking for already checked evidence | Open |

GeoGebra adapter is opt-in, with the old drawing retained. Unsupported problems may use a blank GeoGebra workspace. No student text is passed as executable commands. No automatic reading of student-created GeoGebra drawings yet. Check terms/privacy and browser integration before involving students. References: https://geogebra.github.io/docs/reference/en/GeoGebra_Apps_API/ and https://geogebra.github.io/docs/reference/en/GeoGebra_Apps_Embedding/.

Do not merge/deploy until comparing baseline and current main, running all regression suites including existing tests, testing GeoGebra in a real browser, and retesting KT01–KT06. All acceptance statuses must use actual observed evidence.
