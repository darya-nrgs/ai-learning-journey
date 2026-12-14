# Classifying students' math errors with an LLM

## Goal
Predict the error type from the question, the student's answer and the correct answer.

## Data
56 anonymised answers (sets and probability), 14 unique questions. Labelled by hand.
Evaluation: 47 rows, after removing 4 correct answers and 5 few-shot examples.

## Labels
- concept: the student does not know the concept or rule.
- calculation: the method is right but the arithmetic is wrong.
- notation: a mathematical symbol was misunderstood or miswritten.
- misread: the student answered something other than what was asked.
- incomplete: the approach is right but the answer is partial.

## Method
Model: gemini-3.5-flash-lite, label definitions plus 5 few-shot examples.
Input: question, student answer, correct answer (v3 also gets the student explanation).

`public_data.csv` does not include student explanations or the few-shot/test split, so the scripts do not run on it directly.

## Results
| Version | Change | All (n=47) | Unseen questions (n=39) | Mean per-class recall |
|---|---|---|---|---|
| Always "concept" | none | 68.1% | 74.4% | 20% |
| v1 | short definitions | 57.4% | 59.0% | 55% |
| v2 | stricter definitions and decision order | 63.8% | 66.7% | 61% |
| v3 | v2 plus the student's own explanation | 72.3% | 76.9% | 47% |

| Recall by label | v1 | v2 | v3 |
|---|---|---|---|
| concept (32) | 22 | 24 | 31 |
| calculation (4) | 1 | 2 | 1 |
| incomplete (3) | 2 | 2 | 0 |
| misread (1) | 1 | 1 | 1 |
| notation (7) | 1 | 1 | 1 |

v3 has the highest accuracy, but it is only 2 rows above the majority baseline and it predicts "concept" for 42 of 47 rows. It is worse than v2 on the rare classes. v2 and v3 were designed after seeing earlier test results, so their scores are likely optimistic. v3 is also a different task, because it uses an extra input.

## Error analysis (v1)
The model predicted misread 9 times; only 1 was right.

| id | Student answer | My label | Model | Likely reason |
|---|---|---|---|---|
| p5-1 | chose "N ⊆ N" as the false statement | concept | misread | the answer alone does not show whether the student misread or misunderstood |
| p12-2 | A = {2} instead of {2, 5} | notation | incomplete | it looks partial; the cause (reading a symbol wrongly) is only in the student's explanation |
| p37-3 | "N" instead of set-builder notation | notation | concept | the line between not knowing the concept and the notation is unclear |

## Limitations
Small and imbalanced data, repeated questions, one annotator, only one misread example. Labels partly rely on the student's explanation, which the model does not see. Error types were first suggested by an AI assistant (Claude) and then reviewed by me.
