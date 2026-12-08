# Ads+ Legal Center

Public pages:

- Privacy Policy: https://policy.adsplusprof.me/privacy.html
- Terms & Conditions: https://policy.adsplusprof.me/terms.html

**Publication status — 8 December 2026:** Both pages are publicly reachable and now use clean, versioned public-facing titles and content. They are informational pages, not yet the operative privacy notice or completed binding Terms. The contracting operator's verified legal identity, authority and business address, official monitored privacy/customer-care contact and formally appointed Grievance Officer have not yet been supplied. The pages state this openly rather than inventing a person, company, email or address.

Search indexing remains disabled with `noindex,nofollow` until the legal operator and contact disclosures are completed and production controls are verified. Public URL access and search-engine indexing are separate.

## Release audit

- `scripts/validate_legal.py` runs exactly 40 release checks.
- The checks cover HTML structure, metadata, canonical/social cards, accessible navigation, responsive layout, asset/link validity, removal of staging/placeholder text, personal privacy, code-grounded data disclosures, Indian legal dates, Ads+ campaign billing, rewards, payouts and conditional 2027 E-Commerce requirements.
- GitHub Actions must pass all 40 checks before the Pages artifact can be deployed.
- The workflow publishes the two HTML pages, the official logo asset and `policy.adsplusprof.me` CNAME.

## Outstanding release conditions

1. Verify the contracting party's full legal name, legal form, authority and principal geographic business address.
2. Appoint the appropriate Grievance Officer and publish a monitored privacy/customer-care contact and required business details.
3. Verify the production vendor/sub-processor list, data locations, cookie/session settings, security controls and processor terms.
4. Approve and implement the retention and account-deletion schedule, privacy-request process, consent/withdrawal controls and 18+ age-assurance gate.
5. Reconcile campaign pricing with the actual charge event. The reviewed API currently reserves campaign spend on verified impressions; clicks are tracked separately and CPC charging was not found.
6. Do not activate paid CPM/CPC campaigns or collect advertiser payments until the pricing logic, checkout, payment gateway, taxes, refund rules and processing times are implemented and tested.
7. Confirm the legal classification of Ads+ under the Consumer Protection (E-Commerce) Rules, including the amendments effective 1 January 2027 if applicable.
8. Obtain review by an India-qualified privacy/technology lawyer. Re-check the DPDP framework before the principal provisions scheduled for 13 May 2027 take effect.

The current Pages deployment verifies static publication only. It is not a legal-compliance certification, production security audit, or proof that the operational controls listed above are implemented.
