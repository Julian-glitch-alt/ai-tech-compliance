---
doc_id: ASSET-POL
title: Asset Management Policy
date: 2026-04-18
last_reviewed: 2026-04-18
scope: Kestrel Cloud IT and information assets
---
## §1 Purpose and scope
Kestrel Cloud, Inc. maintains this document to define responsibilities and working practice for asset management within the Kestrel Cloud IT and information assets.

It applies to all employees, contractors, and third parties who work with the asset estate on behalf of Kestrel Cloud, and it should be read together with the related policies listed in the IT team policy index.

## §2 Asset inventory
Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.

Emergency changes may be deployed to restore service, but must be documented in the asset register within one business day and reviewed by the IT team at its next weekly meeting.

Changes to the asset estate are tracked in the asset register from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.

Responsibility for keeping this document current sits with the IT Manager. The IT Manager reviews the content every twelve months and after any significant change to the asset estate.

## §3 Asset ownership
The IT team publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the IT Manager before deployment.

Configuration for the asset estate is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.

After deployment, the change owner confirms that monitoring in the asset register shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.

Each quarter the IT team checks a sample of records in the asset register to confirm the described steps were followed. Gaps are recorded as findings, assigned to an owner, and reported to the Security Steering Committee.

## §4 Acceptable use and return
Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the IT Manager or a delegate before deployment.

Every change to the asset estate has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.

The IT Manager answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff confirm that they have read and understood this document when they join and again at each annual review. The IT team keeps the confirmation records for three years.

## §5 Verification
Staff can raise a concern about how this document is applied with the IT Manager or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

This document is published on the internal policy index. The IT team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the IT Manager drafts the change, the IT team reviews it, and the approved version is announced in the monthly company update.

Any exception to this document must be requested in writing, approved by the IT Manager, and reviewed at the next quarterly IT team meeting. Exceptions are time-limited and are closed when the underlying reason no longer applies.

Supporting evidence is kept in the asset register for three years unless the Data Retention Policy requires a longer period. Access is granted on a need-to-know basis and reviewed during the quarterly access review.
