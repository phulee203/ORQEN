# Invoice rounding demo

This fixture intentionally contains a bug. The specification requires summing decimal inputs and rounding the final total to two places using ROUND_HALF_UP. The current implementation uses the default rounding mode.

Ask Codex in a copy of this folder

> Fix the invoice rounding bug and run the regression tests.

Run python -m unittest discover -v before and after the task. One test is expected to fail initially. The demo is not evidence of comparative token savings.

Keep the original fixture unchanged when recording a demo. Use a fresh copy for each variant and preserve the same test suite.
