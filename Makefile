PY ?= python3
demo:
	$(PY) demo.py
incremental:
	$(PY) demo.py --incremental
test:
	$(PY) -m pytest tests -q
clean:
	rm -rf onelake outputs/*.json outputs/dashboard.html
.PHONY: demo incremental test clean
