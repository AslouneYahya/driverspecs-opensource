# DriverSpecs

A live vehicle specs lookup tool — find the exact wiper blade size for any car, truck, or SUV covering **30,000+ vehicles** from 1990 to 2026.

**Live site:** [driverspecs.com](https://driverspecs.com)

---

## What It Does

Users select their vehicle's year, make, and model to instantly get:
* Driver and passenger wiper blade sizes (in inches)
* Rear wiper size (when applicable)
* Connector type & retailer shopping links

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Backend** | Java 17, Spring Boot 3, Thymeleaf, Bucket4j (per-IP rate limiting) |
| **Data** | Flat CSV loaded into in-memory `HashMap`s at startup |
| **Frontend** | Vanilla HTML/CSS/JS |
| **Infrastructure** | 2-stage Maven &rarr; JRE Alpine `Dockerfile`, Docker Compose, Nginx (TLS + rate limits), Certbot |
| **Data Pipeline** | Python 3 anomaly detection, auto-healing, and multi-source validation |
| **DevSecOps CI/CD** | Jenkins (`devsecops` Agent), Trivy (SCA + Image + CycloneDX SBOM), SonarQube + PostgreSQL, AWS ECR |

---

## DevSecOps CI/CD Pipeline (`Jenkinsfile`)

DriverSpecs is built and scanned end-to-end on AWS EC2 (`c7i-flex.large`) using Jenkins, Maven 3.9, Trivy, SonarQube, and AWS ECR.

```mermaid
flowchart TD
    G["Git Push -> Jenkins (devsecops Agent)"] --> C["1. Build & Compile
(mvn clean compile — populates ~/.m2 & target/classes)"]
    C --> SCA["2. Trivy FS Scan
(--offline-scan -> trivy-fs-report.json)"]
    SCA --> SQ["3. SonarQube Scan
(sonar-maven-plugin + Quality Gate wait=true)"]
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
    PUSH --> ART["Post: Archive All Reports, SBOM, Compose & Nginx"]
```

### Pipeline Result & SonarQube Summary

![DriverSpecs Pipeline Success](screenshots/devsecops/pipe-05-driverspecs-pipeline-result.png)

![DriverSpecs SonarQube Summary](screenshots/devsecops/pipe-03-driverspecs-sonar-summary.png)

### Key Pipeline Design Choices
* **Compile Before Trivy (`--offline-scan`):** Running `mvn clean compile` first populates `~/.m2/repository` and generates `target/classes/` for SonarQube; `--offline-scan` stops Trivy from triggering `429 Too Many Requests` against Maven Central.
* **EBS Temp Storage (`TMPDIR=/var/tmp`):** Redirects Trivy's ~800 MB+ `trivy-java-db` download to the 30 GB EBS volume instead of EC2's `/tmp` RAM `tmpfs`.
* **Minimal Nginx & Compose:** Strips hardcoded Cloudflare/IP blocks in favor of `server_name _`, TLS 1.2/1.3, HSTS, Gzip, and `/api/` + `/` rate limiting.
* **Archived Security Artifacts:** Archives `trivy-fs-report.json`, `sbom.cdx.json`, `trivy-image-report.json`, `docker-compose.yml`, and `nginx.conf` on every build.

---

## Step-by-Step Infrastructure & Pipeline Walkthrough (Screenshots)

<details open>
<summary><strong>Pipeline Job, ECR & SonarQube Results (DriverSpecs) (5 screenshots)</strong></summary>

#### Creating driverspecs-devsecops Pipeline job in Jenkins
![Creating driverspecs-devsecops Pipeline job in Jenkins](screenshots/devsecops/pipe-01-driverspecs-job-create.png)

#### Configuring local DriverSpecs project in SonarQube
![Configuring local DriverSpecs project in SonarQube](screenshots/devsecops/pipe-02-driverspecs-sonar-project.png)

#### DriverSpecs SonarQube Analysis Summary
![DriverSpecs SonarQube Analysis Summary](screenshots/devsecops/pipe-03-driverspecs-sonar-summary.png)

#### DriverSpecs Quality Gate Status
![DriverSpecs Quality Gate Status](screenshots/devsecops/pipe-04-driverspecs-sonar-qg.png)

#### DriverSpecs Jenkins Pipeline Success & Archived Artifacts
![DriverSpecs Jenkins Pipeline Success & Archived Artifacts](screenshots/devsecops/pipe-05-driverspecs-pipeline-result.png)

</details>

<details>
<summary><strong>Phase 1: AWS EC2 Instances, Security Groups & IAM Roles (15 screenshots)</strong></summary>

#### All 6 AWS EC2 instances (c7i-flex.large)
![All 6 AWS EC2 instances (c7i-flex.large)](screenshots/devsecops/aws-01-all-ec2-instances.png)

#### Jenkins Controller EC2 instance
![Jenkins Controller EC2 instance](screenshots/devsecops/aws-02-jenkins-controller-ec2.png)

#### Jenkins Controller Security Group
![Jenkins Controller Security Group](screenshots/devsecops/aws-03-jenkins-controller-sg.png)

#### Jenkins Build Agent (devsecops) EC2 instance
![Jenkins Build Agent (devsecops) EC2 instance](screenshots/devsecops/aws-04-jenkins-agent-ec2.png)

#### Jenkins Build Agent Security Group
![Jenkins Build Agent Security Group](screenshots/devsecops/aws-05-jenkins-agent-sg.png)

#### SonarQube Server EC2 instance
![SonarQube Server EC2 instance](screenshots/devsecops/aws-06-sonarqube-ec2.png)

#### SonarQube Security Group (Port 9000)
![SonarQube Security Group (Port 9000)](screenshots/devsecops/aws-07-sonarqube-sg.png)

#### OWASP ZAP DAST Agent Security Group
![OWASP ZAP DAST Agent Security Group](screenshots/devsecops/aws-08-dast-zap-sg.png)

#### IAM Role for Jenkins Agent (Step 1)
![IAM Role for Jenkins Agent (Step 1)](screenshots/devsecops/aws-09-iam-role-agent-1.png)

#### IAM Role for Jenkins Agent (Step 2)
![IAM Role for Jenkins Agent (Step 2)](screenshots/devsecops/aws-10-iam-role-agent-2.png)

#### IAM Role for Jenkins Agent (Step 3)
![IAM Role for Jenkins Agent (Step 3)](screenshots/devsecops/aws-11-iam-role-agent-3.png)

#### IAM Role for Jenkins Agent (Step 4)
![IAM Role for Jenkins Agent (Step 4)](screenshots/devsecops/aws-12-iam-role-agent-4.png)

#### DriverSpecs Staging EC2 instance
![DriverSpecs Staging EC2 instance](screenshots/devsecops/aws-13-driverspecs-stg-ec2.png)

#### DriverSpecs Staging Security Group
![DriverSpecs Staging Security Group](screenshots/devsecops/aws-14-driverspecs-stg-sg.png)

#### AWS ECR Repository (driverspecs-devsecops)
![AWS ECR Repository (driverspecs-devsecops)](screenshots/devsecops/aws-15-driverspecs-ecr-repo.png)

</details>

<details>
<summary><strong>Phase 2: SSH Access & Host Hardening (6 screenshots)</strong></summary>

#### Moving SSH private key with chmod 400 permissions
![Moving SSH private key with chmod 400 permissions](screenshots/devsecops/ssh-01-move-private-key.png)

#### SSH into Jenkins Controller EC2
![SSH into Jenkins Controller EC2](screenshots/devsecops/ssh-02-to-controller.png)

#### SSH into Jenkins Agent EC2
![SSH into Jenkins Agent EC2](screenshots/devsecops/ssh-03-to-agent.png)

#### SSH into SonarQube EC2
![SSH into SonarQube EC2](screenshots/devsecops/ssh-04-to-sonarqube.png)

#### SSH into OWASP ZAP EC2
![SSH into OWASP ZAP EC2](screenshots/devsecops/ssh-05-to-dast-zap.png)

#### SSH into DriverSpecs Staging EC2
![SSH into DriverSpecs Staging EC2](screenshots/devsecops/ssh-06-to-driverspecs.png)

</details>

<details>
<summary><strong>Phase 3: Jenkins Controller & Agent Setup (22 screenshots)</strong></summary>

#### Installing Java JDK on Jenkins Controller
![Installing Java JDK on Jenkins Controller](screenshots/devsecops/jenkins-01-install-java-jdk.png)

#### Adding official Jenkins apt repository
![Adding official Jenkins apt repository](screenshots/devsecops/jenkins-02-repo-link.png)

#### Installing Jenkins on Controller EC2
![Installing Jenkins on Controller EC2](screenshots/devsecops/jenkins-03-install-jenkins.png)

#### Setting system timezone on Jenkins Controller
![Setting system timezone on Jenkins Controller](screenshots/devsecops/jenkins-04-set-timezone.png)

#### Starting and verifying Jenkins systemd service
![Starting and verifying Jenkins systemd service](screenshots/devsecops/jenkins-05-start-daemon.png)

#### Locating Jenkins initialAdminPassword
![Locating Jenkins initialAdminPassword](screenshots/devsecops/jenkins-06-initial-admin-pwd.png)

#### Unlocking Jenkins Controller UI
![Unlocking Jenkins Controller UI](screenshots/devsecops/jenkins-07-unlock-controller.png)

#### Installing suggested Jenkins plugins
![Installing suggested Jenkins plugins](screenshots/devsecops/jenkins-08-install-plugins.png)

#### Creating Jenkins admin user
![Creating Jenkins admin user](screenshots/devsecops/jenkins-09-create-admin-user.png)

#### Configuring Jenkins Instance URL
![Configuring Jenkins Instance URL](screenshots/devsecops/jenkins-10-configure-url.png)

#### Installing JDK on Jenkins Agent EC2
![Installing JDK on Jenkins Agent EC2](screenshots/devsecops/jenkins-11-agent-install-jdk.png)

#### Creating dedicated jenkins user on Agent EC2
![Creating dedicated jenkins user on Agent EC2](screenshots/devsecops/jenkins-12-agent-create-user.png)

#### Generating Ed25519 SSH key pair on Controller
![Generating Ed25519 SSH key pair on Controller](screenshots/devsecops/jenkins-13-controller-ssh-keygen.png)

#### Adding Controller public key to Agent authorized_keys
![Adding Controller public key to Agent authorized_keys](screenshots/devsecops/jenkins-14-agent-authorized-keys.png)

#### Testing SSH connection from Controller to Agent
![Testing SSH connection from Controller to Agent](screenshots/devsecops/jenkins-15-test-ssh-to-agent.png)

#### Creating permanent agent node in Jenkins UI
![Creating permanent agent node in Jenkins UI](screenshots/devsecops/jenkins-16-ui-add-agent.png)

#### Configuring remote root directory and devsecops label
![Configuring remote root directory and devsecops label](screenshots/devsecops/jenkins-17-ui-agent-label-dir.png)

#### Selecting SSH Username with private key credential
![Selecting SSH Username with private key credential](screenshots/devsecops/jenkins-18-ui-agent-key-1.png)

#### Configuring SSH private key credential
![Configuring SSH private key credential](screenshots/devsecops/jenkins-19-ui-agent-key-2.png)

#### Linking Agent private IP with SSH key
![Linking Agent private IP with SSH key](screenshots/devsecops/jenkins-20-ui-link-private-ip.png)

#### Fetching and appending Agent SSH host key to known_hosts
![Fetching and appending Agent SSH host key to known_hosts](screenshots/devsecops/jenkins-21-fetch-host-key.png)

#### Jenkins Agent connected and online
![Jenkins Agent connected and online](screenshots/devsecops/jenkins-22-agent-connected.png)

</details>

<details>
<summary><strong>Phase 4: SonarQube + PostgreSQL Server Setup (17 screenshots)</strong></summary>

#### Installing Java JRE/JDK on SonarQube EC2
![Installing Java JRE/JDK on SonarQube EC2](screenshots/devsecops/sonar-01-install-jre.png)

#### Installing PostgreSQL on SonarQube EC2
![Installing PostgreSQL on SonarQube EC2](screenshots/devsecops/sonar-02-install-postgresql.png)

#### Creating SonarQube PostgreSQL user and database
![Creating SonarQube PostgreSQL user and database](screenshots/devsecops/sonar-03-setup-postgresql.png)

#### Verifying PostgreSQL service status
![Verifying PostgreSQL service status](screenshots/devsecops/sonar-04-verify-postgresql.png)

#### Configuring vm.max_map_count and fs.file-max
![Configuring vm.max_map_count and fs.file-max](screenshots/devsecops/sonar-05-kernel-sysctl.png)

#### Configuring ulimits for SonarQube
![Configuring ulimits for SonarQube](screenshots/devsecops/sonar-06-ulimits.png)

#### Creating dedicated sonar system user
![Creating dedicated sonar system user](screenshots/devsecops/sonar-07-dedicated-user.png)

#### Installing SonarQube Community edition in /opt
![Installing SonarQube Community edition in /opt](screenshots/devsecops/sonar-08-install-sonarqube.png)

#### Inspecting sonar.properties configuration
![Inspecting sonar.properties configuration](screenshots/devsecops/sonar-09-config-properties.png)

#### Configuring SonarQube PostgreSQL JDBC URL
![Configuring SonarQube PostgreSQL JDBC URL](screenshots/devsecops/sonar-10-config-postgres-jdbc.png)

#### Creating SonarQube systemd service unit
![Creating SonarQube systemd service unit](screenshots/devsecops/sonar-11-systemd-service.png)

#### Logging into SonarQube UI
![Logging into SonarQube UI](screenshots/devsecops/sonar-12-login.png)

#### Creating dedicated jenkins-sonar CI user
![Creating dedicated jenkins-sonar CI user](screenshots/devsecops/sonar-13-create-ci-user.png)

#### Granting Execute Analysis permissions to CI user
![Granting Execute Analysis permissions to CI user](screenshots/devsecops/sonar-14-grant-permissions.png)

#### Generating SonarQube token for Jenkins
![Generating SonarQube token for Jenkins](screenshots/devsecops/sonar-15-generate-token.png)

#### SonarQube create local project screen
![SonarQube create local project screen](screenshots/devsecops/sonar-16-project-create-page.png)

#### Selecting Clean as You Code baseline configuration
![Selecting Clean as You Code baseline configuration](screenshots/devsecops/sonar-17-default-quality-config.png)

</details>

<details>
<summary><strong>Phase 5: DevSecOps Tools (Trivy, Docker, AWS CLI, Maven, SonarScanner) & Credentials (14 screenshots)</strong></summary>

#### Installing Trivy repository key on Agent (Part 1)
![Installing Trivy repository key on Agent (Part 1)](screenshots/devsecops/tools-01-install-trivy-1.png)

#### Installing Trivy binary on Agent (Part 2)
![Installing Trivy binary on Agent (Part 2)](screenshots/devsecops/tools-02-install-trivy-2.png)

#### Installing AWS CLI v2 on Jenkins Agent
![Installing AWS CLI v2 on Jenkins Agent](screenshots/devsecops/tools-03-install-aws-cli.png)

#### Verifying AWS CLI version on Jenkins Agent
![Verifying AWS CLI version on Jenkins Agent](screenshots/devsecops/tools-04-verify-aws-cli.png)

#### Installing Docker Engine on Jenkins Agent
![Installing Docker Engine on Jenkins Agent](screenshots/devsecops/tools-05-install-docker.png)

#### Adding jenkins/ubuntu user to docker group
![Adding jenkins/ubuntu user to docker group](screenshots/devsecops/tools-06-add-docker-group.png)

#### Configuring Maven-3.9 in Jenkins Tools
![Configuring Maven-3.9 in Jenkins Tools](screenshots/devsecops/tools-07-jenkins-maven-tool.png)

#### Configuring Node-20 in Jenkins Tools
![Configuring Node-20 in Jenkins Tools](screenshots/devsecops/tools-08-jenkins-nodejs-tool.png)

#### Configuring SonarScanner plugin in Jenkins Tools
![Configuring SonarScanner plugin in Jenkins Tools](screenshots/devsecops/tools-09-jenkins-sonar-plugin.png)

#### Adding GitHub credential type in Jenkins
![Adding GitHub credential type in Jenkins](screenshots/devsecops/tools-10-cred-github-1.png)

#### Configuring GitHub username/token credential
![Configuring GitHub username/token credential](screenshots/devsecops/tools-11-cred-github-2.png)

#### Selecting Secret text for SonarQube credential
![Selecting Secret text for SonarQube credential](screenshots/devsecops/tools-12-cred-sonar-1.png)

#### Configuring sonarqube-token Secret text in Jenkins
![Configuring sonarqube-token Secret text in Jenkins](screenshots/devsecops/tools-13-cred-sonar-2.png)

#### Generating withCredentials Groovy snippet in Jenkins
![Generating withCredentials Groovy snippet in Jenkins](screenshots/devsecops/tools-14-sonar-snippet-gen.png)

</details>


---

## Project Structure & Data Pipeline

```text
src/main/java/com/driverspecs/
  controller/WebController.java     # Route handling
  service/WiperDataService.java     # In-memory CSV loading & lookup logic
  config/RateLimitingConfig.java    # Per-IP rate limiting (Bucket4j)

pipeline/
  detect_anomalies.py               # Flags suspicious CSV entries
  auto_heal.py                      # Auto-corrects sandwiched & dominant-pair anomalies
  multi_source_validator.py         # Cross-validates against 3 sources via consensus voting

Dockerfile                          # Multi-stage build (Maven 3.9 -> JRE 17 Alpine)
docker-compose.yml                  # App + Nginx + Certbot
nginx.conf                          # TLS 1.2/1.3 reverse proxy + rate limiting
Jenkinsfile                         # DevSecOps CI/CD pipeline
```

### Key Application Design Decisions
* **Flat-file over a database:** The dataset is read-only and fits comfortably in memory, giving sub-millisecond `HashMap` lookups with zero DB overhead.
* **No JS framework:** Vanilla HTML/CSS/JS keeps pages fast and dependency-free.
* **Offline Python pipeline:** Data validation scripts run locally when updating the dataset rather than bloating the production Java container.

---

## Running Locally

**With Maven (Java 17+, Maven 3.9+):**
```bash
mvn spring-boot:run
# -> http://localhost:8080
```

**With Docker Compose:**
```bash
docker compose up --build
```
