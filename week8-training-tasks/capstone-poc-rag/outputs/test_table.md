# 10-Question Test Table


## With reranker: 10/10 passed

| # | Question | Expected | Actual answer | Sources | Result |
|---|----------|----------|---------------|---------|--------|
| 1 | Can I get a full refund on an annual plan if I ask within 30 days? | Yes, full refund within 30 days of purchase | Yes, annual plan customers get a full refund if they request it within 30 days of purchase [1]. | refund_policy.md p.1; security_policy.md p.1; sla_policy.md p.1; support_faq.txt p.1 | PASS |
| 2 | How much refund do I get on an annual plan after 45 days? | Prorated for unused full months (day 31 to 90) | Between day 31 and day 90, the refund for an annual plan is prorated for the unused full months of the plan [1]. | pricing_plans.md p.1; refund_policy.md p.1; sla_policy.md p.1; support_faq.txt p.1 | PASS |
| 3 | How long does a refund take to reach me? | 5 to 7 business days to the original payment method | Refunds are returned to the original payment method within 5 to 7 business days [1]. | refund_policy.md p.1; security_policy.md p.1; sla_policy.md p.1; support_faq.txt p.1 | PASS |
| 4 | How many users and how much storage does the Pro plan include? | 15 users and 100 GB | The Pro plan includes 15 users and 100 GB of storage [1]. | pricing_plans.md p.1; refund_policy.md p.1; security_policy.md p.1; sla_policy.md p.1; support_faq.txt p.1 | PASS |
| 5 | What uptime does Acme Cloud commit to for the Enterprise plan? | 99.95 percent | Acme Cloud commits to a 99.95 percent monthly uptime for the Enterprise plan [1]. | pricing_plans.md p.1; refund_policy.md p.1; security_policy.md p.1; sla_policy.md p.1; support_faq.txt p.1 | PASS |
| 6 | What service credit do I get if uptime drops below 99.0 percent? | 25 percent of the monthly fee | If uptime falls below 99.0 percent, the credit is 25 percent of the monthly fee [1]. | pricing_plans.md p.1; refund_policy.md p.1; sla_policy.md p.1; support_faq.txt p.1 | PASS |
| 7 | How long is the password reset link valid? | 30 minutes | The reset link expires after 30 minutes [1]. | refund_policy.md p.1; security_policy.md p.1; sla_policy.md p.1; support_faq.txt p.1 | PASS |
| 8 | How quickly will Acme Cloud tell me about a data breach? | Within 72 hours | Acme Cloud notifies affected customers of a confirmed data breach within 72 hours [1]. | pricing_plans.md p.1; refund_policy.md p.1; security_policy.md p.1; sla_policy.md p.1; support_faq.txt p.1 | PASS |
| 9 | Does Acme Cloud offer a lifetime license? | I don't know (not in documents) | I don't know based on the provided documents. | - | PASS |
| 10 | Who is the CEO of Acme Cloud? | I don't know (not in documents) | I don't know based on the provided documents. | - | PASS |

**Failures / notes:** (fill in: wrong chunk retrieved, missing source, hallucination, etc.)


## Without reranker: 10/10 passed

| # | Question | Expected | Actual answer | Sources | Result |
|---|----------|----------|---------------|---------|--------|
| 1 | Can I get a full refund on an annual plan if I ask within 30 days? | Yes, full refund within 30 days of purchase | Yes, annual plan customers get a full refund if they request it within 30 days of purchase [1]. | pricing_plans.md p.1; refund_policy.md p.1; sla_policy.md p.1; support_faq.txt p.1 | PASS |
| 2 | How much refund do I get on an annual plan after 45 days? | Prorated for unused full months (day 31 to 90) | Between day 31 and day 90, the refund for an annual plan is prorated for the unused full months of the plan [1]. | pricing_plans.md p.1; refund_policy.md p.1; sla_policy.md p.1; support_faq.txt p.1 | PASS |
| 3 | How long does a refund take to reach me? | 5 to 7 business days to the original payment method | Refunds are returned to the original payment method within 5 to 7 business days [1]. | refund_policy.md p.1; security_policy.md p.1; sla_policy.md p.1; support_faq.txt p.1 | PASS |
| 4 | How many users and how much storage does the Pro plan include? | 15 users and 100 GB | The Pro plan includes 15 users and 100 GB of storage [1]. | pricing_plans.md p.1; refund_policy.md p.1; security_policy.md p.1; sla_policy.md p.1; support_faq.txt p.1 | PASS |
| 5 | What uptime does Acme Cloud commit to for the Enterprise plan? | 99.95 percent | Acme Cloud commits to a 99.95 percent monthly uptime for the Enterprise plan [1]. | pricing_plans.md p.1; refund_policy.md p.1; security_policy.md p.1; sla_policy.md p.1; support_faq.txt p.1 | PASS |
| 6 | What service credit do I get if uptime drops below 99.0 percent? | 25 percent of the monthly fee | If uptime falls below 99.0 percent, the credit is 25 percent of the monthly fee [1]. | pricing_plans.md p.1; refund_policy.md p.1; sla_policy.md p.1; support_faq.txt p.1 | PASS |
| 7 | How long is the password reset link valid? | 30 minutes | The password reset link expires after 30 minutes [1]. | refund_policy.md p.1; security_policy.md p.1; sla_policy.md p.1; support_faq.txt p.1 | PASS |
| 8 | How quickly will Acme Cloud tell me about a data breach? | Within 72 hours | Acme Cloud notifies affected customers of a confirmed data breach within 72 hours [1]. | pricing_plans.md p.1; refund_policy.md p.1; security_policy.md p.1; sla_policy.md p.1; support_faq.txt p.1 | PASS |
| 9 | Does Acme Cloud offer a lifetime license? | I don't know (not in documents) | I don't know based on the provided documents. | - | PASS |
| 10 | Who is the CEO of Acme Cloud? | I don't know (not in documents) | I don't know based on the provided documents. | - | PASS |

**Failures / notes:** (fill in: wrong chunk retrieved, missing source, hallucination, etc.)
