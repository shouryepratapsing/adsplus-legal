# Ads+ Legal Center

This repository contains the Ads+ Privacy Policy and Terms & Conditions pages.

- Privacy Policy: https://policy.adsplusprof.me/privacy.html
- Terms & Conditions: https://policy.adsplusprof.me/terms.html

**Current status (8 December 2026):** Both pages are pre-launch technical drafts, intentionally marked `noindex,nofollow`. They are not final legal notices or binding terms. Do not enable public registration, live campaign delivery or advertiser payments until the contracting operator and its authority, official contact details, Grievance Officer, production data flows and vendor locations, retention/deletion schedule, consent/withdrawal, age assurance, campaign billing and refunds, payout process and Indian legal review are complete.

The drafts do not publish the founder's personal age or date of birth. The legal contracting operator's identity and required business contact details are separate disclosures that must be decided and verified before launch; no unverified individual is named as Grievance Officer.

## Audit and deployment

- `scripts/validate_legal.py` runs ten independent static QA passes covering HTML structure, metadata, accessibility, responsive layout, links/assets, personal-data privacy, source-based disclosures, Indian legal dates, Ads+ billing/rewards and launch gates.
- GitHub Actions runs the ten-pass QA before publishing the Pages artifact.
- The workflow publishes both HTML pages, the logo asset and `policy.adsplusprof.me` CNAME to GitHub Pages.

## Known launch blockers

1. Confirm the contracting legal operator, legal form, authority and principal business address.
2. Confirm an official monitored privacy/support email, customer-care details and formally appointed Grievance Officer; publish the details required for the service's legal classification.
3. Verify production data flows, processor contracts, processing regions, cookies, security configuration, backups and incident procedures.
4. Implement and test an approved retention/deletion schedule, consent/withdrawal and privacy-request workflows, and age assurance.
5. Reconcile campaign pricing labels with real billable events. Current reviewed billing reserves the stored rate on verified impressions; clicks are tracked separately, and separate CPC billing was not verified.
6. Finalise advertiser checkout, taxes, refunds, reward approvals, payout timing and dispute process.
7. Assess the Consumer Protection (E-Commerce) Rules and the 2026 amendments scheduled to take effect on 1 January 2027, along with applicable IT/SPDI and CERT-In obligations.
8. Obtain review by an India-qualified privacy/technology lawyer and re-review the DPDP framework before the main provisions scheduled for 13 May 2027.
9. Remove no-index and the draft warning only after all launch blockers have been closed and verified.

A successful GitHub Pages deployment confirms only that the static files were published; it does not certify legal compliance, production data controls or custom-domain reachability.
