---
doc_id: AC-POL
title: Access Control Policy
date: 2026-04-01
last_reviewed: 2026-04-01
scope: Kestrel Cloud production systems and corporate accounts
---
## §1 Purpose and scope
This policy defines how Kestrel Cloud controls access to production systems, customer data, and corporate accounts. It applies to all employees, contractors, and administrators who access Kestrel Cloud systems. The policy also describes how accounts are created, reviewed, and removed during the employee lifecycle. The Security team owns this policy and reviews it at least once every twelve months. Exceptions to this policy must be approved in writing by the Security team and are reviewed each quarter.

## §2 Authentication and multi-factor authentication
Multi-factor authentication (MFA) is required for all Kestrel Cloud accounts, including administrator accounts. Single sign-on is used for corporate applications, and MFA is enforced by the identity provider for every sign-in. Shared accounts are not permitted. Passwords must meet the complexity rules configured in the identity provider, and access is revoked within one business day when an employee leaves the company.

## §3 Access reviews
User access reviews are performed quarterly. The Security team reviews user roles, administrator privileges, and inactive accounts each quarter. Access that is no longer required is removed within five business days of the review. The results of each review are recorded and retained for three years.

## §4 Privileged access
Administrator access is granted only to employees whose role requires it. Administrator accounts must be named personal accounts and must not be shared. Privileged actions in production are logged and reviewed monthly by the Security team. Emergency access follows the same MFA requirements as standard administrator access.

## §5 Account lifecycle
New accounts are created only after the hiring manager submits an access request and the Security team approves it. Accounts are disabled within one business day when an employee leaves the company. Access rights are updated when an employee changes roles. The identity provider is the system of record for all user accounts. The Security team reconciles the identity provider export against the human resources roster each quarter.
