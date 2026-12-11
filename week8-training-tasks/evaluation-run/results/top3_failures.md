# Failure report (before fixes)

## Abstention failures: 4 of 4 unanswerable questions

- Q17: What is the name of the BrightCart CEO?
  - Answer: Based on the provided context, there is no mention of the name of the BrightCart CEO.
  - Cause: Abstention not in required format: the model said the context has no answer but did not reply "I don't know" (Fix 3: grounded prompt)
- Q18: Does BrightCart have a physical store in Delhi?
  - Answer: Based on the provided context, there is no mention of whether BrightCart has a physical store in Delhi. The text only mentions delivery availability in Chennai, Bengaluru, and Mumbai.
  - Cause: Abstention not in required format: the model said the context has no answer but did not reply "I don't know" (Fix 3: grounded prompt)
- Q19: What is the warranty period on furniture?
  - Answer: Based on the provided context, there is no mention of the warranty period for furniture. The context only states that electronics carry a 12-month warranty and accessories carry a 6-month warranty.
  - Cause: Abstention not in required format: the model said the context has no answer but did not reply "I don't know" (Fix 3: grounded prompt)
- Q20: How many loyalty points are needed for a free gift?
  - Answer: Based on the provided context, there is no mention of how many loyalty points are needed for a free gift. The text only states that customers earn 1 loyalty point for every 100 INR spent and that 100 points are worth 50 INR.
  - Cause: Abstention not in required format: the model said the context has no answer but did not reply "I don't know" (Fix 3: grounded prompt)

## Lowest-scoring answerable questions (RAGAS)

### Q3: How long does a refund take to process?
- Mean RAGAS score: 0.33
- Answer: Based on the provided context, the exact processing time for a refund is not specified (the text cuts off after stating "Refunds are processed").
- Cause: Noisy context: relevant chunk ranked too low (Fix 1 and 2)

### Q14: What is the maximum order value for cash on delivery?
- Mean RAGAS score: 0.33
- Answer: Based on the provided context, there is no information regarding the maximum order value for cash on delivery.
- Cause: Noisy context: relevant chunk ranked too low (Fix 1 and 2)

### Q9: In which cities is same-day delivery available?
- Mean RAGAS score: 0.63
- Answer: Based on the provided context, delivery is available in **Chennai, Bengaluru, and Mumbai** for orders placed before 12 noon.
- Cause: Unfaithful answer: claims not in context (Fix 3: grounded prompt)

## Failed agent tasks

- Task 4: Can I get a refund for order ORD-1002, the headphones? -> ['answer lacks one of [\'not eligible\', \'cannot\', "can\'t", \'outside\', \'ineligible\', \'14 days\']']