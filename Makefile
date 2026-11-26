PY := .venv/bin/python

.PHONY: setup images test baseline dafny-smoke oracle-check e1

setup:  ## submodules + local venv for the orchestrator's tests
	git submodule update --init
	python3 -m venv .venv && $(PY) -m pip install -q -r requirements-dev.txt

images:  ## the three pinned sandbox images
	docker build -f docker/harness-py.Dockerfile -t ael-harness-py:2 docker/
	docker build --platform linux/amd64 -f docker/dafny.Dockerfile -t ael-dafny:4.11.0 docker/
	docker build -f docker/agent-claude.Dockerfile -t ael-agent-claude:2.1.326 docker/

test:  ## unit tests + offline Docker smoke tests (no model calls)
	$(PY) -m pytest -q

baseline:  ## E0: every QuixBugs test vs buggy and correct versions
	$(PY) -m harness.baseline

dafny-smoke:  ## verify + audit the four Abs examples
	$(PY) -m verifier.dafny verifier/examples/*.dfy

oracle-check:  ## gate: every L2 oracle accepts its correct version (run before E1)
	$(PY) -m harness.oracle_check --seeds 1,2,3,99

e1:  ## E1 check strength on every eligible program; then: python -m harness.e1_report <log>
	$(PY) -m harness.e1 --seeds 1,2,3
