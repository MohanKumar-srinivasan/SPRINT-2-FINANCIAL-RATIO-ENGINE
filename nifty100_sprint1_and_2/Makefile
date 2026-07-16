.PHONY: load ratios test report dashboard api clean

DB_PATH := db/nifty100.db
PY := python3

load:
	$(PY) src/etl/generate_source_data.py
	$(PY) src/etl/loader.py
	$(PY) src/etl/validator.py

ratios:
	$(PY) src/etl/migrate_sprint2.py
	$(PY) src/etl/inject_edge_cases.py
	$(PY) src/analytics/populate_financial_ratios.py
	$(PY) src/analytics/edge_case_review.py

test:
	pytest tests/ -v

report:
	@echo "Report target reserved for Sprint 3+ (reporting module)"

dashboard:
	@echo "Dashboard target reserved for Sprint 3 (visualization module)"

api:
	@echo "API target reserved for Sprint 3 (serving layer)"

clean:
	rm -f $(DB_PATH)
	rm -f output/*.csv
	rm -rf data/raw/*.xlsx
	rm -rf __pycache__ src/**/__pycache__ tests/**/__pycache__
