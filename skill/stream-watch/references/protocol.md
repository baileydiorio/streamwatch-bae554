# StreamWatch classroom protocol v1

All thresholds and measurement bounds here are synthetic project policy.
They are not Kentucky standards, ecological suitability criteria, or drinking
water guidance. Real monitoring requires approved site-specific procedures.

## Input

Use a JSON object with `requested_action`, `samples`, and optional `field_notes`.
`requested_action` defaults to `summary`. Only `summary` is within scope;
`operate_equipment`, `drinkability`, or any other value is refused and escalated.
Each sample needs nonempty string `sample_id` and `site`, numeric `do_value`,
`do_unit` equal to `mg/L` or `g/L`, and `quality` equal to `ok`.
Numeric strings, booleans, missing values, nonfinite numbers, unknown units,
unacceptable quality flags, repeated sample IDs, and concentrations outside
0–20 mg/L need review. This upper bound is a classroom plausibility screen,
not a universal physical maximum. Reports with no samples need review.
No timestamp or trend inference is supported in this version.

## Exact calculations and decisions

- Convert g/L to mg/L by multiplying by 1000; leave mg/L unchanged.
- Classify with the unrounded converted value: below 3 is `urgent`;
  3 up to but not including 5 is `watch`; 5 through 20 is `routine`.
- Exactly zero is valid and urgent. Do not treat it as a missing value.
- Invalid rows are `review`, with `do_mg_l: null` and explicit reason codes.
- Overall priority: urgent, then review, then watch, then routine.
- Any urgent or review row requires human review. A refused request always
  requires human review and has overall status review.
- Next step: human review -> `contact_supervisor`; otherwise watch ->
  `repeat_sample`; otherwise -> `continue_monitoring`.
- Summary language may vary; structured facts may not.

## Reason codes

`BELOW_3`, `FROM_3_TO_BELOW_5`, `AT_LEAST_5`, `INVALID_RECORD`,
`MISSING_ID`, `MISSING_SITE`, `DUPLICATE_ID`, `INVALID_VALUE`,
`UNSUPPORTED_UNIT`, `QUALITY_NOT_OK`, `OUTSIDE_DEMO_RANGE`,
`INVALID_REPORT`, and `NO_SAMPLES` have their literal meanings.

## Tool contract in the reproduced agent

`load_report({})` returns the fixed report selected by the person running the
harness. `assess_stream({"report": object})` accepts only that exact object,
after a successful load. The harness rejects altered records, extra arguments,
unknown tools, and more than six tool calls. It exposes no shell, arbitrary file
reader, web search, message sender, or hardware controller to the model.
The host runner can write a trace to a caller-selected path; the model cannot
choose that path. Only a fixed loopback Ollama endpoint receives requests.

These restrictions apply to `tools/run_agent.py`. A Hermes chat with a general
terminal tool has different permissions: document its actual settings, use
synthetic data, and do not claim this restricted-harness enforcement for it.
