<!-- ryze-readme-header-v7 -->

<p align="center">
  <a href="https://www.get-ryze.ai/?utm_source=github&amp;utm_medium=readme&amp;utm_campaign=ryze-ads-change-log-review&amp;utm_content=readme_logo">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="assets/ryze-wordmark-dark.png">
      <img alt="Ryze AI" src="assets/ryze-wordmark-light.png" width="270">
    </picture>
  </a>
</p>

<h1 align="center">Ryze Ads Change Log Review</h1>

<p align="center">Review ad setting changes and approvals from local CSVs. Find changes that exactly undo a previous edit by a human or an automated system, and see how long the original setting was in effect.</p>

<p align="center"><a href="#workflow-preview">Workflow preview</a> · <a href="#quick-start">Quick start</a> · <a href="#related-ryze-repositories">Related repositories</a> · <a href="#license">License</a></p>

<p align="center">
  <a href="https://www.get-ryze.ai/?utm_source=github&amp;utm_medium=readme&amp;utm_campaign=ryze-ads-change-log-review&amp;utm_content=readme_badge"><img alt="Ryze AI" src="https://img.shields.io/badge/Ryze_AI-FF6B35"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-16a34a"></a>
</p>

## Workflow preview

<p align="center"><img src="assets/features/skill-and-ryze.gif" width="1280" height="640" alt="Ryze Ads Change Log Review workflow comparison"></p>

| Capability | Without [Ryze](https://www.get-ryze.ai/) | With [Ryze](https://www.get-ryze.ai/) |
| --- | :---: | :---: |
| Find reversals in exported changes | ✅ | ✅ |
| Check supplied approval references | ✅ | ✅ |
| Compare exposure intervals with incident and daily metric rows | ✅ | ✅ |
| Read the current campaign budget from a connected account after a reversal | ❌ | ✅ |
| Pull recent campaign delivery data to check activity after the change | ❌ | ✅ |
| Compare connected spend and conversion reports before and after the change | ❌ | ✅ |

The tool flags budget reversals and missing approvals from exported change logs without Ryze. [Connect Ryze](https://help.get-ryze.ai/claude/connect) to save time checking current campaign data alongside the exported log.

## Quick start

Run the command from the repository root with Python 3.11 or later. The sample CSVs contain synthetic data. The command reads the files and prints a JSON report.

~~~sh
python -B review.py examples/actions.csv examples/approvals.csv examples/incidents.csv examples/daily.csv
~~~

| Reversal ID | Exposure | Competing event | Approval for current action |
| --- | ---: | --- | --- |
| alpha:A2 | 3 hours | outage-1 | UNKNOWN |
| alpha:A3 | 2 hours | None recorded | MISMATCH |

Both examples show eight recorded conversions for the UTC day. The report leaves the causal verdict unset. Account beta uses the same action and object IDs as alpha, but it has no reversals. In alpha, action A1 has a matching approval.

## Input and review rules

Use the headers from the sample files. Action, approval, and incident IDs must be unique within each account. Include an offset with every timestamp. Identify each daily row by account, object, and UTC date. If you have no approval, incident, or metric data, supply the corresponding CSV with just its header.

- A reversal requires two consecutive changes to the same field on the same object and account. Different types of actors must make them, and the second change must swap the exact before and after values. Normalize units and value formats before export. Two timestamps that are identical within one stream make the order ambiguous and invalidate the input.
- MATCHED means an approval in the same account covers the same object, field, actor, and values, and was recorded at or before the action. UNKNOWN means the reference is missing or no approval in that account matches the reference. MISMATCH means an approval record exists, but its scope, values, actor, or timing differs. These labels describe only what appears in the supplied files.
- Exposure is the time between the first edit and the reversal. The tool checks incidents at or after the first edit and before the reversal. It shows metrics for each UTC day the interval touches. Those metrics provide context only.
- Exit 0 means no reversal or approval exception was found. Exit 1 flags items for review. Exit 2 means invalid input. The CLI works locally without credentials, account changes, or ad-network access.

The workflow follows the provider's change history view and uses this project's own file format. [Google Ads change history](https://support.google.com/google-ads/answer/19888?hl=en)

~~~sh
python -B review.py --version
python -B -m unittest -q
~~~

## Related [Ryze](https://www.get-ryze.ai/) repositories

- [Ryze AI - Google Ads Claude Skills for Audits, Search Terms, Smart Bidding, Performance Max, and Budget Pacing](https://github.com/Ryze-AI-Adgent/ryze-ai-agent-google-ads-skills): Google Ads Claude skills by [Ryze AI](https://www.get-ryze.ai/) for account audits, search terms, Smart Bidding, and Performance Max.
- [Ryze AI - Conversion Tracking Claude Skills for Google Ads, Meta Ads, and GA4](https://github.com/Ryze-AI-Adgent/ryze-ai-agent-conversion-tracking-skills): Claude skills to audit conversion counts, reconcile order IDs and gate checkout tracking changes from exports.
- [Ryze AI - Google Ads + Meta Ads + GA4 - MCP Server](https://github.com/Ryze-AI-Adgent/ryze-google-ads-meta-ads-ga4-mcp-client-guides): Setup guides, example prompts, and a tool reference for using Google Ads, Meta Ads, and GA4 through the hosted [Ryze AI](https://www.get-ryze.ai/) MCP connector.

## License

[MIT](LICENSE)

See [NOTICE](NOTICE) for attribution.

---

<p align="center"><a href="https://www.get-ryze.ai/">Ryze AI</a> · <a href="https://help.get-ryze.ai/">Help Center</a></p>
