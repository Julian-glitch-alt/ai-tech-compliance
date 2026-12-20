"""Build data/kestrel-large: Kestrel Cloud docs plus synthetic filler documents.

The eight original Kestrel documents, the IAM config export, prior answers,
questionnaire and answer key are copied byte-for-byte. Everything under
docs/ whose file name starts with a two-digit number is synthetic filler:
realistic policies, runbooks, HR documents, product docs and archived older
versions written for this stress test. The filler never states a fact that
contradicts the Kestrel answer key; where it touches a governed topic it
defers to the authoritative policy instead of restating a commitment.
"""

import random
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "kestrel"
DST = ROOT / "data" / "kestrel-large"

# ---------------------------------------------------------------------------
# Paragraph banks. {owner}, {team}, {system}, {tool}, {cadence}, {doc} are
# filled per document from its spec.
# ---------------------------------------------------------------------------

OPENERS = [
    "This document describes how Kestrel Cloud, Inc. manages {topic} across the {scope}.",
    "This policy sets out how Kestrel Cloud, Inc. handles {topic} for the {scope}.",
    "Kestrel Cloud, Inc. maintains this document to define responsibilities and working practice for {topic} within the {scope}.",
    "The purpose of this document is to explain the rules Kestrel Cloud, Inc. applies to {topic} in the {scope}.",
]

OWNER = [
    "The {owner} owns this document and reviews it at least once every twelve months, or sooner when a material change is made to the {system}.",
    "Responsibility for keeping this document current sits with the {owner}. The {owner} reviews the content every twelve months and after any significant change to the {system}.",
    "The {owner} maintains this document. A scheduled review takes place each year, and the {owner} updates it whenever the {system} changes in a way that affects the described practice.",
]

SCOPE = [
    "It applies to all employees, contractors, and third parties who work with the {system} on behalf of Kestrel Cloud, and it should be read together with the related policies listed in the {team} policy index.",
    "The document covers the {system} and the people who operate or support it, including contractors and temporary staff. Where another Kestrel Cloud policy sets a more specific rule, that policy applies.",
    "All staff and contractors who access the {system} are in scope. Exceptions must be requested in writing from the {owner} and are recorded in the exception register maintained by the {team}.",
]

EXCEPTIONS = [
    "Any exception to this document must be requested in writing, approved by the {owner}, and reviewed at the next quarterly {team} meeting. Exceptions are time-limited and are closed when the underlying reason no longer applies.",
    "The {owner} approves exceptions in writing. Each exception records its business reason, the compensating measure in place, and an expiry date no later than twelve months after approval.",
    "Requests to deviate from this document go to the {owner} through the service desk. Approved exceptions are logged, reviewed each quarter by the {team}, and revoked when the associated risk is removed.",
]

REVIEW = [
    "The {team} reviews the effectiveness of this practice each quarter using the metrics recorded in the {tool} dashboard. Findings are discussed at the quarterly review meeting and any corrective action is tracked to completion.",
    "Each quarter the {team} checks a sample of records in {tool} to confirm the described steps were followed. Gaps are recorded as findings, assigned to an owner, and reported to the Security Steering Committee.",
    "Metrics for this process are collected in {tool} and reviewed monthly by the {owner}. Trends that indicate drift from the documented practice are escalated to the {team} lead for follow-up.",
]

TRAINING = [
    "Everyone in scope completes awareness training covering this document during onboarding and refreshes it every twelve months. Completion is tracked by the {team} in the learning management system.",
    "The {team} provides briefing material for this document to new joiners in their first two weeks. Annual refresher training is assigned to all in-scope staff and tracked through the training register.",
    "Staff confirm that they have read and understood this document when they join and again at each annual review. The {team} keeps the confirmation records for three years.",
]

RECORDS = [
    "Records produced under this document are stored in {tool} and retained according to the Data Retention Policy. Access to the records is limited to the {team} and to internal audit on request.",
    "Supporting evidence is kept in {tool} for three years unless the Data Retention Policy requires a longer period. Access is granted on a need-to-know basis and reviewed during the quarterly access review.",
    "The {team} keeps records in {tool} so that an auditor can reconstruct who did what and when. Retention follows the Data Retention Policy and access is restricted to authorised staff.",
]

TOPICS = {
    "access": [
        "Access requests for the {system} include the role required, the business reason, and the expected duration. Requests that do not state a duration are granted for a maximum of twelve months and are re-confirmed at the next review.",
        "Service accounts for the {system} are documented in the asset register with an owner and a purpose. Their credentials are stored in the secrets manager and are rotated at least annually.",
        "Accounts for the {system} are created only after the hiring manager or team lead raises an access request and the {owner} approves it. Each account belongs to one named person; shared or generic accounts are not permitted.",
        "Access to the {system} follows the principle of least privilege. Roles are assigned from a documented role matrix, and any permission outside that matrix requires written approval from the {owner}.",
        "Joiners receive their initial access after completing onboarding training. Movers have their old permissions removed within five business days of the role change, and leavers are disabled within one business day of their last working day.",
        "The {team} runs user access reviews each quarter. Reviewers confirm that every listed account is still required for the person's role, and access that is no longer needed is removed within five business days of the review.",
        "Administrative access to the {system} is limited to a small group of named engineers. Elevated sessions are logged in {tool} and reviewed by the {owner} each month.",
    ],
    "change": [
        "Changes to the {system} are tracked in {tool} from request through to closure. Each change records the reason, the risk assessment, the rollback plan, and the person who approved it.",
        "Standard changes that follow a pre-approved template may be deployed by the on-call engineer after a peer check. Normal changes require approval from the {owner} or a delegate before deployment.",
        "Emergency changes may be deployed to restore service, but must be documented in {tool} within one business day and reviewed by the {team} at its next weekly meeting.",
        "After deployment, the change owner confirms that monitoring in {tool} shows normal behaviour. Failed changes are rolled back using the documented plan and a post-incident review is opened when customer impact occurred.",
        "Separation of duties applies to production changes: the person who writes a change does not approve it, and production credentials are not available to the authoring environment.",
    ],
    "crypto": [
        "Sensitive values such as passwords, API keys, and tokens for the {system} are stored in the secrets manager and are never written into source code, tickets, or chat messages.",
        "Data for the {system} is protected in line with the Encryption Standard. Keys are held in the cloud key-management service and are never stored alongside the data they protect.",
        "TLS 1.2 or higher is required for connections into the {system}. Older protocol versions are disabled at the load balancer and the {team} checks the configuration each quarter.",
        "Key rotation for the {system} is scheduled annually and performed by the {owner} using the documented runbook. Emergency rotation is performed if a key is suspected of exposure.",
        "The {team} reviews cryptographic configuration in {tool} after each material change and records the result. Any deviation from the standard is treated as a security finding and tracked to closure.",
    ],
    "logging": [
        "Log records for the {system} include the event time, the service, the acting account, and the outcome. Personal data is kept out of log messages unless a specific operational need is documented and approved by the {owner}.",
        "Events from the {system} are sent to {tool} for central collection. The {team} uses the collected events for troubleshooting, capacity planning, and security monitoring.",
        "Alert rules in {tool} route high-severity events to the on-call engineer. The {owner} reviews alert tuning each quarter to reduce noise while keeping detection coverage.",
        "Access to {tool} is restricted to authorised engineering and security staff. Queries that read sensitive fields are logged and reviewed by the {owner} each month.",
        "Retention periods for logs follow the Data Retention Policy. The {team} confirms each quarter that the configured retention in {tool} matches the policy.",
    ],
    "incident": [
        "Incident severities range from SEV1, which indicates a widespread outage or confirmed data exposure, to SEV4, which covers minor issues handled in normal working hours. The on-call engineer sets the initial severity and the incident commander may raise or lower it as facts emerge.",
        "During an incident, the incident commander keeps a running timeline in {tool} and assigns clear roles for technical lead, communications, and scribe. The {owner} is informed of any SEV1 or SEV2 incident as soon as it is declared.",
        "Anyone who notices a potential incident reports it immediately to the on-call engineer through the incident channel. The on-call engineer records the report in {tool} and assigns a severity using the severity matrix.",
        "The incident commander coordinates response, communication, and recovery. For incidents that may involve customer data, the incident commander contacts the {owner} and Legal so that contractual notification obligations under the Data Processing Addendum are followed.",
        "After service is restored, the incident commander schedules a blameless review within five business days. The review records the timeline, the contributing causes, and corrective actions with owners and due dates.",
        "Corrective actions from incident reviews are tracked in {tool} until they are verified as complete. The {team} reports open actions and their ageing to the Security Steering Committee each quarter.",
    ],
    "vendor": [
        "The {owner} keeps a list of suppliers that support the {system}, including the service they provide, the data they can access, and the contract renewal date. The list is reconciled with accounts payable each quarter.",
        "Suppliers that store or process customer data must complete a security review before onboarding. The review covers access controls, encryption, incident handling, and sub-processor arrangements.",
        "Before a new supplier can access the {system}, the {owner} completes a due-diligence questionnaire covering security controls, sub-processing, and incident history. Suppliers that handle customer data also require approval from Legal.",
        "Contracts with suppliers that process customer data include confidentiality, security, and breach-notification terms. The {owner} keeps the signed agreement and the due-diligence record in {tool}.",
        "The {team} reviews suppliers each year and reassesses any supplier whose service scope or security posture changes. Findings are recorded in {tool} and tracked to closure.",
        "Customer-facing disclosures of sub-processors are maintained by the Privacy team. AI model providers are disclosed separately in the AI Sub-processor List and are not managed through this procedure.",
    ],
    "backup": [
        "The {team} records the scope of each backup set, including which databases and object stores are covered and how often each is copied. Changes to the scope follow the change management process.",
        "Backups of the {system} are taken daily and stored in a separate cloud account with restricted access. Backup jobs are monitored in {tool} and failures raise an alert to the on-call engineer.",
        "Restore tests for the {system} are performed each quarter in an isolated environment. The {team} records the restore time, the data verified, and any issues found in {tool}.",
        "Backup encryption keys are managed by the cloud key-management service and rotated annually. Access to restore tooling is limited to named engineers in the {team}.",
        "Backup retention follows the Data Retention Policy. The {owner} confirms each quarter that the configured lifecycle rules match the policy and that expired backups are removed on schedule.",
    ],
    "hr": [
        "Kestrel Cloud reviews its people practices each year and updates this document when laws, company size, or working arrangements change. Feedback from employees is collected through the annual survey and through manager one-to-ones.",
        "All employees complete the relevant onboarding steps in their first two weeks. The {owner} keeps a checklist for each new joiner and confirms completion before the probation period ends.",
        "Kestrel Cloud aims to give every employee clear expectations, fair treatment, and a safe place to raise concerns. This document explains how the {team} applies these principles to {topic}.",
        "Managers discuss this topic with their team members during regular one-to-ones and document agreed actions in the performance system. Questions about how the policy applies are answered by the {owner}.",
        "Requests for leave, flexibility, or support are handled confidentially by the {owner}. Where a request relates to a protected characteristic, it is handled in line with equal-opportunity commitments.",
        "The {owner} reviews feedback from the annual engagement survey and reports themes to the leadership team. Improvements are tracked in {tool} and shared with employees at the quarterly all-hands.",
    ],
    "product": [
        "Features in the {system} are released progressively so that feedback can be collected early. Release notes describe each change in plain language and point to the relevant help article.",
        "Workspace administrators can control which members see which features. Changes to workspace settings take effect immediately and are recorded in the workspace audit log.",
        "The {system} is part of the Kestrel Cloud data-analytics platform. This guide explains the main screens, the common tasks, and where to find more detail for the {scope}.",
        "Users reach the {system} through the workspace navigation after signing in with single sign-on. Each workspace has its own settings, and administrators of the workspace control which members can use which features.",
        "Product changes are announced in the release notes before they reach customers. The {team} updates this guide whenever a change affects the steps described here.",
        "Support questions about the {system} go to the support portal. The support team triages each request and escalates defects to the {team} using the standard defect process.",
    ],
    "runbook": [
        "This runbook is written for engineers in the {team} who have completed production access training. New team members shadow an experienced engineer through the procedure once before running it alone.",
        "This runbook explains how to operate the {system} during normal maintenance and when a fault is suspected. Follow the steps in order and record each action in the change or incident ticket.",
        "Before starting, confirm you are connected to the production bastion with an approved role and that the change ticket in {tool} is approved. Check the status dashboard for any open incident that may affect the procedure.",
        "After completing the steps, verify service health in {tool}, confirm error rates and latency have returned to normal, and add a short summary to the ticket. If any step fails, stop and escalate to the {owner}.",
        "The {team} tests this runbook each quarter during a game day. Out-of-date steps are corrected after the exercise and the revision date on this document is updated.",
    ],
    "privacy": [
        "Personal data is handled in line with the Data Processing Addendum, the Data Retention Policy, and the records of processing kept by the Privacy team. This procedure explains the practical steps staff follow for {topic}.",
        "Requests and decisions about {topic} are recorded in {tool} so that the Privacy team can show how each case was handled and how long the information was kept.",
        "The {owner} checks that the information collected for {topic} is limited to what is needed, is accurate, and is shared only with the people who need it for their role.",
        "Where a request involves information belonging to a customer workspace, the Privacy team coordinates with the customer as controller and with the {team} before any data is disclosed or changed.",
        "Staff who receive a request or question about {topic} forward it to the {owner} the same working day. They do not answer on their own or delete records while a request is open.",
        "The {team} reviews how this procedure worked during the year, including how many cases were handled and how long they took, and reports the results to the Security Steering Committee.",
    ],
    "governance": [
        "The {team} tracks progress on {topic} in {tool}. Progress is reviewed at the monthly management meeting and summarised for the Security Steering Committee each quarter.",
        "Findings and actions arising from {topic} are assigned an owner and a due date. Items past their due date are escalated to the {owner} and reported at the next review meeting.",
        "This document summarises how the {team} carries out {topic} for the {scope}. Detailed working notes are kept in {tool} and are available to internal audit on request.",
        "The {owner} prepares a short summary of the quarter's activity for the leadership team, covering trends, open actions, and any matter that needs a decision.",
        "Decisions recorded in this document were taken by the {team} on the basis of the information available at the time. Where a later decision changes a previous one, the later decision is recorded in the minutes and the earlier entry is marked as superseded.",
        "The {team} confirms each year that the activities described here still match how work is carried out in practice. Any gap between the document and practice is recorded as an action with an owner.",
    ],
}

# Document specs: (file stem, doc_id, title, date, last_reviewed, scope, topic, owner, team, system, tool, sections)
SPECS = [
    ("01-incident-response-plan", "IR-PLAN", "Incident Response Plan", "2026-02-10", "2026-02-10",
     "Kestrel Cloud production platform", "incident response", "Security Lead", "Security team", "production platform", "the incident tracker",
     ["Purpose and scope", "Detection and reporting", "Customer data incidents", "Post-incident review", "Roles and training"]),
    ("02-business-continuity-plan", "BCP", "Business Continuity Plan", "2026-01-20", "2026-01-20",
     "Kestrel Cloud corporate and production operations", "business continuity", "Chief Operating Officer", "Operations team", "Kestrel Cloud services", "the continuity register",
     ["Purpose and scope", "Critical services and dependencies", "Continuity arrangements", "Communication during disruption", "Testing and review"]),
    ("03-disaster-recovery-plan", "DR-PLAN", "Disaster Recovery Plan", "2026-03-05", "2026-03-05",
     "Kestrel Cloud production environment in the European Union", "disaster recovery", "Platform Engineering Lead", "Platform Engineering team", "production platform", "the operations tracker",
     ["Purpose and scope", "Recovery objectives", "Backup and restore arrangements", "Failover procedure", "Testing and maintenance"]),
    ("04-change-management-policy", "CHG-POL", "Change Management Policy", "2026-02-18", "2026-02-18",
     "Kestrel Cloud production and corporate systems", "change management", "Engineering Manager", "Engineering team", "production platform", "the change tracker",
     ["Purpose and scope", "Change categories", "Approval and separation of duties", "Emergency changes", "Post-change verification"]),
    ("05-secure-development-lifecycle", "SDL", "Secure Development Lifecycle", "2026-04-12", "2026-04-12",
     "Kestrel Cloud product engineering", "secure development", "Engineering Manager", "Engineering team", "platform codebase", "the code review system",
     ["Purpose and scope", "Design review and threat modelling", "Coding standards and review", "Security testing", "Release readiness"]),
    ("06-vulnerability-management-policy", "VULN-POL", "Vulnerability Management Policy", "2026-05-08", "2026-05-08",
     "Kestrel Cloud production and corporate systems", "vulnerability management", "Security Lead", "Security team", "production platform", "the vulnerability tracker",
     ["Purpose and scope", "Discovery and scanning", "Remediation timeframes", "Exception handling", "Reporting and metrics"]),
    ("07-vendor-management-policy", "VM-POL", "Vendor Management Policy", "2026-03-22", "2026-03-22",
     "Kestrel Cloud suppliers and service providers", "vendor management", "Finance and Operations Manager", "Operations team", "supplier estate", "the vendor register",
     ["Purpose and scope", "Due diligence", "Contract requirements", "Ongoing monitoring", "Sub-processor disclosures"]),
    ("08-encryption-standard", "ENC-STD", "Encryption Standard", "2026-06-15", "2026-06-15",
     "Kestrel Cloud production platform", "encryption", "Security Lead", "Security team", "production platform", "the configuration management database",
     ["Purpose and scope", "Encryption at rest", "Encryption in transit", "Key management", "Review and exceptions"]),
    ("09-logging-and-monitoring-standard", "LOG-STD", "Logging and Monitoring Standard", "2026-07-02", "2026-07-02",
     "Kestrel Cloud production environment", "logging and monitoring", "Security Lead", "Security team", "production environment", "the observability platform",
     ["Purpose and scope", "Event collection", "Alerting and response", "Access to logs", "Retention and review"]),
    ("10-acceptable-use-policy", "AUP", "Acceptable Use Policy", "2026-01-15", "2026-01-15",
     "Kestrel Cloud staff and corporate systems", "acceptable use", "Information Technology Manager", "IT team", "corporate systems", "the service desk platform",
     ["Purpose and scope", "Permitted use of company systems", "Prohibited use", "Personal devices and accounts", "Monitoring and enforcement"]),
    ("11-generative-ai-acceptable-use-guidelines", "GENAI-AUP", "Generative AI Acceptable Use Guidelines", "2026-08-01", "2026-08-01",
     "Kestrel Cloud staff use of AI tools", "generative AI use by staff", "Security and Privacy Lead", "Security and Privacy team", "approved AI tools", "the AI tooling inventory",
     ["Purpose and scope", "Approved AI tools", "Customer data handling", "Review of AI-assisted work", "Reporting concerns"]),
    ("12-data-classification-policy", "DATA-CLASS", "Data Classification Policy", "2026-04-25", "2026-04-25",
     "Kestrel Cloud data assets", "data classification", "Security and Privacy Lead", "Security and Privacy team", "data estate", "the data catalogue",
     ["Purpose and scope", "Classification levels", "Handling requirements", "Labelling and ownership", "Review and training"]),
    ("13-data-subject-rights-procedure", "DSR-PROC", "Data Subject Rights Procedure", "2026-05-20", "2026-05-20",
     "Kestrel Cloud customer personal data", "data subject requests", "Privacy Counsel", "Legal team", "customer data", "the privacy request tracker",
     ["Purpose and scope", "Receiving a request", "Identity verification", "Fulfilment and timelines", "Records and reporting"]),
    ("14-records-management-procedure", "REC-MGMT", "Records Management Procedure", "2026-06-05", "2026-06-05",
     "Kestrel Cloud corporate and operational records", "records management", "Compliance Manager", "Compliance team", "records estate", "the records register",
     ["Purpose and scope", "Record ownership", "Storage and access", "Disposal", "Review"]),
    ("15-access-provisioning-runbook", "RB-ACCESS", "Access Provisioning Runbook", "2026-07-14", "2026-07-14",
     "Kestrel Cloud production and corporate accounts", "account provisioning", "IT Operations Lead", "IT team", "identity provider", "the service desk platform",
     ["Purpose and scope", "Creating an account", "Changing a role", "Disabling an account", "Verification and escalation"]),
    ("16-database-failover-runbook", "RB-DBFAIL", "Database Failover Runbook", "2026-07-21", "2026-07-21",
     "Kestrel Cloud production databases", "database failover", "Platform Engineering Lead", "Platform Engineering team", "production databases", "the operations tracker",
     ["Purpose and scope", "Pre-checks", "Failover steps", "Verification", "Failback and follow-up"]),
    ("17-backup-restore-runbook", "RB-BACKUP", "Backup Restore Runbook", "2026-08-04", "2026-08-04",
     "Kestrel Cloud production backups", "backup restore", "Platform Engineering Lead", "Platform Engineering team", "production backups", "the operations tracker",
     ["Purpose and scope", "Requesting a restore", "Restore steps", "Verification", "Clean-up and records"]),
    ("18-key-rotation-runbook", "RB-KEYS", "Key Rotation Runbook", "2026-08-18", "2026-08-18",
     "Kestrel Cloud encryption keys", "key rotation", "Security Lead", "Security team", "key-management service", "the change tracker",
     ["Purpose and scope", "Pre-checks", "Rotation steps", "Verification", "Emergency rotation"]),
    ("19-release-and-deployment-runbook", "RB-RELEASE", "Release and Deployment Runbook", "2026-09-02", "2026-09-02",
     "Kestrel Cloud application services", "release deployment", "Engineering Manager", "Engineering team", "application services", "the deployment pipeline",
     ["Purpose and scope", "Release preparation", "Deployment steps", "Verification", "Rollback"]),
    ("20-on-call-handbook", "ONCALL", "On-Call Handbook", "2026-09-15", "2026-09-15",
     "Kestrel Cloud engineering on-call rotation", "on-call duties", "Engineering Manager", "Engineering team", "production platform", "the paging tool",
     ["Purpose and scope", "Rotation and handover", "Responding to an alert", "Escalation", "Wellbeing and follow-up"]),
    ("21-insights-assistant-user-guide", "UG-INSIGHTS", "Insights Assistant User Guide", "2026-10-01", "2026-10-01",
     "Kestrel Cloud Insights Assistant", "using the Insights Assistant", "Product Manager", "Product team", "Insights Assistant", "the help centre",
     ["Overview", "Asking for a summary", "Review before display", "History and retention", "Limitations and feedback"]),
    ("22-smart-labels-beta-guide", "UG-SMARTLABELS", "Smart Labels Beta Guide", "2026-10-10", "2026-10-10",
     "Kestrel Cloud Smart Labels beta", "using the Smart Labels beta", "Product Manager", "Product team", "Smart Labels beta", "the help centre",
     ["Overview", "Enabling the beta", "How the beta works", "Withdrawing from the beta", "Support"]),
    ("23-dashboard-getting-started-guide", "UG-DASH", "Dashboard Getting Started Guide", "2026-10-18", "2026-10-18",
     "Kestrel Cloud core platform", "creating dashboards", "Product Manager", "Product team", "core platform", "the help centre",
     ["Overview", "Connecting a data source", "Building a dashboard", "Sharing reports", "Getting help"]),
    ("24-customer-support-handbook", "SUP-HB", "Customer Support Handbook", "2026-09-25", "2026-09-25",
     "Kestrel Cloud customer support", "customer support", "Support Manager", "Support team", "support desk", "the support platform",
     ["Purpose and scope", "Ticket triage", "Communication standards", "Escalation to engineering", "Quality review"]),
    ("25-service-level-overview", "SLA-OVERVIEW", "Service Level Overview", "2026-08-28", "2026-08-28",
     "Kestrel Cloud core platform", "service levels", "Customer Success Lead", "Customer Success team", "core platform", "the status page",
     ["Overview", "Availability target", "Support response times", "Maintenance windows", "Where contractual terms live"]),
    ("26-general-sub-processors-page", "SUBPROC-GEN", "General Sub-processors Page", "2026-11-01", "2026-11-01",
     "Kestrel Cloud hosted service", "general sub-processors", "Privacy Counsel", "Legal team", "hosted service", "the sub-processor register",
     ["Overview", "Infrastructure and operations providers", "AI sub-processors", "Changes to this page", "Contact"]),
    ("27-security-awareness-training-policy", "TRAIN-POL", "Security Awareness Training Policy", "2026-03-12", "2026-03-12",
     "Kestrel Cloud staff and contractors", "security awareness training", "Security Lead", "Security team", "training programme", "the learning management system",
     ["Purpose and scope", "Required training", "Phishing exercises", "Role-specific training", "Records and reporting"]),
    ("28-physical-and-environmental-security-policy", "PHYS-POL", "Physical and Environmental Security Policy", "2026-02-25", "2026-02-25",
     "Kestrel Cloud offices and cloud hosting", "physical security", "Operations Manager", "Operations team", "office and hosting facilities", "the facilities register",
     ["Purpose and scope", "Office access", "Visitor management", "Cloud hosting facilities", "Environmental controls"]),
    ("29-human-resources-security-policy", "HR-SEC", "Human Resources Security Policy", "2026-03-30", "2026-03-30",
     "Kestrel Cloud employees and contractors", "personnel security", "People Operations Manager", "People Operations team", "workforce", "the HR system",
     ["Purpose and scope", "Before employment", "During employment", "End of employment", "Confidentiality"]),
    ("30-risk-management-policy", "RISK-POL", "Risk Management Policy", "2026-04-08", "2026-04-08",
     "Kestrel Cloud enterprise risk", "risk management", "Compliance Manager", "Compliance team", "risk register", "the risk register",
     ["Purpose and scope", "Risk identification", "Assessment and appetite", "Treatment and ownership", "Reporting"]),
    ("31-asset-management-policy", "ASSET-POL", "Asset Management Policy", "2026-04-18", "2026-04-18",
     "Kestrel Cloud IT and information assets", "asset management", "IT Manager", "IT team", "asset estate", "the asset register",
     ["Purpose and scope", "Asset inventory", "Asset ownership", "Acceptable use and return", "Verification"]),
    ("32-password-standard", "PWD-STD", "Password Standard", "2026-05-02", "2026-05-02",
     "Kestrel Cloud corporate and production accounts", "passwords and sign-in", "Security Lead", "Security team", "identity provider", "the identity provider",
     ["Purpose and scope", "Password requirements", "Multi-factor authentication", "Shared accounts", "Service accounts"]),
    ("33-remote-work-and-byod-policy", "BYOD", "Remote Work and BYOD Policy", "2026-05-12", "2026-05-12",
     "Kestrel Cloud remote workers", "remote work and personal devices", "IT Manager", "IT team", "corporate systems", "the device management platform",
     ["Purpose and scope", "Remote working", "Personal devices", "Device security", "Support and loss reporting"]),
    ("34-code-of-conduct", "COC", "Code of Conduct", "2026-01-08", "2026-01-08",
     "Kestrel Cloud employees and contractors", "workplace conduct", "People Operations Manager", "People Operations team", "workplace", "the HR system",
     ["Purpose and scope", "Respect at work", "Conflicts of interest", "Raising concerns", "Consequences and support"]),
    ("35-employee-handbook", "EMP-HB", "Employee Handbook", "2026-01-12", "2026-01-12",
     "Kestrel Cloud employees", "working at Kestrel Cloud", "People Operations Manager", "People Operations team", "workplace", "the HR system",
     ["Welcome and purpose", "Working hours and flexibility", "Leave and time off", "Benefits and expenses", "Where to get help"]),
    ("36-recruitment-and-hiring-policy", "RECRUIT", "Recruitment and Hiring Policy", "2026-02-02", "2026-02-02",
     "Kestrel Cloud hiring", "recruitment", "People Operations Manager", "People Operations team", "hiring process", "the applicant tracking system",
     ["Purpose and scope", "Role approval", "Interviewing", "Offers and references", "Records"]),
    ("37-offboarding-procedure", "OFFBOARD", "Offboarding Procedure", "2026-02-08", "2026-02-08",
     "Kestrel Cloud leavers", "employee offboarding", "People Operations Manager", "People Operations team", "workforce", "the HR system",
     ["Purpose and scope", "Notice and planning", "Access removal", "Asset return", "Exit interview and records"]),
    ("38-performance-management-guide", "PERF", "Performance Management Guide", "2026-03-18", "2026-03-18",
     "Kestrel Cloud employees and managers", "performance management", "People Operations Manager", "People Operations team", "performance cycle", "the performance system",
     ["Purpose and scope", "Goal setting", "Check-ins", "Reviews and ratings", "Development plans"]),
    ("39-expense-policy", "EXP", "Expense Policy", "2026-04-02", "2026-04-02",
     "Kestrel Cloud employees", "business expenses", "Finance Manager", "Finance team", "expense system", "the expense platform",
     ["Purpose and scope", "Eligible expenses", "Submission and receipts", "Approval limits", "Payment and review"]),
    ("40-travel-policy", "TRAVEL", "Travel Policy", "2026-04-20", "2026-04-20",
     "Kestrel Cloud employees", "business travel", "Finance Manager", "Finance team", "travel programme", "the travel booking tool",
     ["Purpose and scope", "Booking travel", "Accommodation and meals", "Approval", "Safety and insurance"]),
    ("41-procurement-policy", "PROC", "Procurement Policy", "2026-05-28", "2026-05-28",
     "Kestrel Cloud purchasing", "procurement", "Finance Manager", "Finance team", "purchasing", "the procurement system",
     ["Purpose and scope", "Purchase approval", "Supplier selection", "Contracts and security review", "Receiving and payment"]),
    ("42-marketing-claims-review-policy", "MKT-CLAIMS", "Marketing Claims Review Policy", "2026-06-22", "2026-06-22",
     "Kestrel Cloud public communications", "review of public claims", "Head of Marketing", "Marketing team", "public website and campaigns", "the claims register",
     ["Purpose and scope", "Claims about security and AI", "Review process", "Approval and evidence", "Corrections"]),
    ("43-customer-faq", "FAQ", "Customer FAQ", "2026-10-25", "2026-10-25",
     "Kestrel Cloud customers", "common customer questions", "Customer Success Lead", "Customer Success team", "hosted service", "the help centre",
     ["Getting started", "Data and security", "AI features", "Account and billing", "Support"]),
    ("44-security-whitepaper", "WHITEPAPER", "Kestrel Cloud Security Overview", "2026-09-10", "2026-09-10",
     "Kestrel Cloud core platform", "our security approach", "Security and Privacy Lead", "Security and Privacy team", "production environment", "the document library",
     ["About Kestrel Cloud", "Hosting and architecture", "Access and encryption", "AI features", "Assurance and contacts"]),
    ("45-adr-001-ai-gateway", "ADR-001", "Architecture Decision Record: AI Gateway", "2026-02-20", "2026-02-20",
     "Kestrel Cloud AI request routing", "the AI gateway design", "Platform Engineering Lead", "Platform Engineering team", "AI gateway", "the architecture repository",
     ["Context", "Decision", "Consequences", "Alternatives considered", "Review"]),
    ("46-adr-002-multi-tenancy", "ADR-002", "Architecture Decision Record: Workspace Isolation", "2026-03-14", "2026-03-14",
     "Kestrel Cloud core platform", "workspace isolation", "Platform Engineering Lead", "Platform Engineering team", "core platform", "the architecture repository",
     ["Context", "Decision", "Consequences", "Alternatives considered", "Review"]),
    ("47-data-processing-register-excerpt", "ROPA", "Data Processing Register (Excerpt)", "2026-06-30", "2026-06-30",
     "Kestrel Cloud processing activities", "records of processing", "Privacy Counsel", "Legal team", "processing register", "the privacy register",
     ["Purpose and scope", "Processing activities", "Categories of data", "Recipients", "Retention references"]),
    ("48-backup-policy", "BACKUP-POL", "Backup Policy", "2026-06-10", "2026-06-10",
     "Kestrel Cloud production platform", "backups", "Platform Engineering Lead", "Platform Engineering team", "production platform", "the backup console",
     ["Purpose and scope", "What is backed up", "Backup schedule", "Encryption and access", "Restore testing"]),
    ("49-monitoring-and-alerting-guide", "MON-GUIDE", "Monitoring and Alerting Guide", "2026-07-10", "2026-07-10",
     "Kestrel Cloud production services", "service monitoring", "Platform Engineering Lead", "Platform Engineering team", "production services", "the observability platform",
     ["Purpose and scope", "Dashboards and metrics", "Alert routing", "Synthetic checks", "Review and tuning"]),
    ("50-capacity-planning-guide", "CAP-GUIDE", "Capacity Planning Guide", "2026-07-28", "2026-07-28",
     "Kestrel Cloud production platform", "capacity planning", "Platform Engineering Lead", "Platform Engineering team", "production platform", "the capacity dashboard",
     ["Purpose and scope", "Demand forecasting", "Headroom targets", "Scaling actions", "Review"]),
    ("51-service-catalogue", "SVC-CAT", "Service Catalogue", "2026-08-10", "2026-08-10",
     "Kestrel Cloud internal services", "internal service ownership", "Engineering Manager", "Engineering team", "engineering services", "the service catalogue",
     ["Purpose and scope", "Core platform services", "Internal tooling", "Ownership and escalation", "Keeping the catalogue current"]),
    ("52-disaster-recovery-test-report-2026", "DR-TEST-2026", "Disaster Recovery Test Report 2026", "2026-06-20", "2026-06-20",
     "Kestrel Cloud core platform", "the 2026 recovery exercise", "Platform Engineering Lead", "Platform Engineering team", "production platform", "the operations tracker",
     ["Scope of the exercise", "Scenarios tested", "Results", "Observations", "Actions"]),
    ("53-internal-audit-report-2026", "IA-2026", "Internal Audit Report 2026", "2026-07-08", "2026-07-08",
     "Kestrel Cloud core platform controls", "the 2026 internal audit", "Compliance Manager", "Compliance team", "core platform controls", "the audit tracker",
     ["Scope and approach", "Controls reviewed", "Findings", "Management responses", "Follow-up"]),
    ("54-security-steering-committee-minutes-q3-2026", "SSC-Q3", "Security Steering Committee Minutes Q3 2026", "2026-09-30", "2026-09-30",
     "Kestrel Cloud security programme", "committee decisions", "Security Lead", "Security team", "security programme", "the committee minutes folder",
     ["Attendance and apologies", "Policy review status", "Risk register review", "Audit and assurance", "Actions"]),
    ("55-penetration-test-scope-note-2026", "PT-2026", "Penetration Test Scope Note 2026", "2026-08-22", "2026-08-22",
     "Kestrel Cloud production environment", "the 2026 penetration test scope", "Security Lead", "Security team", "production environment", "the security testing register",
     ["Purpose", "Scope", "Out of scope", "Testing window", "Reporting and remediation"]),
    ("56-quarterly-access-review-report-q3-2026", "QAR-Q3-2026", "Quarterly Access Review Report Q3 2026", "2026-09-29", "2026-09-29",
     "Kestrel Cloud production and corporate accounts", "the Q3 2026 access review", "Security Lead", "Security team", "identity provider", "the access review tracker",
     ["Scope", "Review method", "Results", "Remediation actions", "Sign-off"]),
    ("57-quarterly-access-review-report-q2-2026", "QAR-Q2-2026", "Quarterly Access Review Report Q2 2026", "2026-06-29", "2026-06-29",
     "Kestrel Cloud production and corporate accounts", "the Q2 2026 access review", "Security Lead", "Security team", "identity provider", "the access review tracker",
     ["Scope", "Review method", "Results", "Remediation actions", "Sign-off"]),
    ("58-quarterly-access-review-report-q1-2026", "QAR-Q1-2026", "Quarterly Access Review Report Q1 2026", "2026-03-30", "2026-03-30",
     "Kestrel Cloud production and corporate accounts", "the Q1 2026 access review", "Security Lead", "Security team", "identity provider", "the access review tracker",
     ["Scope", "Review method", "Results", "Remediation actions", "Sign-off"]),
    ("59-quarterly-vulnerability-report-q3-2026", "QVR-Q3-2026", "Quarterly Vulnerability Report Q3 2026", "2026-10-05", "2026-10-05",
     "Kestrel Cloud production and corporate systems", "the Q3 2026 vulnerability programme", "Security Lead", "Security team", "production platform", "the vulnerability tracker",
     ["Scope", "Scan coverage", "Findings by severity", "Remediation progress", "Exceptions and next steps"]),
    ("60-security-incident-summary-2026", "INC-SUM-2026", "Security Incident Summary 2026", "2026-11-15", "2026-11-15",
     "Kestrel Cloud production and corporate systems", "incidents handled in 2026", "Security Lead", "Security team", "production platform", "the incident tracker",
     ["Overview", "Incidents by category", "Lessons learned", "Corrective actions", "Confidentiality"]),
    ("61-sub-processor-change-log-2026", "SUBPROC-LOG", "Sub-processor Change Log 2026", "2026-11-20", "2026-11-20",
     "Kestrel Cloud hosted service", "sub-processor changes", "Privacy Counsel", "Legal team", "sub-processor register", "the sub-processor register",
     ["Purpose", "Changes in 2026", "Customer notifications", "AI sub-processor changes", "Records"]),
    ("62-data-retention-schedule", "RET-SCHED", "Data Retention Schedule", "2026-05-18", "2026-05-18",
     "Kestrel Cloud data categories", "the retention schedule", "Security and Privacy Lead", "Security and Privacy team", "data estate", "the records register",
     ["Purpose and scope", "Schedule overview", "How periods are applied", "Legal holds", "Review"]),
    ("63-supplier-onboarding-checklist", "SUP-CHK", "Supplier Onboarding Checklist", "2026-06-18", "2026-06-18",
     "Kestrel Cloud suppliers", "onboarding a supplier", "Finance and Operations Manager", "Operations team", "supplier estate", "the vendor register",
     ["Purpose", "Before contracting", "During onboarding", "After onboarding", "Review"]),
    ("64-customer-onboarding-guide", "CUST-ONB", "Customer Onboarding Guide", "2026-09-20", "2026-09-20",
     "Kestrel Cloud new customers", "onboarding to Kestrel Cloud", "Customer Success Lead", "Customer Success team", "hosted service", "the help centre",
     ["Welcome", "Workspace setup", "Inviting your team", "Connecting data", "Getting support"]),
    # Archived older versions. These cover non-questionnaire topics only, and
    # each is clearly marked as superseded, so a stale citation cannot change
    # any benchmark answer.
    ("65-archived-travel-policy-2024", "TRAVEL-2024", "Travel Policy (2024, superseded)", "2024-03-01", "2024-03-01",
     "Kestrel Cloud employees", "business travel in 2024", "Finance Manager", "Finance team", "travel programme", "the travel booking tool",
     ["Superseded notice", "Booking travel", "Accommodation and meals", "Approval", "Expenses"]),
    ("66-archived-expense-policy-2024", "EXP-2024", "Expense Policy (2024, superseded)", "2024-02-01", "2024-02-01",
     "Kestrel Cloud employees", "business expenses in 2024", "Finance Manager", "Finance team", "expense system", "the expense platform",
     ["Superseded notice", "Eligible expenses", "Submission and receipts", "Approval limits", "Payment"]),
    ("67-archived-onboarding-guide-2024", "ONBOARD-2024", "Employee Onboarding Guide (2024, superseded)", "2024-01-15", "2024-01-15",
     "Kestrel Cloud new employees", "onboarding in 2024", "People Operations Manager", "People Operations team", "workplace", "the HR system",
     ["Superseded notice", "Before your first day", "Your first week", "Tools and accounts", "Who to ask"]),
    ("68-archived-release-notes-2025", "RELNOTES-2025", "Product Release Notes 2025 (archive)", "2025-11-30", "2025-11-30",
     "Kestrel Cloud core platform", "2025 product changes", "Product Manager", "Product team", "core platform", "the release notes archive",
     ["Superseded notice", "First half of 2025", "Second half of 2025", "Deprecations", "Where to find current notes"]),
    ("69-archived-support-handbook-2024", "SUP-HB-2024", "Customer Support Handbook (2024, superseded)", "2024-04-01", "2024-04-01",
     "Kestrel Cloud customer support", "customer support in 2024", "Support Manager", "Support team", "support desk", "the support platform",
     ["Superseded notice", "Ticket triage", "Communication standards", "Escalation", "Quality review"]),
    ("70-archived-office-handbook-2024", "OFFICE-2024", "Office Handbook (2024, superseded)", "2024-05-01", "2024-05-01",
     "Kestrel Cloud office", "office life in 2024", "Operations Manager", "Operations team", "office", "the facilities register",
     ["Superseded notice", "Office hours and access", "Meeting rooms", "Visitors", "Health and safety"]),
    ("71-cloud-hosting-overview", "CLOUD-OV", "Cloud Hosting Overview", "2026-01-25", "2026-01-25",
     "Kestrel Cloud production hosting", "cloud hosting", "Platform Engineering Lead", "Platform Engineering team", "production hosting", "the cloud console",
     ["Purpose and scope", "Regions and availability zones", "Shared responsibility", "Account structure", "Review"]),
    ("72-logging-data-dictionary", "LOG-DICT", "Logging Data Dictionary", "2026-02-14", "2026-02-14",
     "Kestrel Cloud production logs", "log fields", "Platform Engineering Lead", "Platform Engineering team", "production logs", "the observability platform",
     ["Purpose and scope", "Common fields", "Service fields", "Access and retention", "Change control"]),
    ("73-customer-data-export-guide", "UG-EXPORT", "Customer Data Export Guide", "2026-03-08", "2026-03-08",
     "Kestrel Cloud core platform", "exporting workspace data", "Product Manager", "Product team", "core platform", "the help centre",
     ["Overview", "Running an export", "Export formats", "Delivery and security", "Troubleshooting"]),
    ("74-workspace-administration-guide", "UG-ADMIN", "Workspace Administration Guide", "2026-03-26", "2026-03-26",
     "Kestrel Cloud core platform", "administering a workspace", "Product Manager", "Product team", "core platform", "the help centre",
     ["Overview", "Members and roles", "Workspace settings", "Audit log", "Getting help"]),
    ("75-single-sign-on-configuration-guide", "UG-SSO", "Single Sign-On Configuration Guide", "2026-04-05", "2026-04-05",
     "Kestrel Cloud corporate applications", "configuring single sign-on", "IT Manager", "IT team", "identity provider", "the help centre",
     ["Overview", "Supported protocols", "Setting up a connection", "Testing the connection", "Troubleshooting"]),
    ("76-alert-runbook-high-error-rate", "RB-ALERT-ERR", "Alert Runbook: High Error Rate", "2026-04-14", "2026-04-14",
     "Kestrel Cloud production services", "responding to an error rate alert", "Platform Engineering Lead", "Platform Engineering team", "production services", "the paging tool",
     ["Purpose and scope", "Confirming the alert", "Immediate checks", "Mitigation", "Escalation and follow-up"]),
    ("77-alert-runbook-disk-saturation", "RB-ALERT-DISK", "Alert Runbook: Disk Saturation", "2026-04-22", "2026-04-22",
     "Kestrel Cloud production databases", "responding to a disk space alert", "Platform Engineering Lead", "Platform Engineering team", "production databases", "the paging tool",
     ["Purpose and scope", "Confirming the alert", "Immediate checks", "Clean-up and expansion", "Escalation and follow-up"]),
    ("78-patch-management-procedure", "PATCH-PROC", "Patch Management Procedure", "2026-05-05", "2026-05-05",
     "Kestrel Cloud servers and managed services", "patching", "Platform Engineering Lead", "Platform Engineering team", "production servers", "the patch tracker",
     ["Purpose and scope", "Patch sources and cadence", "Testing patches", "Deployment windows", "Verification and exceptions"]),
    ("79-endpoint-security-standard", "ENDPOINT", "Endpoint Security Standard", "2026-05-16", "2026-05-16",
     "Kestrel Cloud laptops and workstations", "endpoint protection", "IT Manager", "IT team", "company laptops", "the device management platform",
     ["Purpose and scope", "Baseline configuration", "Disk encryption", "Malware protection", "Compliance checks"]),
    ("80-mobile-device-standard", "MOBILE", "Mobile Device Standard", "2026-05-24", "2026-05-24",
     "Kestrel Cloud mobile devices", "mobile device use", "IT Manager", "IT team", "mobile devices", "the device management platform",
     ["Purpose and scope", "Approved use", "Screen lock and encryption", "Applications", "Lost or stolen devices"]),
    ("81-email-security-policy", "EMAIL-SEC", "Email Security Policy", "2026-06-01", "2026-06-01",
     "Kestrel Cloud email systems", "email security", "IT Manager", "IT team", "email systems", "the email gateway console",
     ["Purpose and scope", "Approved email services", "Phishing and suspicious messages", "Attachments and links", "Reporting"]),
    ("82-network-security-policy", "NET-POL", "Network Security Policy", "2026-06-12", "2026-06-12",
     "Kestrel Cloud production network", "network security", "Platform Engineering Lead", "Platform Engineering team", "production network", "the network console",
     ["Purpose and scope", "Network segmentation", "Remote access", "Firewall rules", "Monitoring and review"]),
    ("83-firewall-management-runbook", "RB-FIREWALL", "Firewall Management Runbook", "2026-06-24", "2026-06-24",
     "Kestrel Cloud production network", "firewall changes", "Platform Engineering Lead", "Platform Engineering team", "production network", "the change tracker",
     ["Purpose and scope", "Requesting a rule change", "Implementing a change", "Verification", "Periodic review"]),
    ("84-secrets-management-standard", "SECRETS", "Secrets Management Standard", "2026-07-06", "2026-07-06",
     "Kestrel Cloud production and corporate systems", "secrets management", "Security Lead", "Security team", "production systems", "the secrets manager",
     ["Purpose and scope", "What counts as a secret", "Storage and access", "Rotation", "Leak response"]),
    ("85-software-composition-analysis-procedure", "SCA-PROC", "Software Composition Analysis Procedure", "2026-07-18", "2026-07-18",
     "Kestrel Cloud application dependencies", "dependency scanning", "Engineering Manager", "Engineering team", "application dependencies", "the build pipeline",
     ["Purpose and scope", "Scanning in the build pipeline", "Severity thresholds", "Remediation", "Exceptions"]),
    ("86-open-source-software-policy", "OSS-POL", "Open Source Software Policy", "2026-07-25", "2026-07-25",
     "Kestrel Cloud engineering", "open source use", "Engineering Manager", "Engineering team", "codebase", "the code review system",
     ["Purpose and scope", "Approved licences", "Adding a dependency", "Contributing to open source", "Records"]),
    ("87-cloud-cost-management-guide", "COST-GUIDE", "Cloud Cost Management Guide", "2026-08-06", "2026-08-06",
     "Kestrel Cloud cloud accounts", "cloud cost management", "Finance Manager", "Finance team", "cloud accounts", "the cost dashboard",
     ["Purpose and scope", "Budgets and alerts", "Tagging", "Monthly review", "Forecasting"]),
    ("88-analytics-metrics-glossary", "METRICS-GLOSS", "Analytics Metrics Glossary", "2026-08-14", "2026-08-14",
     "Kestrel Cloud core platform", "metric definitions", "Product Manager", "Product team", "core platform", "the metrics catalogue",
     ["Purpose and scope", "Usage metrics", "Reliability metrics", "Support metrics", "How definitions change"]),
    ("89-customer-communication-policy", "COMMS-POL", "Customer Communication Policy", "2026-08-20", "2026-08-20",
     "Kestrel Cloud customer communications", "customer communications", "Customer Success Lead", "Customer Success team", "customer communications", "the status page",
     ["Purpose and scope", "Routine communications", "Service status updates", "Security and privacy communications", "Approval and review"]),
    ("90-escalation-matrix", "ESC-MATRIX", "Escalation Matrix", "2026-08-26", "2026-08-26",
     "Kestrel Cloud support and engineering", "escalation paths", "Support Manager", "Support team", "support desk", "the support platform",
     ["Purpose and scope", "Support escalations", "Engineering escalations", "Executive escalation", "Review"]),
    ("91-data-import-and-connector-guide", "UG-CONNECT", "Data Import and Connector Guide", "2026-09-04", "2026-09-04",
     "Kestrel Cloud core platform", "connecting data sources", "Product Manager", "Product team", "core platform", "the help centre",
     ["Overview", "Supported sources", "Creating a connection", "Refreshing data", "Troubleshooting"]),
    ("92-report-scheduling-guide", "UG-SCHED", "Report Scheduling Guide", "2026-09-12", "2026-09-12",
     "Kestrel Cloud core platform", "scheduling reports", "Product Manager", "Product team", "core platform", "the help centre",
     ["Overview", "Creating a schedule", "Delivery options", "Managing schedules", "Troubleshooting"]),
    ("93-quarterly-security-metrics-report-q3-2026", "METRICS-Q3", "Quarterly Security Metrics Report Q3 2026", "2026-10-08", "2026-10-08",
     "Kestrel Cloud security programme", "security metrics for Q3 2026", "Security Lead", "Security team", "security programme", "the metrics dashboard",
     ["Scope", "Access and identity metrics", "Vulnerability metrics", "Training and awareness", "Incidents and actions"]),
    ("94-quarterly-security-metrics-report-q2-2026", "METRICS-Q2", "Quarterly Security Metrics Report Q2 2026", "2026-07-08", "2026-07-08",
     "Kestrel Cloud security programme", "security metrics for Q2 2026", "Security Lead", "Security team", "security programme", "the metrics dashboard",
     ["Scope", "Access and identity metrics", "Vulnerability metrics", "Training and awareness", "Incidents and actions"]),
    ("95-architecture-overview-data-pipeline", "ARCH-PIPE", "Architecture Overview: Data Pipeline", "2026-10-12", "2026-10-12",
     "Kestrel Cloud core platform", "the data pipeline architecture", "Platform Engineering Lead", "Platform Engineering team", "data pipeline", "the architecture repository",
     ["Overview", "Ingestion", "Processing and storage", "Scheduling and retries", "Operational ownership"]),
    ("96-architecture-overview-identity-and-sso", "ARCH-SSO", "Architecture Overview: Identity and Single Sign-On", "2026-10-20", "2026-10-20",
     "Kestrel Cloud identity services", "identity and single sign-on", "Platform Engineering Lead", "Platform Engineering team", "identity services", "the architecture repository",
     ["Overview", "Identity provider", "Session management", "Directory sync", "Operational ownership"]),
    ("97-training-module-handling-customer-data", "TRN-DATA", "Training Module: Handling Customer Data", "2026-11-02", "2026-11-02",
     "Kestrel Cloud staff", "handling customer data", "Security and Privacy Lead", "Security and Privacy team", "training programme", "the learning management system",
     ["Learning objectives", "What counts as customer data", "Everyday handling rules", "AI tools and customer data", "Where to ask for help"]),
    ("98-training-module-phishing-awareness", "TRN-PHISH", "Training Module: Phishing Awareness", "2026-11-08", "2026-11-08",
     "Kestrel Cloud staff", "recognising phishing", "Security Lead", "Security team", "training programme", "the learning management system",
     ["Learning objectives", "Common phishing signs", "Reporting a suspicious message", "If you clicked", "Annual refresher"]),
    ("99-office-access-and-visitor-log-procedure", "OFFICE-ACCESS", "Office Access and Visitor Log Procedure", "2026-11-12", "2026-11-12",
     "Kestrel Cloud office", "office access and visitors", "Operations Manager", "Operations team", "office", "the facilities register",
     ["Purpose and scope", "Staff access", "Visitors", "Contractors", "Records"]),
    ("100-vendor-questionnaire-guide", "VSQ-GUIDE", "Vendor Security Questionnaire Guide", "2026-11-18", "2026-11-18",
     "Kestrel Cloud customer questionnaires", "answering customer questionnaires", "Compliance Manager", "Compliance team", "questionnaire process", "the questionnaire tracker",
     ["Purpose and scope", "Who answers questionnaires", "Finding the evidence", "When to route to a human", "Keeping answers consistent"]),
]

EXTRA_PARAS = {
    "runbook": [
        "Use the shared operations channel for coordination during the procedure so that responders and the {owner} see the same timeline. Do not improvise steps outside this runbook without agreement from the {owner}.",
        "The commands and console links referenced in this runbook are kept in the internal operations wiki. The {team} checks that the links still resolve during the quarterly runbook review.",
    ],
    "hr": [
        "Employees who need an adjustment or accommodation should speak to their manager or directly to the {owner}. Requests are handled individually and reviewed regularly with the employee.",
        "This document is a summary for day-to-day guidance and does not replace local employment law or an individual's contract. Where the two differ, the contract and applicable law take precedence.",
    ],
    "product": [
        "Screens and labels in the {system} may change as the product improves. If the interface does not match this guide, use the in-product help or contact the support team for the current steps.",
        "Customers can export their own workspace data at any time from workspace settings. Exports include the records the customer created and are provided in a commonly used file format.",
    ],
    "access": [
        "Emergency access for the {system} follows the same approval and review rules as ordinary access. The {owner} reviews emergency grants within two business days to confirm they were justified and time-limited.",
    ],
    "incident": [
        "The {team} keeps an incident contact card for the {owner} and for Legal so that the right people can be reached outside working hours. The card is reviewed each quarter.",
    ],
    "vendor": [
        "Suppliers must tell the {owner} about any material change to their security posture or sub-processors without undue delay so that the due-diligence record can be updated.",
    ],
    "crypto": [
        "Certificates for public endpoints are issued by a recognised certificate authority and renewed before expiry. The {team} monitors expiry dates in {tool} and raises an alert thirty days before a certificate expires.",
    ],
    "logging": [
        "Time stamps across {system} components are synchronised to a common time source so that events from different services can be correlated during investigations.",
    ],
    "backup": [
        "Restore access is restricted to the {team} and requires a second approver for production restores. Each restore is recorded in {tool} with the ticket reference and the data verified.",
    ],
    "change": [
        "Every change to the {system} has a named owner who is responsible for testing, deployment, and the first hour of monitoring. The owner stays available until the change is confirmed stable or rolled back.",
        "Configuration for the {system} is kept in version control so that every change can be reviewed and reversed. Manual edits made directly in production are treated as emergency changes and documented afterwards.",
        "The {team} publishes a weekly change calendar so that support and on-call staff know which changes are planned. Conflicts between changes are resolved by the {owner} before deployment.",
    ],
}

SUPERSEDED = (
    "This is an archived version of the document, kept for reference only. It was superseded on the date shown "
    "in the document header and must not be relied on for current practice; the current version on the policy "
    "index takes its place."
)


GENERIC = [
    "The {owner} answers questions about how this document applies in practice and records decisions that set a precedent so that similar cases are handled consistently.",
    "Staff can raise a concern about how this document is applied with the {owner} or, if they prefer, through the confidential reporting channel described in the Code of Conduct.",
    "This document is published on the internal policy index. The {team} removes outdated copies from shared drives when a new version is published so that staff work from one current text.",
    "Changes to this document follow the policy change process: the {owner} drafts the change, the {team} reviews it, and the approved version is announced in the monthly company update.",
    "When a new system or supplier is introduced in the {scope}, the {owner} checks within thirty days whether this document needs to be updated to cover it.",
    "The {team} keeps a short summary of this document for onboarding sessions. The summary points to the full text and does not replace it.",
    "Metrics about this process are included in the quarterly report to the Security Steering Committee. The committee may ask the {owner} for a deeper review of any trend.",
    "Any member of staff who is unsure whether an action is allowed under this document should ask the {owner} before acting rather than afterwards.",
    "The {owner} confirms once a year that the tools named in this document ({tool}) are still the systems of record for this process, and corrects the text where they are not.",
    "Training material for this document is reviewed at the same time as the document itself, so that staff are taught the current practice rather than an earlier version.",
    "The {team} keeps a list of open actions arising from reviews of this document in {tool}. Actions stay open until the {owner} confirms the change has been made.",
    "Feedback on this document can be sent to the {team} at any time. The {owner} considers feedback at the annual review and records the outcome.",
]


def _kind_for(doc_id, topic, headings):
    if doc_id.startswith(("RB-", "ONCALL")) or doc_id == "RB-ALERT-ERR" or doc_id == "RB-ALERT-DISK":
        return "runbook"
    if any(k in doc_id for k in ("EMP-HB", "COC", "RECRUIT", "OFFBOARD", "PERF", "EXP", "TRAVEL", "TRAIN-POL", "HR-SEC", "OFFICE", "ONBOARD", "BYOD")):
        return "hr"
    if any(k in doc_id for k in ("UG-", "FAQ", "CUST-ONB", "RELNOTES", "WHITEPAPER", "SVC-CAT", "METRICS-GLOSS")):
        return "product"
    if any(k in doc_id for k in ("ENC-STD", "RB-KEYS", "PWD-STD")):
        return "crypto"
    if any(k in doc_id for k in ("LOG-STD", "MON-GUIDE")):
        return "logging"
    if any(k in doc_id for k in ("BACKUP", "DR-", "RB-DBFAIL")):
        return "backup"
    if any(k in doc_id for k in ("CHG-POL", "SDL", "RB-RELEASE", "ADR-")):
        return "change"
    if any(k in doc_id for k in ("VM-POL", "SUP-CHK", "SUBPROC")) or doc_id == "PROC":
        return "vendor"
    if any(k in doc_id for k in ("IR-PLAN", "VULN-POL", "PT-2026", "INC-SUM", "QVR-")):
        return "incident"
    if any(k in doc_id for k in ("RB-ACCESS", "QAR-", "PWD-STD", "HR-SEC")) or "access" in topic:
        return "access"
    if any(k in doc_id for k in ("DSR-", "ROPA", "REC-MGMT", "RET-SCHED", "SUBPROC-LOG", "COMMS-POL", "MKT-CLAIMS", "DATA-CLASS", "GENAI-AUP", "AUP")):
        return "privacy"
    if any(k in doc_id for k in ("RISK-", "IA-2026", "SSC-", "METRICS-", "CAP-", "COST-", "ESC-", "VSQ-", "SVC-CAT", "SUP-HB")):
        return "governance"
    return "change"


def build_paragraphs(spec, rng):
    (stem, doc_id, title, date, reviewed, scope, topic, owner, team, system, tool, headings) = spec
    fields = {"topic": topic, "scope": scope, "owner": owner, "team": team, "system": system, "tool": tool, "doc": title}
    kind = _kind_for(doc_id, topic, headings)
    pool = list(TOPICS.get(kind, TOPICS["change"])) + list(EXTRA_PARAS.get(kind, []))
    rng.shuffle(pool)
    used: set[str] = set()

    def take(n):
        out = []
        for source in (pool, GENERIC):
            for para in source:
                if len(out) >= n:
                    return out
                if para not in used:
                    used.add(para)
                    out.append(para.format(**fields))
        return out

    sections = []
    for idx, heading in enumerate(headings):
        paras = []
        if "superseded" in heading.lower():
            paras.append(SUPERSEDED)
            paras.append(rng.choice(OWNER).format(**fields))
        elif idx == 0:
            if kind == "product":
                paras.append(f"This guide explains how to use the {system}. It is written for {scope} and covers the main screens, common tasks, and where to find more detail.")
                paras.append(rng.choice(SCOPE).format(**fields))
            elif kind == "runbook":
                paras.append(rng.choice(TOPICS["runbook"]).format(**fields))
                paras.append(rng.choice(SCOPE).format(**fields))
            else:
                paras.append(rng.choice(OPENERS).format(**fields))
                paras.append(rng.choice(SCOPE).format(**fields))
        else:
            paras.extend(take(3))
            last = idx == len(headings) - 1
            if kind in ("product", "runbook"):
                if last:
                    paras.append(rng.choice(EXTRA_PARAS[kind]).format(**fields))
                elif idx == 1:
                    paras.append(rng.choice(OWNER).format(**fields))
            else:
                if last:
                    paras.append(rng.choice(EXCEPTIONS).format(**fields))
                    paras.append(rng.choice(RECORDS).format(**fields))
                elif idx == 1:
                    paras.append(rng.choice(OWNER).format(**fields))
                elif idx == 2:
                    paras.append(rng.choice(REVIEW).format(**fields))
                elif idx == 3:
                    paras.append(rng.choice(TRAINING).format(**fields))
        sections.append((heading, paras))
    return sections


def write_doc(path: Path, spec, sections):
    stem, doc_id, title, date, reviewed, scope = spec[:6]
    lines = ["---", f"doc_id: {doc_id}", f"title: {title}", f"date: {date}",
             f"last_reviewed: {reviewed}", f"scope: {scope}", "---"]
    for n, (heading, paras) in enumerate(sections, 1):
        lines.append(f"## §{n} {heading}")
        lines.append("\n\n".join(paras))
        lines.append("")
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def main():
    docs_dir = DST / "docs"
    if docs_dir.exists():
        shutil.rmtree(docs_dir)
    docs_dir.mkdir(parents=True, exist_ok=True)
    for src in sorted((SRC / "docs").glob("*.md")):
        shutil.copyfile(src, docs_dir / src.name)
    for name in ("iam-config-export.json", "prior-answers.json", "questionnaire.json", "answer_key.json", "TRAPS.md"):
        shutil.copyfile(SRC / name, DST / name)
    for spec in SPECS:
        rng = random.Random(spec[1])
        sections = build_paragraphs(spec, rng)
        write_doc(docs_dir / f"{spec[0]}.md", spec, sections)
    total = sum(len(p.read_text(encoding="utf-8")) for p in docs_dir.glob("*.md"))
    print(f"{len(list(docs_dir.glob('*.md')))} docs, {total} chars in docs")


if __name__ == "__main__":
    main()
