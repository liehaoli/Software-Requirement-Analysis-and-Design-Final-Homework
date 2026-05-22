# Pure LLM Code Review

Review the canonical code review case below and return only JSON in this shape:

```json
{"findings":[{"finding_id":"F001","target_id":null,"file":"path/to/file.py","line":1,"category":"Robustness","severity":"medium","problem":"...","evidence":"...","suggested_fix":"...","suggested_test":"...","confidence":0.75}]}
```

Only use information present in the case. Every finding must include `file` and either `line` or `hunk_header`. Category must be one of: Functional Correctness, Testing, Robustness, Compatibility, Documentation, Design, Error Handling, Maintainability, Efficiency, Security. Use ASCII punctuation only.

{{canonical_case_sections}}
