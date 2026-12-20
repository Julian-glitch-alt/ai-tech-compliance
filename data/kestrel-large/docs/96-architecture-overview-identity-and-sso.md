---
doc_id: ARCH-SSO
title: Architecture Overview: Identity and Single Sign-On
date: 2026-10-20
last_reviewed: 2026-10-20
scope: Kestrel Cloud identity services
---
## §1 Overview
Kestrel Cloud, Inc. maintains this document to define responsibilities and working practice for identity and single sign-on within the Kestrel Cloud identity services.

All staff and contractors who access the identity services are in scope. Exceptions must be requested in writing from the Platform Engineering Lead and are recorded in the exception register maintained by the Platform Engineering team.

## §2 Identity provider
Changes to the identity services are tracked in the architecture repository from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

Configuration for the identity services is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

The Platform Engineering Lead maintains this document. A scheduled review takes place each year, and the Platform Engineering Lead updates it whenever the identity services changes in a way that affects the described practice.

## §3 Session management
Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the Platform Engineering Lead or a delegate before deployment.

Every change to the identity services has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

After deployment, the change owner confirms that monitoring in the architecture repository shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

Each quarter the Platform Engineering team checks a sample of records in the architecture repository to confirm the described steps were followed. Gaps are recorded as findings, assigned to an owner, and reported to the Security Steering Committee.

## §4 Directory sync
Emergency changes may be deployed to restore service, but must be documented in the architecture repository within one business day and reviewed by the Platform Engineering team at its next weekly meeting.

The Platform Engineering team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the Platform Engineering Lead before deployment.

The Platform Engineering Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff confirm that they have read and understood this document when they join and again at each annual review. The Platform Engineering team keeps the confirmation records for three years.

## §5 Operational ownership
Staff can raise a concern about how this document is applied with the Platform Engineering Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The Platform Engineering team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Platform Engineering Lead drafts the change, the Platform Engineering team reviews it, and the approved version is announced in the monthly company update.

Requests to deviate from this document go to the Platform Engineering Lead through the service desk. Approved exceptions are logged, reviewed each quarter by the Platform Engineering team, and revoked when the associated risk is removed.

Supporting evidence is kept in the architecture repository for three years unless the Data Retention Policy requires a longer period. Access is granted on a need-to-know basis and reviewed during the quarterly access review.
