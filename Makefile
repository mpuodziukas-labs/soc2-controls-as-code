# prevents: a repo with no single test, mutation and regen entry point
PYTHON ?= python3
export PYTHONDONTWRITEBYTECODE = 1

.PHONY: test mutants regen

test:
	$(PYTHON) -P -m pytest -q

mutants:
	/usr/bin/python3 -I scripts/mutants.py

regen:
	$(PYTHON) -P scripts/run_all.py examples

.PHONY: selftest
selftest: mutants  ## planted-bug run: every planted bug must be caught
