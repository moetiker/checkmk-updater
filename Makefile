MAN_NAME = deploy-cmk
include build/man.mk

.PHONY: test lint
test:
	python3 -m pytest -q

lint:
	ruff check .
