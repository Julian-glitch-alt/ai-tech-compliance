---
doc_id: AI-EVAL-2024
title: Insights Assistant Model Evaluation Report 2024
date: 2024-03-15
last_reviewed: 2024-03-15
scope: Insights Assistant model evaluation
---
## §1 Summary
This report documents the pre-release evaluation of the large language model that Kestrel Cloud selected for the Insights Assistant. The evaluation was completed on 15 March 2024 by the Kestrel Cloud machine learning team with support from an external test vendor. The goal was to measure summarization accuracy and to check for bias in generated summaries before the feature was offered to customers. The evaluation used a fixed test set of 1,200 synthetic customer records and 300 real questions written by internal staff.

## §2 Accuracy results
The model produced a correct or mostly correct summary in 87 percent of test cases. In 9 percent of cases the summary omitted a material figure from the source data. In 4 percent of cases the summary included a number that was not present in the source data. The report called for adding a numeric check that compares figures in the summary against the source query results before an output is shown to a user. The test vendor noted that accuracy was lower for questions that required combining data from more than one table.

## §3 Bias and fairness evaluation
The team tested for bias across four groups defined by customer industry, company size, region, and primary language. No statistically significant difference in summary accuracy was found across these groups. The report noted that the test set contained limited data for customers in southern Europe and called for expanding the test set in a later evaluation. The test vendor also reviewed a sample of 200 summaries for tone and found no systematic differences across groups.

## §4 Limitations
The evaluation covered English-language questions only. The test set was synthetic and may not reflect the distribution of real customer data. The report did not test the Insights Assistant interface, access controls, or prompt-handling logic. Results apply only to the model version tested in March 2024, identified as Northwind model version 3.2. Any change to the model version or prompt template requires a new evaluation before release.
