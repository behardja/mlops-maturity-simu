// Enterprise Jenkins declarative pipeline alternative mirroring .github/workflows/pipeline.yml.
// Uses Workload Identity / GCP credentials binding — never commits static service-account keys.
pipeline {
    agent any

    parameters {
        string(name: 'MODEL_NAME', defaultValue: 'housing-price-predictor', description: 'Model folder under models/')
        string(name: 'GCP_PROJECT_ID', defaultValue: 'YOUR_PROJECT_ID', description: 'Target GCP project ID')
        string(name: 'GCP_REGION', defaultValue: 'us-central1', description: 'Target GCP region')
        booleanParam(name: 'FAST_DEPLOY', defaultValue: false, description: 'Submit endpoint deploy without blocking')
    }

    environment {
        IMAGE_TAG = "sha-${env.GIT_COMMIT ? env.GIT_COMMIT.take(7) : 'local'}"
    }

    stages {
        stage('Setup') {
            steps {
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install --upgrade pip
                    pip install -r requirements-dev.txt
                '''
            }
        }

        stage('CI — Lint & Unit Tests') {
            steps {
                sh '''
                    . .venv/bin/activate
                    ruff check .
                    pytest tests/ -v
                '''
            }
        }

        stage('Compile & Upload KFP v2 Template') {
            when {
                anyOf {
                    branch 'prod'
                    branch 'main'
                    triggeredBy 'UserIdCause'
                }
            }
            steps {
                sh '''
                    . .venv/bin/activate
                    python pipelines/compile_pipeline.py \
                        --output build/training_pipeline.yaml \
                        --upload \
                        --tags latest "${IMAGE_TAG}"
                '''
            }
        }

        stage('CD — Submit Vertex AI PipelineJob') {
            when {
                anyOf {
                    branch 'prod'
                    branch 'main'
                    triggeredBy 'UserIdCause'
                }
            }
            steps {
                sh '''
                    . .venv/bin/activate
                    EXTRA_FLAGS=""
                    if [ "${FAST_DEPLOY}" = "true" ]; then
                        EXTRA_FLAGS="--fast-deploy"
                    fi
                    python deployment/run_pipeline.py \
                        --model-dir "models/${MODEL_NAME}" \
                        --template-path build/training_pipeline.yaml \
                        --git-sha "${GIT_COMMIT:-manual}" \
                        --wait \
                        ${EXTRA_FLAGS}
                '''
            }
        }
    }

    post {
        always {
            cleanWs(deleteDirs: true, notFailBuild: true)
        }
    }
}
