PY ?= .venv/bin/python

.PHONY: setup build test app

setup:
	python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

build:
	PYTHONPATH=src $(PY) -m quantum_analytics.build

test:
	$(PY) -m pytest -q

app:
	$(PY) -m streamlit run app.py
