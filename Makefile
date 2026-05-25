.PHONY: fmt lint types test check clean zip

fmt:
	uv run ruff format .

lint:
	uv run ruff check --fix .

types:
	uv run mypy packages

test:
	uv run pytest

check: fmt lint types

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null; \
	find . -name "*.pyc" -delete 2>/dev/null; \
	find . -name ".DS_Store" -delete 2>/dev/null; \
	rm -rf .pytest_cache .mypy_cache .ruff_cache __marimo__
	@echo "cleaned"

zip:
	rm -f skillspec.zip
	cd .. && zip -r skillspec/skillspec.zip skillspec/ \
	  --exclude "skillspec/.venv/*" \
	  --exclude "skillspec/.git/*" \
	  --exclude "skillspec/.mypy_cache/*" \
	  --exclude "skillspec/.ruff_cache/*" \
	  --exclude "skillspec/.pytest_cache/*" \
	  --exclude "skillspec/__marimo__/*" \
	  --exclude "skillspec/uv.lock" \
	  --exclude "*/__pycache__/*" \
	  --exclude "*/*.pyc" \
	  --exclude "*/.DS_Store"
