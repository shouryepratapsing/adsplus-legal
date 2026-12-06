# Ads+ Legal Documents

This repository contains the draft legal pages for Ads+.

- [Privacy Policy](https://legal.adsplusprof.me/privacy.html)
- [Terms & Conditions](https://legal.adsplusprof.me/terms.html)

**Status:** Drafts for technical, operational and Indian legal review. They are not approved for publication and must not be treated as final legal advice.

## Deployment

GitHub Actions publishes the two HTML files to GitHub Pages. The Pages artifact includes a `CNAME` file for `legal.adsplusprof.me`.

Before public launch:
1. Verify every data flow, provider, retention period, payment workflow and product claim against production.
2. Resolve all bracketed placeholders and obtain qualified Indian legal review.
3. Confirm GitHub Pages is configured to use **GitHub Actions**.
4. Configure the `legal` DNS record at the domain registrar to point to GitHub Pages and verify HTTPS.
