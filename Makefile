PY ?= python3
demo:
	$(PY) scripts/demo.py
incremental:
	$(PY) scripts/demo.py --incremental
test:
	$(PY) -m pytest tests -q
clean:
	rm -rf onelake outputs/*.json outputs/dashboard.html
.PHONY: demo incremental test clean
