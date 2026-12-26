```groovy
pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    parameters {
        booleanParam(
            name: 'DEPLOY',
            defaultValue: false,
            description: 'Deploy after successful tests and Docker build'
        )
    }

    environment {
        IMAGE_NAME = 'group09-air-quality'
        PYTHONUNBUFFERED = '1'
        PIP_DISABLE_PIP_VERSION_CHECK = '1'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                    python3 --version
                    python3 -m pip install --upgrade pip
                    python3 -m pip install -r requirements.txt
                '''
            }
        }

        stage('Python Syntax Check') {
            steps {
                sh '''
                    python3 -m compileall -q .
                '''
            }
        }

        stage('Run Offline Tests') {
            steps {
                sh '''
                    python3 -m pytest -q
                '''
            }
        }

        stage('Build Docker Image') {
            steps {
                sh '''
                    docker build -t ${IMAGE_NAME}:${BUILD_NUMBER} .
                    docker tag ${IMAGE_NAME}:${BUILD_NUMBER} ${IMAGE_NAME}:latest
                '''
            }
        }

        stage('Deploy') {
            when {
                expression { params.DEPLOY == true }
            }
            steps {
                withCredentials([
                    string(
                        credentialsId: 'group09-mysql-password',
                        variable: 'MYSQL_APP_PASSWORD'
                    )
                ]) {
                    sh '''
                        docker compose -p pp_team-project up -d --build
                    '''
                }
            }
        }

        stage('HTTP Health Check') {
            when {
                expression { params.DEPLOY == true }
            }
            steps {
                sh '''
                    for i in $(seq 1 30); do
                        if curl --fail --silent http://host.docker.internal:5000/health; then
                            echo "Application health check passed"
                            exit 0
                        fi
                        sleep 2
                    done

                    echo "Application health check failed"
                    exit 1
                '''
            }
        }
    }

    post {
        success {
            echo 'Group 09 pipeline completed successfully.'
        }
        failure {
            echo 'Pipeline failed. Check the stage logs.'
        }
        always {
            echo 'Pipeline execution finished.'
        }
    }
}
```