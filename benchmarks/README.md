# Benchmark status

No reproducible latency, throughput, or independent accuracy benchmark harness is implemented. The fixed 60-case regression suite in `tests/unit/test_labelled_case_evaluation.py` checks labelled verdicts, required policy findings, and evidence turns; it is not a performance benchmark or an independent holdout.

Do not infer production capacity or language parity from the regression suite. Record runtime environment and methodology if a benchmark harness is added later.
