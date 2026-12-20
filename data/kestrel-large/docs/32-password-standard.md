---
doc_id: PWD-STD
title: Password Standard
date: 2026-05-02
last_reviewed: 2026-05-02
scope: Kestrel Cloud corporate and production accounts
---
## §1 Purpose and scope
The purpose of this document is to explain the rules Kestrel Cloud, Inc. applies to passwords and sign-in in the Kestrel Cloud corporate and production accounts.

All staff and contractors who access the identity provider are in scope. Exceptions must be requested in writing from the Security Lead and are recorded in the exception register maintained by the Security team.

## §2 Password requirements
Key rotation for the identity provider is scheduled annually and performed by the Security Lead using the documented runbook. Emergency rotation is performed if a key is suspected of exposure.

Sensitive values such as passwords, API keys, and tokens for the identity provider are stored in the secrets manager and are never written into source code, tickets, or chat messages.

The Security team reviews cryptographic configuration in the identity provider after each material change and records the result. Any deviation from the standard is treated as a security finding and tracked to closure.

The Security Lead maintains this document. A scheduled review takes place each year, and the Security Lead updates it whenever the identity provider changes in a way that affects the described practice.

## §3 Multi-factor authentication
Certificates for public endpoints are issued by a recognised certificate authority and renewed before expiry. The Security team monitors expiry dates in the identity provider and raises an alert thirty days before a certificate expires.

TLS 1.2 or higher is required for connections into the identity provider. Older protocol versions are disabled at the load balancer and the Security team checks the configuration each quarter.

Data for the identity provider is protected in line with the Encryption Standard. Keys are held in the cloud key-management service and are never stored alongside the data they protect.

The Security team reviews the effectiveness of this practice each quarter using the metrics recorded in the the identity provider dashboard. Findings are discussed at the quarterly review meeting and any corrective action is tracked to completion.

## §4 Shared accounts
The Security Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff can raise a concern about how this document is applied with the Security Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Security team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Staff confirm that they have read and understood this document when they join and again at each annual review. The Security team keeps the confirmation records for three years.

## §5 Service accounts
Changes to this document follow the policy change process: the Security Lead drafts the change, the Security team reviews it, and the approved version is announced in the monthly company update.

When a new system or supplier is introduced in the Kestrel Cloud corporate and production accounts, the Security Lead checks within thirty days whether this document needs to be updated to cover it.

The Security team keeps a short summary of this document for onboarding sessions. The summary points to the full text and does not replace it.

The Security Lead approves exceptions in writing. Each exception records its business reason, the compensating measure in place, and an expiry date no later than twelve months after approval.

Records produced under this document are stored in the identity provider and retained according to the Data Retention Policy. Access to the records is limited to the Security team and to internal audit on request.
