---
doc_id: MOBILE
title: Mobile Device Standard
date: 2026-05-24
last_reviewed: 2026-05-24
scope: Kestrel Cloud mobile devices
---
## §1 Purpose and scope
Kestrel Cloud, Inc. maintains this document to define responsibilities and working practice for mobile device use within the Kestrel Cloud mobile devices.

It applies to all employees, contractors, and third parties who work with the mobile devices on behalf of Kestrel Cloud, and it should be read together with the related policies listed in the IT team policy index.

## §2 Approved use
Emergency changes may be deployed to restore service, but must be documented in the device management platform within one business day and reviewed by the IT team at its next weekly meeting.

Changes to the mobile devices are tracked in the device management platform from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

Configuration for the mobile devices is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

Responsibility for keeping this document current sits with the IT Manager. The IT Manager reviews the content every twelve months and after any significant change to the mobile devices.

## §3 Screen lock and encryption
Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

After deployment, the change owner confirms that monitoring in the device management platform shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

The IT team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the IT Manager before deployment.

Metrics for this process are collected in the device management platform and reviewed monthly by the IT Manager. Trends that indicate drift from the documented practice are escalated to the IT team lead for follow-up.

## §4 Applications
Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the IT Manager or a delegate before deployment.

Every change to the mobile devices has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

The IT Manager answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff confirm that they have read and understood this document when they join and again at each annual review. The IT team keeps the confirmation records for three years.

## §5 Lost or stolen devices
Staff can raise a concern about how this document is applied with the IT Manager or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The IT team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the IT Manager drafts the change, the IT team reviews it, and the approved version is announced in the monthly company update.

Requests to deviate from this document go to the IT Manager through the service desk. Approved exceptions are logged, reviewed each quarter by the IT team, and revoked when the associated risk is removed.

Records produced under this document are stored in the device management platform and retained according to the Data Retention Policy. Access to the records is limited to the IT team and to internal audit on request.
