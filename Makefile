.PHONY: install lint test run up down
install:
	pip install -r requirements-dev.txt
lint:
	flake8 .
test:
	pytest --cov=app --cov-report=term-missing
run:
	flask --app app.wsgi run --debug
up:
	docker compose up --build -d
down:
	docker compose down
