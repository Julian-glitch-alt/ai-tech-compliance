---
doc_id: RB-KEYS
title: Key Rotation Runbook
date: 2026-08-18
last_reviewed: 2026-08-18
scope: Kestrel Cloud encryption keys
---
## §1 Purpose and scope
This runbook is written for engineers in the Security team who have completed production access training. New team members shadow an experienced engineer through the procedure once before running it alone.

The document covers the key-management service and the people who operate or support it, including contractors and temporary staff. Where another Kestrel Cloud policy sets a more specific rule, that policy applies.

## §2 Pre-checks
Before starting, confirm you are connected to the production bastion with an approved role and that the change ticket in the change tracker is approved. Check the status dashboard for any open incident that may affect the procedure.

This runbook is written for engineers in the Security team who have completed production access training. New team members shadow an experienced engineer through the procedure once before running it alone.

After completing the steps, verify service health in the change tracker, confirm error rates and latency have returned to normal, and add a short summary to the ticket. If any step fails, stop and escalate to the Security Lead.

The Security Lead maintains this document. A scheduled review takes place each year, and the Security Lead updates it whenever the key-management service changes in a way that affects the described practice.

## §3 Rotation steps
The Security team tests this runbook each quarter during a game day. Out-of-date steps are corrected after the exercise and the revision date on this document is updated.

Use the shared operations channel for coordination during the procedure so that responders and the Security Lead see the same timeline. Do not improvise steps outside this runbook without agreement from the Security Lead.

This runbook explains how to operate the key-management service during normal maintenance and when a fault is suspected. Follow the steps in order and record each action in the change or incident ticket.

## §4 Verification
The commands and console links referenced in this runbook are kept in the internal operations wiki. The Security team checks that the links still resolve during the quarterly runbook review.

The Security Lead answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.

Staff can raise a concern about how this document is applied with the Security Lead or, if they prefer, through the confidential reporting channel described in the Code of Conduct.

## §5 Emergency rotation
This document is published on the internal policy index. The Security team removes outdated copies from shared drives when a new version is published so that staff work from one current text.

Changes to this document follow the policy change process: the Security Lead drafts the change, the Security team reviews it, and the approved version is announced in the monthly company update.

When a new system or supplier is introduced in the Kestrel Cloud encryption keys, the Security Lead checks within thirty days whether this document needs to be updated to cover it.

Use the shared operations channel for coordination during the procedure so that responders and the Security Lead see the same timeline. Do not improvise steps outside this runbook without agreement from the Security Lead.
