# DriverSpecs

Vehicle wiper blade size lookup covering **30,000+ vehicles (1990–2026)** — built with **Java 17 / Spring Boot 3**, **Thymeleaf**, **Bucket4j** rate limiting, in-memory CSV indexing, a **Python 3** data validation pipeline, and **Nginx + Docker Compose**.

---

## DevSecOps CI/CD Pipeline (`Jenkinsfile`)

`mvn clean package -DskipTests` runs first to resolve dependencies and produce `target/*.jar`, allowing Trivy FS to scan offline (`--offline-scan --skip-files pom.xml`, avoiding Maven Central `429` rate limits) and SonarQube to inspect compiled bytecode. `TMPDIR=/var/tmp` redirects Trivy's Java DB download onto the 30 GB EBS volume.

```mermaid
flowchart TD
    G["Git Push -> Jenkins (devsecops Agent)"] --> C["1. Build & Package
(mvn clean package -DskipTests)"]
    C --> SCA["2. Trivy FS Scan
(--offline-scan --skip-files pom.xml -> trivy-fs-report.json)"]
    SCA --> SQ["3. SonarQube Scan
(sonar-maven-plugin + Quality Gate)"]
    SQ --> ECR_IN["4. ECR Login
(EC2 IAM Role -> us-east-1)"]
    ECR_IN --> B["5. Build Image
(2-stage Maven 3.9 -> JRE 17 Alpine)"]
    B --> SBOM["6. Generate SBOM
(CycloneDX -> sbom.cdx.json)"]
    SBOM --> IMG["7. Trivy Image Scan
(trivy-image-report.json)"]
    IMG --> PUSH["8. Push to AWS ECR
(:BUILD_NUMBER & :latest)"]
    PUSH --> STG["9. Deploy to Staging EC2 (SSH)
(openssl self-signed cert + ECR pull + Compose --no-build)"]
    STG --> VER["10. Verify Staging (curl)
(HTTPS / smoke test through Nginx)"]
    VER --> ART["Archive Reports, SBOM, Compose & Nginx"]
```

---

## 1. AWS Infrastructure, Security Groups & EC2 Instances

### 1.1 Jenkins Controller Security Group (Ports 22 & 8080)

![1.1 Jenkins Controller Security Group (Ports 22 & 8080)](screenshots/devsecops/01-aws-jenkins-controller-sg.png)

### 1.2 Jenkins Agent Security Group (SSH from Controller)

![1.2 Jenkins Agent Security Group (SSH from Controller)](screenshots/devsecops/02-aws-jenkins-agent-sg.png)

### 1.3 SonarQube Security Group (Port 9000 & SSH)

![1.3 SonarQube Security Group (Port 9000 & SSH)](screenshots/devsecops/03-aws-sonarqube-sg.png)

### 1.4 OWASP ZAP DAST Security Group

![1.4 OWASP ZAP DAST Security Group](screenshots/devsecops/04-aws-dast-zap-sg.png)

### 1.5 DriverSpecs Staging Security Group (Ports 22, 80, 443)

![1.5 DriverSpecs Staging Security Group (Ports 22, 80, 443)](screenshots/devsecops/05-aws-driverspecs-stg-sg.png)

### 1.6 Jenkins Controller EC2 Instance (c7i-flex.large)

![1.6 Jenkins Controller EC2 Instance (c7i-flex.large)](screenshots/devsecops/06-aws-jenkins-controller-ec2.png)

### 1.7 Jenkins Agent EC2 Instance (c7i-flex.large)

![1.7 Jenkins Agent EC2 Instance (c7i-flex.large)](screenshots/devsecops/07-aws-jenkins-agent-ec2.png)

### 1.8 SonarQube EC2 Instance (c7i-flex.large)

![1.8 SonarQube EC2 Instance (c7i-flex.large)](screenshots/devsecops/08-aws-sonarqube-ec2.png)

### 1.9 DriverSpecs Staging EC2 Instance (c7i-flex.large)

![1.9 DriverSpecs Staging EC2 Instance (c7i-flex.large)](screenshots/devsecops/09-aws-driverspecs-stg-ec2.png)

### 1.10 All 6 Running EC2 Instances in us-east-1

![1.10 All 6 Running EC2 Instances in us-east-1](screenshots/devsecops/10-aws-all-ec2-instances.png)

## 2. SSH Key Setup & EC2 Access

### 2.1 Move Private Key Locally & Set chmod 400 Permissions

![2.1 Move Private Key Locally & Set chmod 400 Permissions](screenshots/devsecops/11-ssh-move-private-key.png)

### 2.2 SSH into Jenkins Controller EC2

![2.2 SSH into Jenkins Controller EC2](screenshots/devsecops/12-ssh-controller.png)

### 2.3 SSH into Jenkins Agent EC2

![2.3 SSH into Jenkins Agent EC2](screenshots/devsecops/13-ssh-agent.png)

### 2.4 SSH into SonarQube EC2

![2.4 SSH into SonarQube EC2](screenshots/devsecops/14-ssh-sonarqube.png)

### 2.5 SSH into OWASP ZAP EC2

![2.5 SSH into OWASP ZAP EC2](screenshots/devsecops/15-ssh-dast-zap.png)

### 2.6 SSH into DriverSpecs Staging EC2

![2.6 SSH into DriverSpecs Staging EC2](screenshots/devsecops/16-ssh-driverspecs.png)

## 3. Jenkins Controller Installation

### 3.1 Install Java JDK on Jenkins Controller

![3.1 Install Java JDK on Jenkins Controller](screenshots/devsecops/17-ctrl-install-java.png)

### 3.2 Add Official Jenkins Apt Repository

![3.2 Add Official Jenkins Apt Repository](screenshots/devsecops/18-ctrl-jenkins-repo.png)

### 3.3 Install Jenkins on Controller EC2

![3.3 Install Jenkins on Controller EC2](screenshots/devsecops/19-ctrl-install-jenkins.png)

### 3.4 Set System Timezone

![3.4 Set System Timezone](screenshots/devsecops/20-ctrl-timezone.png)

### 3.5 Start & Verify Jenkins systemd Service

![3.5 Start & Verify Jenkins systemd Service](screenshots/devsecops/21-ctrl-start-daemon.png)

### 3.6 Retrieve Initial Jenkins Admin Password

![3.6 Retrieve Initial Jenkins Admin Password](screenshots/devsecops/22-ctrl-admin-pwd.png)

### 3.7 Unlock Jenkins Controller Web UI

![3.7 Unlock Jenkins Controller Web UI](screenshots/devsecops/23-ctrl-unlock.png)

### 3.8 Install Suggested Jenkins Plugins

![3.8 Install Suggested Jenkins Plugins](screenshots/devsecops/24-ctrl-plugins.png)

### 3.9 Create First Jenkins Admin User

![3.9 Create First Jenkins Admin User](screenshots/devsecops/25-ctrl-admin-user.png)

### 3.10 Configure Jenkins Instance URL

![3.10 Configure Jenkins Instance URL](screenshots/devsecops/26-ctrl-url.png)

## 4. Jenkins Agent (`devsecops`) Setup & Connection

### 4.1 Install Java JDK on Jenkins Agent

![4.1 Install Java JDK on Jenkins Agent](screenshots/devsecops/27-agent-install-jdk.png)

### 4.2 Create Dedicated jenkins User on Agent

![4.2 Create Dedicated jenkins User on Agent](screenshots/devsecops/28-agent-create-user.png)

### 4.3 Generate Ed25519 SSH Key Pair on Controller

![4.3 Generate Ed25519 SSH Key Pair on Controller](screenshots/devsecops/29-agent-ssh-keygen.png)

### 4.4 Add Controller Public Key to Agent authorized_keys

![4.4 Add Controller Public Key to Agent authorized_keys](screenshots/devsecops/30-agent-authorized-keys.png)

### 4.5 Verify Passwordless SSH from Controller to Agent

![4.5 Verify Passwordless SSH from Controller to Agent](screenshots/devsecops/31-agent-test-ssh.png)

### 4.6 Register Permanent Agent Node in Jenkins UI

![4.6 Register Permanent Agent Node in Jenkins UI](screenshots/devsecops/32-agent-ui-node.png)

### 4.7 Set Remote Root Directory (/home/jenkins) & devsecops Label

![4.7 Set Remote Root Directory (/home/jenkins) & devsecops Label](screenshots/devsecops/33-agent-ui-label.png)

### 4.8 Select SSH Username with Private Key Credential

![4.8 Select SSH Username with Private Key Credential](screenshots/devsecops/34-agent-ui-key-1.png)

### 4.9 Add Controller Private Key for Agent SSH

![4.9 Add Controller Private Key for Agent SSH](screenshots/devsecops/35-agent-ui-key-2.png)

### 4.10 Link Agent Private IP with SSH Credential

![4.10 Link Agent Private IP with SSH Credential](screenshots/devsecops/36-agent-ui-link-ip.png)

### 4.11 Append Agent SSH Host Key to known_hosts

![4.11 Append Agent SSH Host Key to known_hosts](screenshots/devsecops/37-agent-host-key.png)

### 4.12 Jenkins Agent Online & Connected

![4.12 Jenkins Agent Online & Connected](screenshots/devsecops/38-agent-connected.png)

## 5. SonarQube + PostgreSQL Setup & CI Credentials

### 5.1 Install Java Runtime on SonarQube EC2

![5.1 Install Java Runtime on SonarQube EC2](screenshots/devsecops/39-sonar-install-jre.png)

### 5.2 Install PostgreSQL on SonarQube EC2

![5.2 Install PostgreSQL on SonarQube EC2](screenshots/devsecops/40-sonar-install-postgres.png)

### 5.3 Create sonar Role & sonarqube Database

![5.3 Create sonar Role & sonarqube Database](screenshots/devsecops/41-sonar-setup-postgres.png)

### 5.4 Verify PostgreSQL Service Status

![5.4 Verify PostgreSQL Service Status](screenshots/devsecops/42-sonar-verify-postgres.png)

### 5.5 Set vm.max_map_count & fs.file-max Kernel Limits

![5.5 Set vm.max_map_count & fs.file-max Kernel Limits](screenshots/devsecops/43-sonar-sysctl.png)

### 5.6 Configure ulimits for SonarQube

![5.6 Configure ulimits for SonarQube](screenshots/devsecops/44-sonar-ulimits.png)

### 5.7 Create Dedicated sonar System User

![5.7 Create Dedicated sonar System User](screenshots/devsecops/45-sonar-user.png)

### 5.8 SonarQube Web Login Screen

![5.8 SonarQube Web Login Screen](screenshots/devsecops/46-sonar-login-ui.png)

### 5.9 Download & Extract SonarQube Community in /opt

![5.9 Download & Extract SonarQube Community in /opt](screenshots/devsecops/47-sonar-install-opt.png)

### 5.10 SonarQube Create Local Project Dashboard

![5.10 SonarQube Create Local Project Dashboard](screenshots/devsecops/48-sonar-dashboard.png)

### 5.11 Configure PostgreSQL JDBC Connection in sonar.properties

![5.11 Configure PostgreSQL JDBC Connection in sonar.properties](screenshots/devsecops/49-sonar-jdbc-config.png)

### 5.12 Create DriverSpecs Local Project in SonarQube

![5.12 Create DriverSpecs Local Project in SonarQube](screenshots/devsecops/50-sonar-driverspecs-local.png)

### 5.13 Select Clean as You Code Baseline

![5.13 Select Clean as You Code Baseline](screenshots/devsecops/51-sonar-clean-as-you-code.png)

### 5.14 Create & Enable SonarQube systemd Service

![5.14 Create & Enable SonarQube systemd Service](screenshots/devsecops/52-sonar-systemd.png)

### 5.15 Associate Quality Gate to DriverSpecs Project

![5.15 Associate Quality Gate to DriverSpecs Project](screenshots/devsecops/53-sonar-driverspecs-qg.png)

### 5.16 Verify SonarQube Configuration File

![5.16 Verify SonarQube Configuration File](screenshots/devsecops/54-sonar-config-file.png)

### 5.17 Create jenkins-sonar CI User in SonarQube

![5.17 Create jenkins-sonar CI User in SonarQube](screenshots/devsecops/55-sonar-ci-user.png)

### 5.18 Grant Execute Analysis Permission to jenkins-sonar

![5.18 Grant Execute Analysis Permission to jenkins-sonar](screenshots/devsecops/56-sonar-ci-permissions.png)

### 5.19 Generate Jenkins Token in SonarQube

![5.19 Generate Jenkins Token in SonarQube](screenshots/devsecops/57-sonar-generate-token.png)

### 5.20 Select Secret Text Credential Type in Jenkins

![5.20 Select Secret Text Credential Type in Jenkins](screenshots/devsecops/58-jenkins-sonar-cred-1.png)

### 5.21 Save SonarQube Token Credential in Jenkins

![5.21 Save SonarQube Token Credential in Jenkins](screenshots/devsecops/59-jenkins-sonar-cred-2.png)

## 6. Agent Tooling, IAM Role, ECR & Jenkins Job Config

### 6.1 Configure Maven-3.9 in Jenkins Tools

![6.1 Configure Maven-3.9 in Jenkins Tools](screenshots/devsecops/60-jenkins-maven-tool.png)

### 6.2 Select Username with Password for GitHub PAT

![6.2 Select Username with Password for GitHub PAT](screenshots/devsecops/61-jenkins-github-cred-1.png)

### 6.3 Configure GitHub Credential in Jenkins

![6.3 Configure GitHub Credential in Jenkins](screenshots/devsecops/62-jenkins-github-cred-2.png)

### 6.4 Create driverspecs-devsecops Pipeline Job

![6.4 Create driverspecs-devsecops Pipeline Job](screenshots/devsecops/63-jenkins-driverspecs-job.png)

### 6.5 Add Trivy Repository Key on Agent

![6.5 Add Trivy Repository Key on Agent](screenshots/devsecops/64-agent-trivy-1.png)

### 6.6 Install Trivy Scanner on Agent

![6.6 Install Trivy Scanner on Agent](screenshots/devsecops/65-agent-trivy-2.png)

### 6.7 Generate withCredentials Groovy Snippet

![6.7 Generate withCredentials Groovy Snippet](screenshots/devsecops/66-jenkins-snippet-gen.png)

### 6.8 Create IAM Role for Jenkins Agent EC2 (Step 1)

![6.8 Create IAM Role for Jenkins Agent EC2 (Step 1)](screenshots/devsecops/67-aws-iam-role-1.png)

### 6.9 Attach ECR Permissions to Agent IAM Role (Step 2)

![6.9 Attach ECR Permissions to Agent IAM Role (Step 2)](screenshots/devsecops/68-aws-iam-role-2.png)

### 6.10 Review & Create Agent IAM Role (Step 3)

![6.10 Review & Create Agent IAM Role (Step 3)](screenshots/devsecops/69-aws-iam-role-3.png)

### 6.11 Attach IAM Role to devsecops Agent EC2 (Step 4)

![6.11 Attach IAM Role to devsecops Agent EC2 (Step 4)](screenshots/devsecops/70-aws-iam-role-4.png)

### 6.12 Create driverspecs-devsecops ECR Repository

![6.12 Create driverspecs-devsecops ECR Repository](screenshots/devsecops/71-aws-driverspecs-ecr.png)

### 6.13 Install AWS CLI v2 on Agent

![6.13 Install AWS CLI v2 on Agent](screenshots/devsecops/72-agent-awscli-install.png)

### 6.14 Verify AWS CLI on Agent

![6.14 Verify AWS CLI on Agent](screenshots/devsecops/73-agent-awscli-verify.png)

### 6.15 Install Docker Engine on Agent

![6.15 Install Docker Engine on Agent](screenshots/devsecops/74-agent-docker-install.png)

### 6.16 Add jenkins & ubuntu Users to docker Group

![6.16 Add jenkins & ubuntu Users to docker Group](screenshots/devsecops/75-agent-docker-group.png)

## 7. CI Build, SAST, SCA, SBOM & ECR Push Execution

### 7.1 DriverSpecs Build #12 ECR Push & Archived Artifacts

![7.1 DriverSpecs Build #12 ECR Push & Archived Artifacts](screenshots/devsecops/76-driverspecs-pipeline-result.png)

### 7.2 DriverSpecs SonarQube Summary & Quality Gate Passed

![7.2 DriverSpecs SonarQube Summary & Quality Gate Passed](screenshots/devsecops/77-driverspecs-sonar-summary.png)

## 8. Staging IAM Roles, Secrets Manager, Staging Deployment & Verification

### 8.1 Create Staging EC2 IAM Role Policy (ECR ReadOnly)

![8.1 Create Staging EC2 IAM Role Policy (ECR ReadOnly)](screenshots/devsecops/83-stg-iam-role-1.png)

### 8.2 Review & Name Staging ECR Pull IAM Role

![8.2 Review & Name Staging ECR Pull IAM Role](screenshots/devsecops/84-stg-iam-role-2.png)

### 8.3 Attach ECR Pull Role to driverspecs-stg EC2

![8.3 Attach ECR Pull Role to driverspecs-stg EC2](screenshots/devsecops/85-stg-driverspecs-attach-role.png)

### 8.7 Select SSH Username with Private Key for Staging Deploy

![8.7 Select SSH Username with Private Key for Staging Deploy](screenshots/devsecops/89-stg-jenkins-ssh-cred-1.png)

### 8.8 Save stg-ssh-key Credential in Jenkins (Private Key Redacted)

![8.8 Save stg-ssh-key Credential in Jenkins (Private Key Redacted)](screenshots/devsecops/90-stg-jenkins-ssh-cred-2.png)

### 8.9 Install SSH Agent Plugin in Jenkins

![8.9 Install SSH Agent Plugin in Jenkins](screenshots/devsecops/91-stg-jenkins-ssh-plugin.png)

### 8.4 Install Docker & Compose Plugin on driverspecs-stg EC2

![8.4 Install Docker & Compose Plugin on driverspecs-stg EC2](screenshots/devsecops/92-stg-driverspecs-docker.png)

### 8.5 Install AWS CLI v2 on driverspecs-stg EC2

![8.5 Install AWS CLI v2 on driverspecs-stg EC2](screenshots/devsecops/93-stg-driverspecs-awscli.png)

### 8.6 DriverSpecs Final Pipeline (#13) — Deploy & Verify Staging Green

![8.6 DriverSpecs Final Pipeline (#13) — Deploy & Verify Staging Green](screenshots/devsecops/94-stg-driverspecs-final-stages.png)

### 8.7 DriverSpecs Final Build (#13) — Archived Security & Infra Artifacts

![8.7 DriverSpecs Final Build (#13) — Archived Security & Infra Artifacts](screenshots/devsecops/95-stg-driverspecs-final-artifacts.png)


---

## Running Locally

```bash
# Maven
mvn spring-boot:run

# Docker Compose (App + Nginx + Certbot)
docker compose up --build
```
