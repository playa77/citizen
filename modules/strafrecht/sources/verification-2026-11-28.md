# WP-139 primary-law verification — 2026-11-28

Official consolidated Gesetze im Internet HTML inspected on 2026-11-28.
`snapshots-2026-11-28.json` records publisher URLs, byte lengths and SHA-256.
Raw public HTML is temporary, not deployment corpus ingestion. No embeddings or
live inference. One publisher request in flight with >=2-second spacing; one
successful host-network attempt per resource. Initial web-tool timeout and
sandbox DNS failure for §40 preceded its successful third aggregate attempt;
no further retries. Initial batch 18 resources, five-resource bounded supplement;
each batch completed within its declared ten-minute/two-minute elapsed budget.
No credentials used. Parameters proposed, copy draft; human review pending.

| Primary provision | Verified scope and implementation consequence |
|---|---|
| [StGB §40](https://www.gesetze-im-internet.de/stgb/__40.html) | Court determines daily amount considering personal/economic circumstances and average net income per day, including possible income and indispensable subsistence minimum. Daily amount EUR1–30000. No statutory monthly/30 divisor. Calculator compares explicitly supplied net income and explicit period length as conditional arithmetic, retaining exact fraction and display-only cent rounding. It does not determine income, eligibility, number of days or sentence. |
| [StGB §78](https://www.gesetze-im-internet.de/stgb/__78.html), [§78a](https://www.gesetze-im-internet.de/stgb/__78a.html), [§78b](https://www.gesetze-im-internet.de/stgb/__78b.html), [§78c](https://www.gesetze-im-internet.de/stgb/__78c.html) | Statutory threat, completion/result, non-limitation exceptions, suspension and specific interruption events interact. Module returns information/referral only, without expiry date or assertion that limitation has occurred. |
| [StPO §43](https://www.gesetze-im-internet.de/stpo/__43.html) | Week/month corresponding weekday/day number; absent month day uses month end. Saturday/Sunday/general holiday shifts to next working day. Existing StPO civil/state calendar with separately confirmed local holidays. |
| [StPO §410](https://www.gesetze-im-internet.de/stpo/__410.html) | Accused may object within two weeks after service to issuing court, in writing or recorded at registry. Form-only preparation is not filing; separately confirmed valid domestic service and ordinary admissible objection required. |
| [StPO §314](https://www.gesetze-im-internet.de/stpo/__314.html), [§341](https://www.gesetze-im-internet.de/stpo/__341.html) | Berufung/Revision filing each one week after pronouncement. Absence generally shifts trigger to service, except specified authorised-counsel representation regimes. Separate presence/event and absence-without-representation/service rules; admissible remedy must be confirmed. These are filing clocks, not later reasoning deadlines. |
| [StPO §171](https://www.gesetze-im-internet.de/stpo/__171.html), [§172](https://www.gesetze-im-internet.de/stpo/__172.html) | Injured applicant complaint: two weeks after legally effective notification of §171 notice, only with prescribed instruction. Court application: one month after superior-prosecutor refusal notification with prescribed instruction, separately excluding §172(2) inadmissibility grounds. Court application requires lawyer signature and OLG filing; no automated court-application draft. Distinct notification dates and qualified roles, not generic issue dates. |
| [StPO §136](https://www.gesetze-im-internet.de/stpo/__136.html) | Accused right not to speak on merits and to consult chosen defence counsel even before questioning. No blanket statement about ignoring summons or witness obligations. |
| [StPO §140](https://www.gesetze-im-internet.de/stpo/__140.html), [§141](https://www.gesetze-im-internet.de/stpo/__141.html) | Mandatory-defence grounds and appointment procedure are separate. Preparation asks counsel to assess grounds and route; no financial-need-only entitlement determination or appointment guarantee. |
| [StPO §411](https://www.gesetze-im-internet.de/stpo/__411.html) | Trial after admissible objection and court not bound by challenged penal order. Worsening is possible; special §411(1) amount-only agreed decision differs. Module does not choose objection scope or defence strategy. |
| [StPO §395](https://www.gesetze-im-internet.de/stpo/__395.html), [§406i](https://www.gesetze-im-internet.de/stpo/__406i.html) | Conditional accessory-prosecution eligibility and victim information rights. Module supplies preparation/referral, not eligibility adjudication, offence classification or unreviewed third-party allegations. |
| [JGG §1](https://www.gesetze-im-internet.de/jgg/__1.html), [§109](https://www.gesetze-im-internet.de/jgg/__109.html) | Ages at act, youth/young-adult procedural application and special appeal/rule interactions demand separate assessment. These regimes are excluded from automatic ordinary dates and §40 comparisons rather than silently treated as adult ordinary law. |
| [SGB XIV §1](https://www.gesetze-im-internet.de/sgb_14/__1.html) | Social compensation addresses consequences of qualifying harmful events. Module provides victim-support crossover referral, no entitlement or award calculation. |
| [StGB index](https://www.gesetze-im-internet.de/stgb/index.html), [JGG index](https://www.gesetze-im-internet.de/jgg/index.html), [SGB XIV index](https://www.gesetze-im-internet.de/sgb_14/index.html) | Publisher slugs stgb, jgg, sgb_14 and canonical law names verified; source types stgb, jgg, sgb14 added through existing adapters and migration 024. StPO/OWiG reused. |

## Input and quality limits

Each clock requires separately confirmed statutory applicability and trigger.
Unconfirmed documents/dates, contradictory presence/absence, youth/special/
foreign regimes, disputed triggers and absent §172 instruction produce no date.
Qualified notification may be recorded in `zugang_tatsaechlich` only after its
legal effectiveness is confirmed; bare receipt does not establish it.

Tagessatz arithmetic supports confirmed 2026 parameters only. An explicit
`CITIZEN_CRIMINAL_FACTS:` block replaces model-created confirmations; unknown
fields and duplicate JSON fields are rejected. Arithmetic does not establish
facts, adequate subsistence, legitimate egress or legal readiness. PostgreSQL
adapter tests use synthetic rows; no deployed corpus population is claimed.
