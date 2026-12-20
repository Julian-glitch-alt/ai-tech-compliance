---
doc_id: RB-RELEASE
title: Release and Deployment Runbook
date: 2026-09-02
last_reviewed: 2026-09-02
scope: Kestrel Cloud application services
---
## §1 Purpose and scope
This runbook explains how to operate the application services during normal maintenance and when a fault is suspected. Follow the steps in order and record each action in the change or incident ticket.

All staff and contractors who access the application services are in scope. Exceptions must be requested in writing from the Engineering Manager and are recorded in the exception register maintained by the Engineering team.

## §2 Release preparation
The Engineering team tests this runbook each quarter during a game day. Out-of-date steps are corrected after the exercise and the revision date on this document is updated.

This runbook explains how to operate the application services during normal maintenance and when a fault is suspected. Follow the steps in order and record each action in the change or incident ticket.

This runbook is written for engineers in the Engineering team who have completed production access training. New team members shadow an experienced engineer through the procedure once before running it alone.

Responsibility for keeping this document current sits with the Engineering Manager. The Engineering Manager reviews the content every twelve months and after any significant change to the application services.

## §3 Deployment steps
Use the shared operations channel for coordination during the procedure so that responders and the Engineering Manager see the same timeline. Do not improvise steps outside this runbook without agreement from the Engineering Manager.

After completing the steps, verify service health in the deployment pipeline, confirm error rates and latency have returned to normal, and add a short summary to the ticket. If any step fails, stop and escalate to the Engineering Manager.

Before starting, confirm you are connected to the production bastion with an approved role and that the change ticket in the deployment pipeline is approved. Check the status dashboard for any open incident that may affect the procedure.

## §4 Verification
The commands and console links referenced in this runbook are kept in the internal operations wiki. The Engineering team checks that the links still resolve during the quarterly runbook review.

The Engineering Manager answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff can raise a concern about how this document is applied with the Engineering Manager or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

## §5 Rollback
This document is published on the internal policy index. The Engineering team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Engineering Manager drafts the change, the Engineering team reviews it, and the approved version is announced in the monthly company update.

When a new system or supplier is introduced in the Kestrel Cloud application services, the Engineering Manager checks within thirty days whether this document needs to be updated to cover it.

Use the shared operations channel for coordination during the procedure so that responders and the Engineering Manager see the same timeline. Do not improvise steps outside this runbook without agreement from the Engineering Manager.
