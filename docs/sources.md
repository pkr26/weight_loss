# Sources and Evidence Maintenance

The references below support competitor observations, platform constraints and security design. Product-specific policies, numeric quality targets, retention proposals and estimates remain our own planned decisions until reviewed. A vendor feature page does not prove our implementation works, establish a clinical effect, or certify compliance.

Competitor reference refresh: November 14, 2026. All 36 URLs in the October competitor inventory were reviewed, plus supplemental official discovery sources; see the [per-source evidence](../evidence/planning/2026-11-14-zero-research.json) and [current scope report](zero-ios-research.md). This refresh does not revalidate every platform, security, medical or legal reference below; their last register review remains October 20, 2026. Before enabling real-user processing or releasing, refresh the consequential Apple, vendor and jurisdiction requirements and record the version/date in the relevant decision or review. Keep publication dates distinct from access dates.

## Zero behavior baseline

The [91-requirement evidence inventory](../output/zero-feature-parity.json) retains source URLs and uncertainty per feature. Use it for exact traceability instead of reconstructing entitlement behavior from old marketing. The current baseline has 91 features across 13 groups, including the November medication additions. No signed-in paid-account walkthrough has been completed; unknown presets, complete badge/challenge catalogs, and contradictory tier details remain assigned to O013.

| Source | Supported area and limits |
| --- | --- |
| [Current App Store listing](https://apps.apple.com/us/app/zero-fasting-food-tracker/id1168348542) | Public feature description, current release notes and Apple surfaces; selected reviews are anecdotes. |
| [Free experience](https://zerofasting.zendesk.com/hc/en-us/articles/55193563343003-Is-Zero-still-free-Understanding-the-free-experience-and-Zero-Plus) | Latest published free access boundary; our app has no corresponding paywalls. |
| [Plus comparison](https://zerofasting.zendesk.com/hc/en-us/articles/4402552785691-What-are-the-Benefits-of-Zero-Plus) | Premium groups and integrations; some details conflict with newer listing/help. |
| [Starting and ending a fast](https://zerofasting.zendesk.com/hc/en-us/articles/56043520326171-Starting-and-Ending-a-Fast) | Timer, completion summary and sharing behavior. |
| [Offline use](https://zerofasting.zendesk.com/hc/en-us/articles/55737777257115-Using-Zero-Without-an-Internet-Connection) | November 29 follow-up. Zero documents offline basic timer actions and a connectivity requirement for meal logging. |
| [Downloading Zero data](https://zerofasting.zendesk.com/hc/en-us/articles/360005514053-Download-My-Data) | November 29 follow-up. Describes a password and ZIP of JSON files. R04 still needs authorized representative files and schema validation. |
| [Meal logging and editing](https://zerofasting.zendesk.com/hc/en-us/articles/45202735335451-Meal-Logging-and-Editing) | Logging modes, saved/frequent meals, corrections and quick entry. |
| [Protein Score](https://zerofasting.zendesk.com/hc/en-us/articles/45241450249115-Protein-Score) | Advertised score behavior, without a complete public equation. |
| [Fat Burning Mode](https://zerofasting.zendesk.com/hc/en-us/articles/21216678252187-Fat-Burning-Mode) | Vendor-described inputs and displays, not independent biological validation. |
| [Water logging](https://zerofasting.zendesk.com/hc/en-us/articles/47036746293019-Water-Logging) | Published hydration interactions and current-day limitation. |
| [Me tab and progress](https://zerofasting.zendesk.com/hc/en-us/articles/360041323933-Me-Tab-Tracking-Your-Progress) | History, metrics and chart customization; some calendar details predate six pillars. |
| [Fasting streaks](https://zerofasting.zendesk.com/hc/en-us/articles/360018083413-Fasting-Streaks) | Gap-based streak behavior and backfilled records. |
| [Challenges](https://zerofasting.zendesk.com/hc/en-us/articles/1500000458301-Challenges) | Timed/rolling membership, progress and sharing rules. |
| [Achievement management](https://zerofasting.zendesk.com/hc/en-us/articles/55737899483803-Can-I-Remove-or-Reset-an-Achievement) | Published award permanence and reset behavior. |
| [Learning library](https://zerofasting.zendesk.com/hc/en-us/articles/360047514954-Learn-Content-Search-and-Bookmarks) | Multimedia formats, search, bookmarks and feedback. |
| [Watch](https://zerofasting.zendesk.com/hc/en-us/articles/360008775614-Using-Zero-with-Apple-Watch) | Public companion controls and connectivity requirements. |

## Apple platform and privacy

| Source | Implementation relevance |
| --- | --- |
| [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/) | Health data, AI disclosure/permission, accounts, privacy, original work and submission requirements. |
| [HealthKit privacy](https://developer.apple.com/documentation/healthkit/protecting-user-privacy) | Fine-grained health access and privacy limitations. |
| [HealthKit authorization](https://developer.apple.com/documentation/healthkit/authorizing-access-to-health-data) | Permission/availability semantics; an empty read is not proof of denial or zero. |
| [HealthKit data types](https://developer.apple.com/documentation/healthkit/data-types) | Verify identifiers, dimensions and minimum OS for each supported field. |
| [HealthKit nutrition identifiers](https://developer.apple.com/documentation/healthkit/nutrition-type-identifiers) | Confirmed nutrient/water write mapping. |
| [SwiftData CloudKit disabled configuration](https://developer.apple.com/documentation/swiftdata/modelconfiguration/cloudkitdatabase-swift.struct/none) | Explicit local-store configuration. |
| [Data Protection classes](https://support.apple.com/guide/security/data-protection-classes-secb010e978a/web) | File-protection choice and locked-device testing. |
| [Device-only unlocked Keychain](https://developer.apple.com/documentation/security/ksecattraccessiblewhenunlockedthisdeviceonly) | Authentication credential accessibility policy. |
| [Widget dates](https://developer.apple.com/documentation/widgetkit/displaying-dynamic-dates) | Timestamp-based display without a constantly executing timer. |
| [Interactive widgets and intents](https://developer.apple.com/documentation/widgetkit/adding-interactivity-to-widgets-and-live-activities) | Process execution boundaries and shared command behavior. |
| [ActivityKit lifecycle](https://developer.apple.com/documentation/activitykit/displaying-live-data-with-live-activities) | Active lifetime limits and required fallback. |
| [Foundation Models](https://developer.apple.com/foundation-models-framework/) | Available model/tool capabilities; runtime eligibility and quality remain conditional. |
| [Private Cloud Compute eligibility](https://developer.apple.com/private-cloud-compute/) | Entitlement/eligibility-dependent option; do not assume universal unlimited free cloud AI. |
| [Swift 6 adoption](https://developer.apple.com/documentation/swift/adoptingswift6) | Concurrency migration and compiler-check discipline. |
| [Accessibility](https://developer.apple.com/design/human-interface-guidelines/accessibility) | Native interaction, text, contrast and assistive-technology review. |
| [Charts](https://developer.apple.com/design/human-interface-guidelines/charts) | Accessible, meaningful chart interaction. |

## Backend and development controls

| Source | Implementation relevance |
| --- | --- |
| [Supabase Edge Functions](https://supabase.com/docs/guides/functions) | TypeScript/Deno gateway and local development. |
| [Supabase row-level security](https://supabase.com/docs/guides/database/postgres/row-level-security) | Owner authorization, grants, policy review and privileged-role limitations. |
| [Supabase Storage access control](https://supabase.com/docs/guides/storage/security/access-control) | Private media and separate storage authorization. |
| [Supabase sessions](https://supabase.com/docs/guides/auth/sessions) | Token/session lifecycle and configured-limit behavior. |
| [Supabase identity linking](https://supabase.com/docs/guides/auth/auth-identity-linking) | Same-email linking behavior and takeover review. |
| [Supabase Apple authentication](https://supabase.com/docs/guides/auth/social-login/auth-apple) | Native identity integration and token proof. |
| [XcodeGen](https://github.com/yonaskolb/XcodeGen) | Reproducible project generation from reviewed configuration. |
| [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use) | Least-privilege jobs, untrusted code separation and dependency/action pinning. |
| [OWASP MASVS](https://mas.owasp.org/MASVS/) | Mobile control assessment areas; not a certification claim. |
| [OWASP object authorization](https://api-security.owasp.org/editions/2023/en/0xa1-broken-object-level-authorization/) | Dedicated two-identity API tests. |
| [USDA API guide](https://fdc.nal.usda.gov/api-guide/) | Public-domain food data, protected key, limits and provenance. |
| [USDA datasets](https://fdc.nal.usda.gov/download-datasets/) | Optional local/cache data source with version control. |

## Health and consumer data evidence

| Source | Interpretation |
| --- | --- |
| [Time-restricted eating randomized trial](https://pubmed.ncbi.nlm.nih.gov/35443107/) | One regimen/population did not significantly outperform calorie restriction alone; avoid universal superiority claims. |
| [4 to 3 fasting randomized trial](https://pubmed.ncbi.nlm.nih.gov/40163873/) | A different regimen with intensive behavioral support; do not extrapolate to every daily fasting schedule. |
| [NIH fasting guidance](https://newsinhealth.nih.gov/2019/12/fast-or-not-fast) | Context for clinical eligibility and professional review; not a complete product protocol. |
| [HHS health-app resources](https://www.hhs.gov/hipaa/for-professionals/special-topics/health-apps/index.html) | Assess actual HIPAA roles and relationships rather than assuming coverage. |
| [FTC Health Breach Notification Rule announcement](https://www.ftc.gov/news-events/news/press-releases/2024/04/ftc-finalizes-changes-health-breach-notification-rule) | Consumer-health breach-rule context. |
| [Current 16 CFR Part 318](https://www.ecfr.gov/current/title-16/chapter-I/subchapter-C/part-318) | Current rule text for qualified applicability and incident-notice review. |
| [Washington Attorney General](https://www.atg.wa.gov/protecting-washingtonians-personal-health-data-and-privacy) | State consumer-health scope and rights review. |
| [Nevada NRS 603A](https://www.leg.state.nv.us/NRS/NRS-603A.html) | State privacy/consumer-health provisions for launch-territory analysis. |
| [California privacy FAQ](https://www.cppa.ca.gov/faq.html) | Qualified applicability/threshold review. |

## Updating evidence

### Supplemental product-audit references, November 14, 2026

These public pages were inspected during the product audit. They inform workflow comparisons in [product-roadmap.md](product-roadmap.md), not new claims about Zero parity or implementation readiness. No competitor account, private export, paid walkthrough or private algorithm was accessed.

| Source | Observation and limitation |
| --- | --- |
| [Zero App Store listing](https://apps.apple.com/us/app/zero-fasting-food-tracker/id1168348542) | Advertises fasting, food, protein, hydration, habits and prescribed-medication tracking. A public listing cannot establish exact current tab ordering or every interaction. |
| [Cronometer photo and voice logging](https://cronometer.com/features/photo-voice-logging.html) | Advertises both capture methods; supports the conclusion that AI capture alone is not a unique differentiator. This is a product-strategy inference, not a measured market result. |
| [Cronometer recipe importer](https://support.cronometer.com/hc/en-us/articles/4403966087828-Mobile-Recipe-Importer) | Describes ingredient matching, serving review and unresolved-item correction. This is a reference for reviewable input; arbitrary URL recipe fetching is not part of the current proposed scope. |
| [Cronometer cooked recipe weight](https://support.cronometer.com/hc/en-us/articles/4407646573588-Mobile-Set-a-Cooked-Recipe-Weight) | Describes cooked yield/serving behavior; motivates an independently specified batch-recipe workflow. It does not validate any nutritional estimation formula. |
| [Zero data-rights help](https://zerofasting.zendesk.com/hc/en-us/articles/4402526167067-Deleting-Your-Data-Your-Rights-and-How-to-Make-a-Request) | Public help describes a Download My Data capability. An actual supported archive/schema was not inspected; do not advertise Zero-import compatibility until representative authorized files and fixtures pass review. |

Product improvements, prioritization and candidate acceptance criteria are independent proposals. Existing source-evidence files and the 91-ID parity inventory remain historical observations; this audit does not rewrite them to imply new capabilities were observed in Zero.

When a source changes, record the affected requirement/decision/control, exact supporting passage or behavior, publication/update date if available, access date, and the change in implementation or test obligations. Preserve uncertainty when the source does not resolve it. Marketing screenshots establish depicted UI, not an exhaustive live catalog or a scoring formula.

Refresh provider terms, data regions, scopes, retention/training settings, entitlement eligibility, security advisories and App Store rules before the corresponding capability gate. Update shared fixtures and relevant tests with the contract change. A source refresh must not silently reduce the user's full-feature scope.

## Navigation clarification on November 14, 2026

The user selected close alignment with Zero’s navigation, superseding the earlier four-tab product choice. The [navigation evidence](../evidence/P0-06-navigation-alignment/sources.json) distinguishes source-confirmed destinations/routes from the unknown current tab order and Meds insertion. Older help screenshots show retired labels and cannot establish the current layout. D028 and product-and-design.md govern the updated hierarchy. This later routing decision does not retroactively change the historical source-audit review.
