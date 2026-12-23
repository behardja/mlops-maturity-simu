.PHONY: install lint test compile compile-upload serve-local build-images run-pipeline promote rollback test-endpoint drift batch-predict clean

PYTHON ?= uv run python
PYTEST ?= uv run pytest
RUFF ?= uv run ruff
MODEL ?= housing-price-predictor
PROJECT_ID ?= YOUR_PROJECT_ID
REGION ?= us-central1
AR_DOCKER_REPO ?= mlops-containers
IMAGE_TAG ?= latest

install:
	uv sync

lint:
	$(RUFF) check .

test:
	$(PYTEST) tests/ -v

check: lint test

compile:
	$(PYTHON) pipelines/compile_pipeline.py --output build/training_pipeline.yaml

compile-upload:
	$(PYTHON) pipelines/compile_pipeline.py --output build/training_pipeline.yaml --upload --tags $(IMAGE_TAG)

serve-local:
	AIP_STORAGE_URI=build/local_model uvicorn serving.app:app --host 0.0.0.0 --port 8080 --reload

build-images:
	gcloud builds submit . \
		--project $(PROJECT_ID) \
		--config cloudbuild.yaml \
		--substitutions=_REGION=$(REGION),_AR_DOCKER_REPO=$(AR_DOCKER_REPO),_IMAGE_TAG=$(IMAGE_TAG)

run-pipeline:
	$(PYTHON) deployment/run_pipeline.py --model-dir models/$(MODEL) --wait

promote:
	$(PYTHON) deployment/promote_champion.py --model-dir models/$(MODEL)

rollback:
	$(PYTHON) deployment/rollback_endpoint.py --model-dir models/$(MODEL)

test-endpoint:
	$(PYTHON) deployment/test_endpoint.py --model-dir models/$(MODEL)

drift:
	$(PYTHON) deployment/simulate_drift.py --model-dir models/$(MODEL)

batch-predict:
	$(PYTHON) deployment/batch_predict.py --model-dir models/$(MODEL)

clean:
	rm -rf build/ .pytest_cache/ .ruff_cache/ compiled_pipelines/
