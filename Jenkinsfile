pipeline {
  agent { label 'devsecops' }
  tools {
    maven 'Maven-3.9'
  }
  environment {
    SONAR_IP = '172.31.6.193'
    ECR_REGISTRY = '854689493890.dkr.ecr.us-east-1.amazonaws.com'
    IMAGE_REPO = "${ECR_REGISTRY}/driverspecs-devsecops"
    STG_IP = '172.31.2.2'
    TMPDIR = '/var/tmp'
  }
  stages {
    stage('Build & Compile') {
      steps {
        sh 'mvn clean package -DskipTests'
      }
    }
    stage('Trivy FS Scan') {
      steps {
        sh 'trivy fs --offline-scan --skip-files pom.xml --scanners vuln,secret --exit-code 0 --severity HIGH,CRITICAL --format json -o trivy-fs-report.json .'
      }
    }
    stage('SonarQube Scan') {
      steps {
        withCredentials([string(credentialsId: 'sonar-token', variable: 'SONAR_TOKEN')]) {
          sh '''
            mvn org.sonarsource.scanner.maven:sonar-maven-plugin:sonar \
              -Dsonar.projectKey=driverspecs-desecops \
              -Dsonar.host.url="http://${SONAR_IP}:9000" \
              -Dsonar.token="${SONAR_TOKEN}" \
              -Dsonar.qualitygate.wait=true
          '''
        }
      }
    }
    stage('ECR Login') {
      steps {
        sh 'aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin $ECR_REGISTRY'
      }
    }
    stage('Build Image') {
      steps {
        sh 'export DOCKER_BUILDKIT=0 && docker build --platform linux/amd64 -t "$IMAGE_REPO:$BUILD_NUMBER" -t "$IMAGE_REPO:latest" .'
      }
    }
    stage('Generate SBOM') {
      steps {
        sh 'trivy image --format cyclonedx --output sbom.cdx.json "$IMAGE_REPO:$BUILD_NUMBER"'
      }
    }
    stage('Trivy Image Scan') {
      steps {
        sh 'trivy image --exit-code 0 --severity HIGH,CRITICAL --format json -o trivy-image-report.json "$IMAGE_REPO:$BUILD_NUMBER"'
      }
    }
    stage('Push to ECR') {
      steps {
        sh 'docker push "$IMAGE_REPO:$BUILD_NUMBER"'
        sh 'docker push "$IMAGE_REPO:latest"'
      }
    }
    stage('Deploy to Staging') {
      steps {
        sshagent(['stg-ssh-key']) {
          sh '''
            ssh -o StrictHostKeyChecking=no ubuntu@${STG_IP} "mkdir -p ~/app"
            scp -o StrictHostKeyChecking=no docker-compose.yml nginx.conf favicon.ico ads.txt ubuntu@${STG_IP}:~/app/
            ssh -o StrictHostKeyChecking=no ubuntu@${STG_IP} "
              set -e
              cd ~/app
              if [ ! -f ssl/cert.pem ]; then
                mkdir -p ssl certbot/conf certbot/www
                openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
                  -keyout ssl/key.pem -out ssl/cert.pem -subj '/CN=staging.driverspecs.local'
              fi
              aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin ${ECR_REGISTRY}
              IMAGE_REPO=${IMAGE_REPO} IMAGE_TAG=${BUILD_NUMBER} docker compose pull app
              IMAGE_REPO=${IMAGE_REPO} IMAGE_TAG=${BUILD_NUMBER} docker compose up -d --no-build
              docker image prune -f
            "
          '''
        }
      }
    }
    stage('Verify Staging') {
      steps {
        sh 'curl -fk --retry 12 --retry-delay 5 -o /dev/null https://${STG_IP}/'
      }
    }
  }
  post {
    always {
      archiveArtifacts artifacts: 'trivy-fs-report.json, sbom.cdx.json, trivy-image-report.json, docker-compose.yml, nginx.conf', allowEmptyArchive: true, fingerprint: true
    }
  }
}
