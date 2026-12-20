---
doc_id: INC-SUM-2026
title: Security Incident Summary 2026
date: 2026-11-15
last_reviewed: 2026-11-15
scope: Kestrel Cloud production and corporate systems
---
## §1 Overview
This policy sets out how Kestrel Cloud, Inc. handles incidents handled in 2026 for the Kestrel Cloud production and corporate systems.

All staff and contractors who access the production platform are in scope. Exceptions must be requested in writing from the Security Lead and are recorded in the exception register maintained by the Security team.

## §2 Incidents by category
The Security team keeps an incident contact card for the Security Lead and for Legal so that the right people can be reached outside working hours. The card is reviewed each quarter.

The incident commander coordinates response, communication, and recovery. For incidents that may involve customer data, the incident commander contacts the Security Lead and Legal so that contractual notification obligations under the Data Processing Addendum are followed.

Anyone who notices a potential incident reports it immediately to the on-call engineer through the incident channel. The on-call engineer records the report in the incident tracker and assigns a severity using the severity matrix.

Responsibility for keeping this document current sits with the Security Lead. The Security Lead reviews the content every twelve months and after any significant change to the production platform.

## §3 Lessons learned
After service is restored, the incident commander schedules a blameless review within five business days. The review records the timeline, the contributing causes, and corrective actions with owners and due dates.

Incident severities range from SEV1, which indicates a widespread outage or confirmed data exposure, to SEV4, which covers minor issues handled in normal working hours. The on-call engineer sets the initial severity and the incident commander may raise or lower it as facts emerge.

Corrective actions from incident reviews are tracked in the incident tracker until they are verified as complete. The Security team reports open actions and their ageing to the Security Steering Committee each quarter.

Metrics for this process are collected in the incident tracker and reviewed monthly by the Security Lead. Trends that indicate drift from the documented practice are escalated to the Security team lead for follow-up.

## §4 Corrective actions
During an incident, the incident commander keeps a running timeline in the incident tracker and assigns clear roles for technical lead, communications, and scribe. The Security Lead is informed of any SEV1 or SEV2 incident as soon as it is declared.

The Security Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff can raise a concern about how this document is applied with the Security Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

Staff confirm that they have read and understood this document when they join and again at each annual review. The Security team keeps the confirmation records for three years.

## §5 Confidentiality
This document is published on the internal policy index. The Security team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Security Lead drafts the change, the Security team reviews it, and the approved version is announced in the monthly company update.

When a new system or supplier is introduced in the Kestrel Cloud production and corporate systems, the Security Lead checks within thirty days whether this document needs to be updated to cover it.

Requests to deviate from this document go to the Security Lead through the service desk. Approved exceptions are logged, reviewed each quarter by the Security team, and revoked when the associated risk is removed.

Supporting evidence is kept in the incident tracker for three years unless the Data Retention Policy requires a longer period. Access is granted on a need-to-know basis and reviewed during the quarterly access review.
