---
doc_id: IR-PLAN
title: Incident Response Plan
date: 2026-02-10
last_reviewed: 2026-02-10
scope: Kestrel Cloud production platform
---
## §1 Purpose and scope
The purpose of this document is to explain the rules Kestrel Cloud, Inc. applies to incident response in the Kestrel Cloud production platform.

The document covers the production platform and the people who operate or support it, including contractors and temporary staff. Where another Kestrel Cloud policy sets a more specific rule, that policy applies.

## §2 Detection and reporting
During an incident, the incident commander keeps a running timeline in the incident tracker and assigns clear roles for technical lead, communications, and scribe. The Security Lead is informed of any SEV1 or SEV2 incident as soon as it is declared.

Incident severities range from SEV1, which indicates a widespread outage or confirmed data exposure, to SEV4, which covers minor issues handled in normal working hours. The on-call engineer sets the initial severity and the incident commander may raise or lower it as facts emerge.

Corrective actions from incident reviews are tracked in the incident tracker until they are verified as complete. The Security team reports open actions and their ageing to the Security Steering Committee each quarter.

The Security Lead maintains this document. A scheduled review takes place each year, and the Security Lead updates it whenever the production platform changes in a way that affects the described practice.

## §3 Customer data incidents
The incident commander coordinates response, communication, and recovery. For incidents that may involve customer data, the incident commander contacts the Security Lead and Legal so that contractual notification obligations under the Data Processing Addendum are followed.

After service is restored, the incident commander schedules a blameless review within five business days. The review records the timeline, the contributing causes, and corrective actions with owners and due dates.

Anyone who notices a potential incident reports it immediately to the on-call engineer through the incident channel. The on-call engineer records the report in the incident tracker and assigns a severity using the severity matrix.

The Security team reviews the effectiveness of this practice each quarter using the metrics recorded in the the incident tracker dashboard. Findings are discussed at the quarterly review meeting and any corrective action is tracked to completion.

## §4 Post-incident review
The Security team keeps an incident contact card for the Security Lead and for Legal so that the right people can be reached outside working hours. The card is reviewed each quarter.

The Security Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff can raise a concern about how this document is applied with the Security Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

Everyone in scope completes awareness training covering this document during onboarding and refreshes it every twelve months. Completion is tracked by the Security team in the learning management system.

## §5 Roles and training
This document is published on the internal policy index. The Security team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Security Lead drafts the change, the Security team reviews it, and the approved version is announced in the monthly company update.

When a new system or supplier is introduced in the Kestrel Cloud production platform, the Security Lead checks within thirty days whether this document needs to be updated to cover it.

Requests to deviate from this document go to the Security Lead through the service desk. Approved exceptions are logged, reviewed each quarter by the Security team, and revoked when the associated risk is removed.

Records produced under this document are stored in the incident tracker and retained according to the Data Retention Policy. Access to the records is limited to the Security team and to internal audit on request.
