---
doc_id: SYS-DESC
title: System Description
date: 2026-09-01
last_reviewed: 2026-09-01
scope: Kestrel Cloud production environment
---
## §1 Overview
Kestrel Cloud is a data-analytics SaaS platform operated by Kestrel Cloud, Inc., a company of 40 employees. Customers connect their business data sources, build dashboards, and share reports across their teams. The core platform runs on Amazon Web Services (AWS) in the European Union. The Insights Assistant was launched in February 2026 as an add-on feature of the core platform.

## §2 Architecture
The core platform uses a multi-tenant architecture hosted on AWS. Customer workspaces are logically separated, and each request is authenticated and authorized against the customer's workspace before data is returned. Application services run in containers behind a load balancer. Customer data is stored in managed PostgreSQL databases and in object storage. Backups are taken daily and stored in a separate AWS account.

## §3 Encryption
Customer data is encrypted at rest using AES-256. Encryption keys are managed with AWS Key Management Service, and keys are rotated annually. Data in transit between customer networks and Kestrel Cloud is encrypted using TLS 1.2 or higher. Internal service-to-service traffic within the production network is also encrypted with TLS.

## §4 Insights Assistant
The Insights Assistant is an AI feature that summarizes customer data in response to a user request. When a user asks for a summary, the Insights Assistant service builds a prompt from the user's question and the relevant query results, then sends the prompt to an external AI model provider through Kestrel Cloud's API gateway. Northwind AI handles primary requests, and Silverpine AI is configured as a fallback provider. Draft outputs must be approved by a Kestrel Cloud reviewer before they are shown to the customer.

## §5 Logging and observability
Kestrel Cloud uses a third-party observability tool to collect application logs, metrics, and traces. Insights Assistant request logs, including prompt text, are retained for 90 days in the observability tool. Access to the observability tool is limited to authorized engineering staff. Administrative actions in AWS are recorded in AWS CloudTrail.
