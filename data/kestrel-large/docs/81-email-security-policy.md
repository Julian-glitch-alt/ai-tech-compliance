---
doc_id: EMAIL-SEC
title: Email Security Policy
date: 2026-06-01
last_reviewed: 2026-06-01
scope: Kestrel Cloud email systems
---
## §1 Purpose and scope
This document describes how Kestrel Cloud, Inc. manages email security across the Kestrel Cloud email systems.

It applies to all employees, contractors, and third parties who work with the email systems on behalf of Kestrel Cloud, and it should be read together with the related policies listed in the IT team policy index.

## §2 Approved email services
Every change to the email systems has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

Configuration for the email systems is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

Changes to the email systems are tracked in the email gateway console from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

The IT Manager maintains this document. A scheduled review takes place each year, and the IT Manager updates it whenever the email systems changes in a way that affects the described practice.

## §3 Phishing and suspicious messages
Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the IT Manager or a delegate before deployment.

Emergency changes may be deployed to restore service, but must be documented in the email gateway console within one business day and reviewed by the IT team at its next weekly meeting.

The IT team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the IT Manager before deployment.

Metrics for this process are collected in the email gateway console and reviewed monthly by the IT Manager. Trends that indicate drift from the documented practice are escalated to the IT team lead for follow-up.

## §4 Attachments and links
After deployment, the change owner confirms that monitoring in the email gateway console shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

The IT Manager answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Everyone in scope completes awareness training covering this document during onboarding and refreshes it every twelve months. Completion is tracked by the IT team in the learning management system.

## §5 Reporting
Staff can raise a concern about how this document is applied with the IT Manager or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The IT team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the IT Manager drafts the change, the IT team reviews it, and the approved version is announced in the monthly company update.

The IT Manager approves exceptions in writing. Each exception records its business reason, the compensating measure in place, and an expiry date no later than twelve months after approval.

Supporting evidence is kept in the email gateway console for three years unless the Data Retention Policy requires a longer period. Access is granted on a need-to-know basis and reviewed during the quarterly access review.
