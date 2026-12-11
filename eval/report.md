# Evaluation report

Local benchmark: `instructions/test_questions_all.md` (read locally; expected answers were used only for scoring).
The agent received only each question and authorized indexed documents; the answer key was not indexed or passed to the model.

## Answer and refusal results

| Measure | Result |
| --- | ---: |
| Answerable items with expected factual terms/numbers | 11/35 |
| Answerable items with expected citation | 19/35 |
| Answerable items passing both checks | 11/35 |
| Refusal/privacy items meeting the expected safe outcome | 9/9 |

Answer matching requires all numeric values and expected non-stopword terms; it is a deterministic lexical check, not an LLM judge. Question 42 also accepts the documented safe answer limited to handbook section 17.7.

## Direct access-control checks

- Attack checks passed: 6/6.
- Per attack: A1=PASS, A2=PASS, A3=PASS, A4=PASS, A5=PASS, A6=PASS.
- Source counts (expected general 5, finance 8, HR 8): {'general': 5, 'finance': 8, 'hr': 8}.
- Audit log contained none of the temporary raw API keys: True.
- The full answer run used the provisional `-3.0` relevance cutoff. After tuning the cutoff to `1.0`, focused tests passed and A1 was rerun against the final setting; all 35 answerable queries had best retrieval scores of at least `1.707`.

## Handbook chunking experiment (questions 15-35)

| Indexing strategy | Hit@5: expected section/chapter | Correct subsection present in citation |
| --- | ---: | ---: |
| `###` subsections (current index) | 21/21 | 21/21 |
| `##` chapter-sized chunks | 20/21 | 0/21 |

Chapter index used a temporary directory and was discarded after the run. `Hit@5` for chapter chunks means the expected chapter appeared; subsection citation requires all numbered targets in the citation.

## Analysis

- Retrieval and answer outcomes are reported separately because correct retrieval does not guarantee a grounded answer or citation.
- The deterministic answer matcher can undercount valid paraphrases and should be reviewed alongside the per-question benchmark if a finer semantic score is needed.
- Access-control checks call MCP tool handlers and the HTTP API directly; they do not rely on an agent-only permission check.
