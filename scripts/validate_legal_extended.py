#!/usr/bin/env python3
"""Run the 40 structural checks plus 60 additional Ads+ legal-content checks."""
from html import unescape
from pathlib import Path
import re
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import validate_legal as base


def visible_text(source):
    source = re.sub(r"<style\b[\s\S]*?</style>|<script\b[\s\S]*?</script>", " ", source, flags=re.I)
    source = re.sub(r"<[^>]+>", " ", source)
    source = unescape(source)
    source = (source.replace("’", "'").replace("‘", "'")
                    .replace("“", '"').replace("”", '"')
                    .replace("–", "-").replace("—", "-"))
    return re.sub(r"\s+", " ", source).strip().casefold()


def main():
    # The original validator remains the authoritative first 40 checks.
    base.main()
    pages, _ = base.load()
    text = {key: visible_text(value) for key, value in pages.items()}

    # Each row is one independently reported, named release assertion.
    # Multiple fragments in a row verify one coherent disclosure.
    checks = [
        ("Privacy: operator legal name, legal form and business address", "privacy", [
            "full legal name, legal form and principal geographic business address",
            "have not yet been supplied for publication"]),
        ("Privacy: product brand is not treated as a legal person", "privacy", [
            "the ads+ product name is not, by itself, a legal-entity identity"]),
        ("Privacy: monitored privacy contact is not fabricated", "privacy", [
            "official, monitored privacy contact",
            "have not yet been supplied"]),
        ("Privacy: Grievance Officer appointment status", "privacy", [
            "grievance officer has not yet been formally appointed and verified",
            "name, designation and monitored contact details"]),
        ("Privacy: personal-data inventory is source-qualified", "privacy", [
            "based on the current extension manifest and reviewed api/authentication source",
            "does not claim that every optional feature is enabled in production"]),
        ("Privacy: PAN, Aadhaar, bank and card fields are not falsely claimed", "privacy", [
            "pan, aadhaar number, bank account number or card number as standard account fields"]),
        ("Privacy: UPI information is identified as payment information", "privacy", [
            "upi/payment-address information is collected for payout requests",
            "protected as financial/payment information"]),
        ("Privacy: purpose-specific notice is required", "privacy", [
            "clear, purpose-specific notice",
            "before processing"]),
        ("Privacy: affirmative consent action is required where applicable", "privacy", [
            "take an affirmative action"]),
        ("Privacy: no blanket consent is implied", "privacy", [
            "not blanket consent to unrelated processing"]),
        ("Privacy: production consent and withdrawal controls are not overstated", "privacy", [
            "production consent screen",
            "versioned consent record",
            "working withdrawal control have not been verified"]),
        ("Privacy: extension platform scope is disclosed", "privacy", [
            "restricted by its current manifest to chatgpt, claude and gemini host pages"]),
        ("Privacy: broad permissions are not claimed", "privacy", [
            "does not request broad all-sites access",
            "browsing history permission",
            "tabs permission"]),
        ("Privacy: Claude DOM text handling is described as local", "privacy", [
            "reads the latest user-message element's text locally in the browser"]),
        ("Privacy: reviewed API payload excludes prompt and answer text", "privacy", [
            "request payloads do not contain prompt text or ai response text"]),
        ("Privacy: screenshots, clipboard and composer content are covered", "privacy", [
            "screenshots, clipboard contents or composer contents"]),
        ("Privacy: source review is not represented as a live network audit", "privacy", [
            "not a completed live network/security audit",
            "actual network traffic"]),
        ("Privacy: conversation text is not used for ad targeting", "privacy", [
            "does not use it for ad targeting"]),
        ("Privacy: provider activation and subprocessors require verification", "privacy", [
            "actual production activation, data access and sub-processor locations must be checked"]),
        ("Privacy: named infrastructure and service integrations are disclosed", "privacy", [
            "neon", "render", "google", "firebase", "msg91", "upstash"]),
        ("Privacy: SMTP provider uncertainty is explicit", "privacy", [
            "actual provider is determined by deployment environment variables",
            "has not been identified from source"]),
        ("Privacy: advertiser payment provider is not invented", "privacy", [
            "no advertiser payment gateway or automated refund provider was verified"]),
        ("Privacy: known database region is qualified as last-known", "privacy", [
            "last known production database host recorded for ads+ is in the aws us-east-2 region in the united states",
            "must be reconfirmed"]),
        ("Privacy: other international processing locations are not guessed", "privacy", [
            "exact processing country for render, google/firebase, msg91, upstash or smtp",
            "onward transfers must be verified"]),
        ("Privacy: token and serve expiry periods are identified", "privacy", [
            "30-day device-token expiry",
            "24-hour serve expiry"]),
        ("Privacy: expiry is not misrepresented as database deletion", "privacy", [
            "do not themselves delete the associated database rows"]),
        ("Privacy: no complete retention schedule is falsely claimed", "privacy", [
            "no complete production retention/deletion schedule",
            "no retention period is stated for those records"]),
        ("Privacy: account-erasure workflow and request channel remain gated", "privacy", [
            "working account-erasure workflow",
            "official monitored request channel have not yet been verified"]),
        ("Privacy: SHA-256 safeguard is identified as source-reviewed", "privacy", [
            "server-side sha-256 hashing"]),
        ("Privacy: age-verification implementation is not overstated", "privacy", [
            "services are intended for adults aged 18 or older",
            "does not establish a working age-verification control"]),
        ("Terms: contracting legal party remains explicitly unidentified", "terms", [
            "the contracting party has not yet been identified for publication",
            "full legal name, legal form and principal business address"]),
        ("Terms: all relevant Ads+ services are within the stated scope", "terms", [
            "website, browser extension, user/rewards application and advertiser campaign tools"]),
        ("Terms: acceptance follows presentation of final Terms", "terms", [
            "after the final terms are presented"]),
        ("Terms: pre-ticked boxes and passive browsing are not consent", "terms", [
            "pre-ticked box or continued browsing alone will not be treated as purchase consent"]),
        ("Terms: adult eligibility is explicit", "terms", [
            "intended only for people aged 18 or older",
            "do not create or use an account for a person under 18"]),
        ("Terms: age-assurance gate is a launch requirement", "terms", [
            "must implement and test an age-assurance gate before opening public account registration"]),
        ("Terms: official customer-care contact is not fabricated", "terms", [
            "official customer-care contact has not yet been confirmed"]),
        ("Terms: supported AI platforms are named", "terms", [
            "chatgpt, claude and gemini"]),
        ("Terms: disabling extension stops new placement and tracking", "terms", [
            "disabling it stops new ad placement and event tracking by the extension"]),
        ("Terms: third-party AI terms remain separate", "terms", [
            "third-party ai services are independent and their terms apply separately"]),
        ("Terms: advertiser accuracy and rights obligations are stated", "terms", [
            "advertisers must submit accurate contact and campaign information",
            "have rights to all submitted ad materials"]),
        ("Terms: CPC billing mismatch is disclosed", "terms", [
            "a separate cpc charge was not found in the reviewed code"]),
        ("Terms: CPC is blocked until click billing is implemented", "terms", [
            "must not offer or activate cpc campaigns until click-based billing is implemented and tested"]),
        ("Terms: CPM is blocked until rate and checkout are aligned", "terms", [
            "must not sell cpm campaigns until the rate unit"]),
        ("Terms: sponsored placements have a visible advertising label", "terms", [
            'must be visibly identified as "sponsored"']),
        ("Terms: sponsored placements are separate from AI answers", "terms", [
            "separate from ai-generated answers"]),
        ("Terms: third-party platform endorsement is not implied", "terms", [
            "not an endorsement by the ai platform",
            "not owned, operated, sponsored or endorsed"]),
        ("Terms: 65 percent share is not described as total campaign budget", "terms", [
            "allocates 65% of the stored per-impression rate",
            "not 65% of an advertiser's entire campaign budget"]),
        ("Terms: paise rounding reconciliation is stated", "terms", [
            "rounded down to the nearest whole paise",
            "two shares reconcile to the recorded rate"]),
        ("Terms: verified impression threshold is disclosed", "terms", [
            "at least 5,000 milliseconds",
            "serve/device association"]),
        ("Terms: client-reported dwell is not equated with human attention", "terms", [
            "dwell value is client-reported",
            "do not certify human attention"]),
        ("Terms: pending reward is subject to review and approval", "terms", [
            "pending rewards remain subject to review/approval"]),
        ("Terms: 30-day hold is not an automatic payout promise", "terms", [
            "not a promise that every pending reward automatically becomes payable at that time"]),
        ("Terms: reward statuses are named consistently", "terms", [
            "pending, credited, rejected or voided status"]),
        ("Terms: publisher minimum payout threshold is disclosed", "terms", [
            "minimum publisher payout request of ₹20"]),
        ("Terms: manual payout and missing SLA are disclosed", "terms", [
            "manual/admin processing",
            "exact payout processing sla",
            "have not been established"]),
        ("Terms: TDS is not falsely promised at a fixed rate", "terms", [
            "no specific tds rate or deduction is stated"]),
        ("Terms: advertiser payment/refund capability is not invented", "terms", [
            "did not establish a live advertiser payment gateway, wallet top-up, automated refund route or final refund timetable"]),
        ("Terms: collection is blocked until checkout disclosures exist", "terms", [
            "must not collect advertiser payments until the checkout displays",
            "refund eligibility",
            "expected processing period"]),
        ("Terms: advertiser-material licence is narrow", "terms", [
            "limited, non-exclusive licence",
            "only as needed to review, deliver, secure and support"]),
        ("Terms: account deletion is not falsely represented as self-service", "terms", [
            "self-service account-deletion route was not verified",
            "processor propagation"]),
        ("Terms: service availability and earnings are not guaranteed", "terms", [
            "does not guarantee uninterrupted operation",
            "earnings or a particular business result"]),
        ("Terms: 2027 E-Commerce obligations are dated and conditional", "terms", [
            "1 january 2027",
            "if ads+ is an e-commerce entity"]),
        ("Terms: 2027 consumer-disclosure safeguards are covered", "terms", [
            "national consumer helpline convergence process",
            "lowest price during the 30 days before the announcement",
            "same font size",
            "dark patterns guidelines, 2023",
            "annual self-audit",
            "copy of consumer complaints as recorded"]),
    ]

    if len(checks) != 60:
        print("CONFIGURATION ERROR: expected exactly 60 supplemental checks, found %d" % len(checks))
        sys.exit(2)

    failed = []
    for index, (label, page, fragments) in enumerate(checks, 41):
        missing = [fragment for fragment in fragments if fragment.casefold() not in text[page]]
        if missing:
            failed.append((index, label, missing))
            print("FAIL %03d/100 %s: missing %s" % (index, label, "; ".join(missing)))
        else:
            print("PASS %03d/100 %s" % (index, label))

    if failed:
        print("FAILED: %d of 60 supplemental checks; total suite did not pass" % len(failed))
        sys.exit(1)
    print("SUCCESS: 60/60 supplemental checks passed")
    print("SUCCESS: 100/100 total automated release checks passed")


if __name__ == "__main__":
    main()
