# Contributing

1. Open an issue with expected and actual behavior. Report hardware, transport, Steam Input status and relevant action. Avoid story details.
2. Keep changes focused. Separate event detection, scheduling, binary serialization and launcher work. Preserve the original combat paths and include a negative test for missed attacks where applicable.
3. Run `python -m unittest discover -s tests -v` and `python build.py --help` with Python 3.11+. Use synthetic data in tests. If a legal installation is available, rebuild with `--reference` using defaults. Document any expected hash change and the exact reason.
4. Distinguish simulation, local reconstruction and physical checks. Report what you actually tested. Document AI assistance and human review.
5. Review `git diff --cached`. Exclude game resources, generated packages, saves, raw logs, controller profiles, credentials, identifiers and personal paths.

Discuss contribution terms with the maintainer before submitting code while licensing remains undecided. Only submit material you are authorized to share.
