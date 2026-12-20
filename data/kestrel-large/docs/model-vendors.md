---
doc_id: VENDORS
title: AI Sub-processor List
date: 2026-11-10
last_reviewed: 2026-11-10
scope: Insights Assistant AI features
---
## §1 Purpose and scope
This list identifies the external AI model providers that Kestrel Cloud uses to deliver AI features. It covers the Insights Assistant, which sends customer prompts and query results to an external large language model provider through an API. The list records each provider's role, processing region, and provider-side retention period. It is maintained by the Security and Privacy team and is shared with customers as part of the sub-processor disclosure process. Customers can subscribe to notifications when the list changes.

## §2 AI sub-processors
Kestrel Cloud uses two external AI model providers for the Insights Assistant.

- Northwind AI is the primary provider. Northwind AI processes Insights Assistant inference requests in the eu-central-1 region (Frankfurt, Germany).
- Silverpine AI is the fallback provider. Silverpine AI processes Insights Assistant inference requests in the eu-north-1 region (Stockholm, Sweden).

Both providers receive requests only through Kestrel Cloud's API gateway. The gateway records which provider handled each request. Requests are routed to the fallback provider only when the primary provider is unavailable.

## §3 Provider-side retention
Northwind AI retains request inputs and outputs for 30 days for abuse monitoring, after which they are deleted. Silverpine AI retains request inputs and outputs for 30 days for abuse monitoring, after which they are deleted. Provider-side retention is separate from Kestrel Cloud's own retention rules, which are described in the Data Retention Policy.

## §4 Changes and review
Kestrel Cloud reviews this list at least every six months. Before Kestrel Cloud adds a new AI sub-processor or replaces an existing one, it gives customers at least 30 days' prior written notice in accordance with the Data Processing Addendum. Customers who object to a change may terminate the affected service as described in their agreement. The Security and Privacy team keeps a record of previous versions of this list for audit purposes.
