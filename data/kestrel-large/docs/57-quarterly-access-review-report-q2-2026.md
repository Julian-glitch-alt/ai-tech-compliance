---
doc_id: QAR-Q2-2026
title: Quarterly Access Review Report Q2 2026
date: 2026-06-29
last_reviewed: 2026-06-29
scope: Kestrel Cloud production and corporate accounts
---
## §1 Scope
The purpose of this document is to explain the rules Kestrel Cloud, Inc. applies to the Q2 2026 access review in the Kestrel Cloud production and corporate accounts.

The document covers the identity provider and the people who operate or support it, including contractors and temporary staff. Where another Kestrel Cloud policy sets a more specific rule, that policy applies.

## §2 Review method
Access requests for the identity provider include the role required, the business reason, and the expected duration. Requests that do not state a duration are granted for a maximum of twelve months and are re-confirmed at the next review.

The Security team runs user access reviews each quarter. Reviewers confirm that every listed account is still required for the person's role, and access that is no longer needed is removed within five business days of the review.

Joiners receive their initial access after completing onboarding training. Movers have their old permissions removed within five business days of the role change, and leavers are disabled within one business day of their last working day.

The Security Lead maintains this document. A scheduled review takes place each year, and the Security Lead updates it whenever the identity provider changes in a way that affects the described practice.

## §3 Results
Accounts for the identity provider are created only after the hiring manager or team lead raises an access request and the Security Lead approves it. Each account belongs to one named person; shared or generic accounts are not permitted.

Emergency access for the identity provider follows the same approval and review rules as ordinary access. The Security Lead reviews emergency grants within two business days to confirm they were justified and time-limited.

Access to the identity provider follows the principle of least privilege. Roles are assigned from a documented role matrix, and any permission outside that matrix requires written approval from the Security Lead.

Each quarter the Security team checks a sample of records in the access review tracker to confirm the described steps were followed. Gaps are recorded as findings, assigned to an owner, and reported to the Security Steering Committee.

## §4 Remediation actions
Service accounts for the identity provider are documented in the asset register with an owner and a purpose. Their credentials are stored in the secrets manager and are rotated at least annually.

Administrative access to the identity provider is limited to a small group of named engineers. Elevated sessions are logged in the access review tracker and reviewed by the Security Lead each month.

The Security Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Everyone in scope completes awareness training covering this document during onboarding and refreshes it every twelve months. Completion is tracked by the Security team in the learning management system.

## §5 Sign-off
Staff can raise a concern about how this document is applied with the Security Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Security team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Security Lead drafts the change, the Security team reviews it, and the approved version is announced in the monthly company update.

Requests to deviate from this document go to the Security Lead through the service desk. Approved exceptions are logged, reviewed each quarter by the Security team, and revoked when the associated risk is removed.

Records produced under this document are stored in the access review tracker and retained according to the Data Retention Policy. Access to the records is limited to the Security team and to internal audit on request.
