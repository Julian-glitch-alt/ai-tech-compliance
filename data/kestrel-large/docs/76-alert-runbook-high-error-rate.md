---
doc_id: RB-ALERT-ERR
title: Alert Runbook: High Error Rate
date: 2026-04-14
last_reviewed: 2026-04-14
scope: Kestrel Cloud production services
---
## §1 Purpose and scope
After completing the steps, verify service health in the paging tool, confirm error rates and latency have returned to normal, and add a short summary to the ticket. If any step fails, stop and escalate to the Platform Engineering Lead.

All staff and contractors who access the production services are in scope. Exceptions must be requested in writing from the Platform Engineering Lead and are recorded in the exception register maintained by the Platform Engineering team.

## §2 Confirming the alert
Before starting, confirm you are connected to the production bastion with an approved role and that the change ticket in the paging tool is approved. Check the status dashboard for any open incident that may affect the procedure.

Use the shared operations channel for coordination during the procedure so that responders and the Platform Engineering Lead see the same timeline. Do not improvise steps outside this runbook without agreement from the Platform Engineering Lead.

After completing the steps, verify service health in the paging tool, confirm error rates and latency have returned to normal, and add a short summary to the ticket. If any step fails, stop and escalate to the Platform Engineering Lead.

The Platform Engineering Lead maintains this document. A scheduled review takes place each year, and the Platform Engineering Lead updates it whenever the production services changes in a way that affects the described practice.

## §3 Immediate checks
The commands and console links referenced in this runbook are kept in the internal operations wiki. The Platform Engineering team checks that the links still resolve during the quarterly runbook review.

This runbook is written for engineers in the Platform Engineering team who have completed production access training. New team members shadow an experienced engineer through the procedure once before running it alone.

This runbook explains how to operate the production services during normal maintenance and when a fault is suspected. Follow the steps in order and record each action in the change or incident ticket.

## §4 Mitigation
The Platform Engineering team tests this runbook each quarter during a game day. Out-of-date steps are corrected after the exercise and the revision date on this document is updated.

The Platform Engineering Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff can raise a concern about how this document is applied with the Platform Engineering Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

## §5 Escalation and follow-up
This document is published on the internal policy index. The Platform Engineering team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Platform Engineering Lead drafts the change, the Platform Engineering team reviews it, and the approved version is announced in the monthly company update.

When a new system or supplier is introduced in the Kestrel Cloud production services, the Platform Engineering Lead checks within thirty days whether this document needs to be updated to cover it.

Use the shared operations channel for coordination during the procedure so that responders and the Platform Engineering Lead see the same timeline. Do not improvise steps outside this runbook without agreement from the Platform Engineering Lead.
