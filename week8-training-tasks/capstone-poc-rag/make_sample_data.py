import json
from pathlib import Path

docs = Path("data/client_docs")
docs.mkdir(parents=True, exist_ok=True)
Path("tests").mkdir(exist_ok=True)

FILES = {}

FILES["refund_policy.md"] = """# Acme Cloud Refund Policy

## Monthly plans
Monthly plan customers can request a refund within 7 days of their first payment.
Only the first month is refundable. Renewal payments are not refundable.

## Annual plans
Annual plan customers get a full refund if they request it within 30 days of purchase.
Between day 31 and day 90, the refund is prorated for the unused full months of the plan.
After 90 days, annual plans are not eligible for a refund.

## How refunds are processed
Refunds are returned to the original payment method within 5 to 7 business days.
To request a refund, submit a request in the Support Portal or email refunds@acmecloud.example.com
and include your order ID.

## Non-refundable items
Onboarding fees, setup fees and SMS credit add-ons are non-refundable.
"""

FILES["pricing_plans.md"] = """# Acme Cloud Pricing Plans

## Starter
Starter costs $19 per month. It includes 3 users and 5 GB of storage.

## Pro
Pro costs $49 per month. It includes 15 users and 100 GB of storage.

## Enterprise
Enterprise has custom pricing. It includes unlimited users, SSO (single sign-on)
and a dedicated account manager.

## Discounts and trial
Annual billing gives a 20 percent discount compared to monthly billing.
Every new account gets a 14-day free trial. No credit card is required for the trial.
"""

FILES["sla_policy.md"] = """# Acme Cloud Service Level Agreement (SLA)

## Uptime commitment
Starter plan: 99.5 percent monthly uptime.
Pro plan: 99.9 percent monthly uptime.
Enterprise plan: 99.95 percent monthly uptime.

## Support response times
Starter: first response within 48 hours by email.
Pro: first response within 8 business hours.
Enterprise: first response within 1 hour, 24 hours a day, for critical issues.

## Service credits
If monthly uptime falls below the committed level, the customer receives a credit of
10 percent of the monthly fee. If uptime falls below 99.0 percent, the credit is 25 percent
of the monthly fee. Credit requests must be submitted within 30 days of the incident.
"""

FILES["security_policy.md"] = """# Acme Cloud Security Policy

## Data protection
Customer data is encrypted with AES-256 at rest and with TLS 1.2 or higher in transit.
Daily backups are kept for 35 days.

## Access control
Passwords must be at least 12 characters long.
Multi-factor authentication (MFA) is mandatory for all administrator accounts.

## Hosting and compliance
Data is hosted in the Mumbai and Frankfurt regions. Acme Cloud holds a SOC 2 Type II report.

## Incident handling
Acme Cloud notifies affected customers of a confirmed data breach within 72 hours.
"""

FILES["support_faq.txt"] = """Acme Cloud Support FAQ

How do I reset my password?
Go to Settings, then Security, then Reset Password. The reset link expires after 30 minutes.

What happens after too many failed logins?
After 5 failed login attempts the account is locked for 15 minutes.

How do I export my data?
Go to Settings, then Data, then Export. You can choose CSV or JSON.
The export file is ready within 24 hours.

How do I cancel my subscription?
Go to Billing, then Cancel Subscription. Access continues until the end of the paid billing period.

How do I change my plan?
Upgrades take effect immediately. Downgrades take effect at the start of the next billing cycle.

What are the support hours?
Support is available Monday to Friday, 9 am to 6 pm IST, through the Support Portal and email.
"""

for name, text in FILES.items():
    (docs / name).write_text(text, encoding="utf-8")

questions = [
    {"q": "Can I get a full refund on an annual plan if I ask within 30 days?",
     "expected": "Yes, full refund within 30 days of purchase", "in_docs": True},
    {"q": "How much refund do I get on an annual plan after 45 days?",
     "expected": "Prorated for unused full months (day 31 to 90)", "in_docs": True},
    {"q": "How long does a refund take to reach me?",
     "expected": "5 to 7 business days to the original payment method", "in_docs": True},
    {"q": "How many users and how much storage does the Pro plan include?",
     "expected": "15 users and 100 GB", "in_docs": True},
    {"q": "What uptime does Acme Cloud commit to for the Enterprise plan?",
     "expected": "99.95 percent", "in_docs": True},
    {"q": "What service credit do I get if uptime drops below 99.0 percent?",
     "expected": "25 percent of the monthly fee", "in_docs": True},
    {"q": "How long is the password reset link valid?",
     "expected": "30 minutes", "in_docs": True},
    {"q": "How quickly will Acme Cloud tell me about a data breach?",
     "expected": "Within 72 hours", "in_docs": True},
    {"q": "Does Acme Cloud offer a lifetime license?",
     "expected": "I don't know (not in documents)", "in_docs": False},
    {"q": "Who is the CEO of Acme Cloud?",
     "expected": "I don't know (not in documents)", "in_docs": False},
]
Path("tests/questions.json").write_text(json.dumps(questions, indent=2), encoding="utf-8")
print("Created", len(FILES), "documents and", len(questions), "questions")