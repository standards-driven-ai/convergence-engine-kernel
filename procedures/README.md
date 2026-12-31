# Procedures

The kernel's shared procedures, one YAML file each (kind `procedure`, `document-kinds.yaml`; `decision:2026-12-02-a-procedure-declares-steps-and-a-run-records-them`).

| Procedure | Runs when | Rules |
| --- | --- | --- |
| `procedure:answer-owed-closed-questions` | `engine-review closed-questions --session-id` leaves a standard module's closed questions owed to a review agent | `guideline:review-battery` § Standard Module Closed-Question Guardrails |
| `procedure:consideration` | Anyone asks for something to be considered or evaluated | `guideline:consideration` |
