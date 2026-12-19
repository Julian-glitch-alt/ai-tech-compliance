---
doc_id: RET-POL
title: Data Retention Policy
date: 2026-05-15
last_reviewed: 2026-05-15
scope: Kestrel Cloud production platform
---
## §1 Purpose
This policy defines how long Kestrel Cloud keeps customer data, AI prompts and outputs, and operational logs. It applies to the production platform and to the Insights Assistant. Each data category has a defined retention period, and data is deleted or anonymized when that period ends. The Security and Privacy team owns this policy and reviews it at least once every twelve months.

## §2 Customer data
Customer data stored in a customer's workspace is retained for as long as the customer's subscription is active. After contract termination, customer data is deleted within 30 days, except where a longer period is required by law. Backups are retained for 35 days and are then overwritten in the normal backup cycle. Customers can request earlier deletion of specific datasets through the support portal.

## §3 AI prompts and outputs
Insights Assistant prompts and model outputs are stored in the platform database so that customers can view their recent summaries. Prompts and model outputs are retained for 30 days and then deleted. After deletion, a customer can no longer view the summary in the Insights Assistant history. Deleting prompts does not delete the underlying customer data, which follows the retention rules in section 2.

## §4 System and operational logs
Operational and security logs are retained for 90 days, except where a longer period is required by law. Logs are stored in Kestrel Cloud's observability environment and are used for troubleshooting, capacity planning, and security monitoring. Access to logs is restricted to authorized engineering and security staff.

## §5 Roles and exceptions
The Security and Privacy team approves any exception to these retention periods in writing. Legal holds suspend deletion until the hold is released. Employees must not copy customer data or AI prompts into personal tools, spreadsheets, or email for storage beyond the periods above.
