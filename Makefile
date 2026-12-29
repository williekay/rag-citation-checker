.PHONY: test demo run docker-build docker-run clean

test:
	PYTHONPATH=src python3 -m unittest discover -s tests -v

demo:
	python3 scripts/demo.py

run:
	PYTHONPATH=src python3 -m rag_citation_checker

docker-build:
	docker build -t rag-citation-checker .

docker-run:
	docker run --rm rag-citation-checker

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
