---
doc_id: ENC-STD
title: Encryption Standard
date: 2026-06-15
last_reviewed: 2026-06-15
scope: Kestrel Cloud production platform
---
## §1 Purpose and scope
This document describes how Kestrel Cloud, Inc. manages encryption across the Kestrel Cloud production platform.

The document covers the production platform and the people who operate or support it, including contractors and temporary staff. Where another Kestrel Cloud policy sets a more specific rule, that policy applies.

## §2 Encryption at rest
Key rotation for the production platform is scheduled annually and performed by the Security Lead using the documented runbook. Emergency rotation is performed if a key is suspected of exposure.

Sensitive values such as passwords, API keys, and tokens for the production platform are stored in the secrets manager and are never written into source code, tickets, or chat messages.

The Security team reviews cryptographic configuration in the configuration management database after each material change and records the result. Any deviation from the standard is treated as a security finding and tracked to closure.

Responsibility for keeping this document current sits with the Security Lead. The Security Lead reviews the content every twelve months and after any significant change to the production platform.

## §3 Encryption in transit
TLS 1.2 or higher is required for connections into the production platform. Older protocol versions are disabled at the load balancer and the Security team checks the configuration each quarter.

Data for the production platform is protected in line with the Encryption Standard. Keys are held in the cloud key-management service and are never stored alongside the data they protect.

Certificates for public endpoints are issued by a recognised certificate authority and renewed before expiry. The Security team monitors expiry dates in the configuration management database and raises an alert thirty days before a certificate expires.

Each quarter the Security team checks a sample of records in the configuration management database to confirm the described steps were followed. Gaps are recorded as findings, assigned to an owner, and reported to the Security Steering Committee.

## §4 Key management
The Security Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff can raise a concern about how this document is applied with the Security Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Security team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Staff confirm that they have read and understood this document when they join and again at each annual review. The Security team keeps the confirmation records for three years.

## §5 Review and exceptions
Changes to this document follow the policy change process: the Security Lead drafts the change, the Security team reviews it, and the approved version is announced in the monthly company update.

When a new system or supplier is introduced in the Kestrel Cloud production platform, the Security Lead checks within thirty days whether this document needs to be updated to cover it.

The Security team keeps a short summary of this document for onboarding sessions. The summary points to the full text and does not replace it.

The Security Lead approves exceptions in writing. Each exception records its business reason, the compensating measure in place, and an expiry date no later than twelve months after approval.

Records produced under this document are stored in the configuration management database and retained according to the Data Retention Policy. Access to the records is limited to the Security team and to internal audit on request.
