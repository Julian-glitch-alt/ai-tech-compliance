---
doc_id: RB-FIREWALL
title: Firewall Management Runbook
date: 2026-06-24
last_reviewed: 2026-06-24
scope: Kestrel Cloud production network
---
## §1 Purpose and scope
This runbook explains how to operate the production network during normal maintenance and when a fault is suspected. Follow the steps in order and record each action in the change or incident ticket.

It applies to all employees, contractors, and third parties who work with the production network on behalf of Kestrel Cloud, and it should be read together with the related policies listed in the Platform Engineering team policy index.

## §2 Requesting a rule change
The commands and console links referenced in this runbook are kept in the internal operations wiki. The Platform Engineering team checks that the links still resolve during the quarterly runbook review.

This runbook explains how to operate the production network during normal maintenance and when a fault is suspected. Follow the steps in order and record each action in the change or incident ticket.

After completing the steps, verify service health in the change tracker, confirm error rates and latency have returned to normal, and add a short summary to the ticket. If any step fails, stop and escalate to the Platform Engineering Lead.

Responsibility for keeping this document current sits with the Platform Engineering Lead. The Platform Engineering Lead reviews the content every twelve months and after any significant change to the production network.

## §3 Implementing a change
Before starting, confirm you are connected to the production bastion with an approved role and that the change ticket in the change tracker is approved. Check the status dashboard for any open incident that may affect the procedure.

This runbook is written for engineers in the Platform Engineering team who have completed production access training. New team members shadow an experienced engineer through the procedure once before running it alone.

Use the shared operations channel for coordination during the procedure so that responders and the Platform Engineering Lead see the same timeline. Do not improvise steps outside this runbook without agreement from the Platform Engineering Lead.

## §4 Verification
The Platform Engineering team tests this runbook each quarter during a game day. Out-of-date steps are corrected after the exercise and the revision date on this document is updated.

The Platform Engineering Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff can raise a concern about how this document is applied with the Platform Engineering Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

## §5 Periodic review
This document is published on the internal policy index. The Platform Engineering team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Platform Engineering Lead drafts the change, the Platform Engineering team reviews it, and the approved version is announced in the monthly company update.

When a new system or supplier is introduced in the Kestrel Cloud production network, the Platform Engineering Lead checks within thirty days whether this document needs to be updated to cover it.

The commands and console links referenced in this runbook are kept in the internal operations wiki. The Platform Engineering team checks that the links still resolve during the quarterly runbook review.
