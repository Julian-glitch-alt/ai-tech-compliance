---
doc_id: AI-POL
title: AI Usage Policy
date: 2026-06-01
last_reviewed: 2026-06-01
scope: Kestrel Cloud core platform
---
## §1 Purpose
This policy explains how Kestrel Cloud builds, operates, and governs artificial intelligence features. It applies to the core platform and to the Insights Assistant, an AI feature that summarizes customer data for users of the platform. The policy is owned by the Security and Privacy team and is reviewed at least once every twelve months. It covers the rules our engineers and support staff follow when they select AI models, send data to external providers, and review AI-generated output before it reaches a customer.

## §2.1 Customer data and model training
Kestrel Cloud does not use customer data to train or fine-tune AI models in the core platform. Customer data processed by the core platform is used only to deliver the service to the customer that provided it. Engineering teams that want to change this rule must obtain written approval from the Security and Privacy team and update this policy first.

## §2.2 Beta features (Smart Labels)
Smart Labels is a beta feature that is outside the core platform. The Smart Labels beta fine-tunes a text-classification model on customer data from customers who have opted in to the beta. Customers enable Smart Labels in the beta settings of their workspace, and they can withdraw from the beta at any time. Data used for Smart Labels fine-tuning is handled under the same security controls as the rest of the platform. Smart Labels is not part of the core platform and is not covered by the statement in section 2.1.

## §3 Approved AI model providers
The Insights Assistant calls an external large language model provider through an API. Only providers listed in the AI Sub-processor List (VENDORS) may receive Insights Assistant requests. The list records each provider's processing region and the retention period that applies on the provider side. Engineers must not send customer data to any other model provider, including free public chat tools or personal accounts.

## §4 Human oversight
Human reviewers must approve Insights Assistant outputs before the outputs are shown to customers or used to change customer data. Reviewers are Kestrel Cloud employees who follow a written review checklist. If a reviewer cannot confirm that an output is accurate and supported by the underlying data, the reviewer rejects the output and records the reason in the review log.

## §5 Certification roadmap
Kestrel Cloud plans to pursue ISO/IEC 42001 certification, targeting Q3 2027. Kestrel Cloud does not hold ISO/IEC 42001 certification as of the date of this policy. The Security and Privacy team will report progress on the certification program to the leadership team each quarter.
