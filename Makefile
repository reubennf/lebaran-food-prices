.PHONY: install data report notebook test lint site all

install:
	pip install -e ".[dev]"

data:          ## re-download PIHPS and rebuild the pinned extract (data/prices.parquet)
	python -m lebaran.download

report:        ## numbers, charts and website data from the pinned extract
	python -m lebaran.report

notebook:      ## re-run the case-study notebook in place
	jupyter nbconvert --to notebook --execute --inplace notebooks/case_study.ipynb

site:          ## preview the website on http://localhost:8000
	python -m http.server 8000 --directory site

test:
	pytest -q

lint:
	ruff check . && ruff format --check .

all: report notebook test
