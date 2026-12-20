---
doc_id: PT-2026
title: Penetration Test Scope Note 2026
date: 2026-08-22
last_reviewed: 2026-08-22
scope: Kestrel Cloud production environment
---
## §1 Purpose
This document describes how Kestrel Cloud, Inc. manages the 2026 penetration test scope across the Kestrel Cloud production environment.

It applies to all employees, contractors, and third parties who work with the production environment on behalf of Kestrel Cloud, and it should be read together with the related policies listed in the Security team policy index.

## §2 Scope
During an incident, the incident commander keeps a running timeline in the security testing register and assigns clear roles for technical lead, communications, and scribe. The Security Lead is informed of any SEV1 or SEV2 incident as soon as it is declared.

Incident severities range from SEV1, which indicates a widespread outage or confirmed data exposure, to SEV4, which covers minor issues handled in normal working hours. The on-call engineer sets the initial severity and the incident commander may raise or lower it as facts emerge.

Corrective actions from incident reviews are tracked in the security testing register until they are verified as complete. The Security team reports open actions and their ageing to the Security Steering Committee each quarter.

The Security Lead owns this document and reviews it at least once every twelve months, or sooner when a material change is made to the production environment.

## §3 Out of scope
The Security team keeps an incident contact card for the Security Lead and for Legal so that the right people can be reached outside working hours. The card is reviewed each quarter.

After service is restored, the incident commander schedules a blameless review within five business days. The review records the timeline, the contributing causes, and corrective actions with owners and due dates.

The incident commander coordinates response, communication, and recovery. For incidents that may involve customer data, the incident commander contacts the Security Lead and Legal so that contractual notification obligations under the Data Processing Addendum are followed.

Each quarter the Security team checks a sample of records in the security testing register to confirm the described steps were followed. Gaps are recorded as findings, assigned to an owner, and reported to the Security Steering Committee.

## §4 Testing window
Anyone who notices a potential incident reports it immediately to the on-call engineer through the incident channel. The on-call engineer records the report in the security testing register and assigns a severity using the severity matrix.

The Security Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff can raise a concern about how this document is applied with the Security Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

Staff confirm that they have read and understood this document when they join and again at each annual review. The Security team keeps the confirmation records for three years.

## §5 Reporting and remediation
This document is published on the internal policy index. The Security team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Security Lead drafts the change, the Security team reviews it, and the approved version is announced in the monthly company update.

When a new system or supplier is introduced in the Kestrel Cloud production environment, the Security Lead checks within thirty days whether this document needs to be updated to cover it.

Requests to deviate from this document go to the Security Lead through the service desk. Approved exceptions are logged, reviewed each quarter by the Security team, and revoked when the associated risk is removed.

Supporting evidence is kept in the security testing register for three years unless the Data Retention Policy requires a longer period. Access is granted on a need-to-know basis and reviewed during the quarterly access review.
