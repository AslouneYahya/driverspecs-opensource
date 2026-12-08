# DriverSpecs

Vehicle wiper blade size lookup covering **30,000+ vehicles (1990–2026)** — built with **Java 17 / Spring Boot 3**, **Thymeleaf**, **Bucket4j** rate limiting, in-memory CSV indexing, a **Python 3** data validation pipeline, and **Nginx + Docker Compose**.

---

## Pipeline Results & SonarQube

![DriverSpecs Pipeline Success & Archived Artifacts](screenshots/devsecops/pipe-05-driverspecs-pipeline-result.png)

![DriverSpecs SonarQube Summary](screenshots/devsecops/pipe-03-driverspecs-sonar-summary.png)

**DriverSpecs SonarQube Quality Gate** &nbsp;|&nbsp; **AWS ECR Repository (driverspecs-devsecops)**

<p>
  <img src="screenshots/devsecops/pipe-04-driverspecs-sonar-qg.png" alt="DriverSpecs SonarQube Quality Gate" width="49%" />
  <img src="screenshots/devsecops/aws-15-driverspecs-ecr-repo.png" alt="AWS ECR Repository (driverspecs-devsecops)" width="49%" />
</p>

**Create driverspecs-devsecops Pipeline Job** &nbsp;|&nbsp; **Configure DriverSpecs Project in SonarQube**

<p>
  <img src="screenshots/devsecops/pipe-01-driverspecs-job-create.png" alt="Create driverspecs-devsecops Pipeline Job" width="49%" />
  <img src="screenshots/devsecops/pipe-02-driverspecs-sonar-project.png" alt="Configure DriverSpecs Project in SonarQube" width="49%" />
</p>


---

## DevSecOps CI/CD Pipeline (`Jenkinsfile`)

`mvn clean compile` runs first to populate `~/.m2/repository` and `target/classes/`, allowing Trivy FS to run with `--offline-scan` (avoiding Maven Central `429` rate limits) and SonarQube to inspect bytecode. `TMPDIR=/var/tmp` redirects Trivy's Java DB download onto the 30 GB EBS volume.

```mermaid
flowchart TD
    G["Git Push -> Jenkins (devsecops Agent)"] --> C["1. Build & Compile
(mvn clean compile)"]
    C --> SCA["2. Trivy FS Scan
(--offline-scan -> trivy-fs-report.json)"]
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
    PUSH --> ART["Archive Reports, SBOM, Compose & Nginx"]
```

---

## AWS Infrastructure & Security Groups

![All 6 AWS EC2 Instances (c7i-flex.large)](screenshots/devsecops/aws-01-all-ec2-instances.png)

**Jenkins Controller EC2** &nbsp;|&nbsp; **Jenkins Controller Security Group**

<p>
  <img src="screenshots/devsecops/aws-02-jenkins-controller-ec2.png" alt="Jenkins Controller EC2" width="49%" />
  <img src="screenshots/devsecops/aws-03-jenkins-controller-sg.png" alt="Jenkins Controller Security Group" width="49%" />
</p>

**Jenkins Agent (devsecops) EC2** &nbsp;|&nbsp; **Jenkins Agent Security Group**

<p>
  <img src="screenshots/devsecops/aws-04-jenkins-agent-ec2.png" alt="Jenkins Agent (devsecops) EC2" width="49%" />
  <img src="screenshots/devsecops/aws-05-jenkins-agent-sg.png" alt="Jenkins Agent Security Group" width="49%" />
</p>

**SonarQube EC2** &nbsp;|&nbsp; **SonarQube Security Group (Port 9000)**

<p>
  <img src="screenshots/devsecops/aws-06-sonarqube-ec2.png" alt="SonarQube EC2" width="49%" />
  <img src="screenshots/devsecops/aws-07-sonarqube-sg.png" alt="SonarQube Security Group (Port 9000)" width="49%" />
</p>

**OWASP ZAP Security Group** &nbsp;|&nbsp; **Agent IAM Role (Step 1)**

<p>
  <img src="screenshots/devsecops/aws-08-dast-zap-sg.png" alt="OWASP ZAP Security Group" width="49%" />
  <img src="screenshots/devsecops/aws-09-iam-role-agent-1.png" alt="Agent IAM Role (Step 1)" width="49%" />
</p>

**Agent IAM Role (Step 2)** &nbsp;|&nbsp; **Agent IAM Role (Step 3)**

<p>
  <img src="screenshots/devsecops/aws-10-iam-role-agent-2.png" alt="Agent IAM Role (Step 2)" width="49%" />
  <img src="screenshots/devsecops/aws-11-iam-role-agent-3.png" alt="Agent IAM Role (Step 3)" width="49%" />
</p>

**Agent IAM Role (Step 4)** &nbsp;|&nbsp; **DriverSpecs Staging EC2**

<p>
  <img src="screenshots/devsecops/aws-12-iam-role-agent-4.png" alt="Agent IAM Role (Step 4)" width="49%" />
  <img src="screenshots/devsecops/aws-13-driverspecs-stg-ec2.png" alt="DriverSpecs Staging EC2" width="49%" />
</p>

**DriverSpecs Staging Security Group**

<p><img src="screenshots/devsecops/aws-14-driverspecs-stg-sg.png" alt="DriverSpecs Staging Security Group" width="75%" /></p>


### SSH Access & Host Setup

**Local SSH Key Setup (chmod 400)** &nbsp;|&nbsp; **SSH to Jenkins Controller**

<p>
  <img src="screenshots/devsecops/ssh-01-move-private-key.png" alt="Local SSH Key Setup (chmod 400)" width="49%" />
  <img src="screenshots/devsecops/ssh-02-to-controller.png" alt="SSH to Jenkins Controller" width="49%" />
</p>

**SSH to Jenkins Agent** &nbsp;|&nbsp; **SSH to SonarQube**

<p>
  <img src="screenshots/devsecops/ssh-03-to-agent.png" alt="SSH to Jenkins Agent" width="49%" />
  <img src="screenshots/devsecops/ssh-04-to-sonarqube.png" alt="SSH to SonarQube" width="49%" />
</p>

**SSH to OWASP ZAP** &nbsp;|&nbsp; **SSH to DriverSpecs Staging EC2**

<p>
  <img src="screenshots/devsecops/ssh-05-to-dast-zap.png" alt="SSH to OWASP ZAP" width="49%" />
  <img src="screenshots/devsecops/ssh-06-to-driverspecs.png" alt="SSH to DriverSpecs Staging EC2" width="49%" />
</p>


---

## Jenkins Controller & Agent Setup

![Jenkins Agent Connected Online](screenshots/devsecops/jenkins-22-agent-connected.png)

**Install Java JDK on Controller** &nbsp;|&nbsp; **Add Jenkins Apt Repository**

<p>
  <img src="screenshots/devsecops/jenkins-01-install-java-jdk.png" alt="Install Java JDK on Controller" width="49%" />
  <img src="screenshots/devsecops/jenkins-02-repo-link.png" alt="Add Jenkins Apt Repository" width="49%" />
</p>

**Install Jenkins Package** &nbsp;|&nbsp; **Configure System Timezone**

<p>
  <img src="screenshots/devsecops/jenkins-03-install-jenkins.png" alt="Install Jenkins Package" width="49%" />
  <img src="screenshots/devsecops/jenkins-04-set-timezone.png" alt="Configure System Timezone" width="49%" />
</p>

**Start Jenkins Daemon** &nbsp;|&nbsp; **Read initialAdminPassword**

<p>
  <img src="screenshots/devsecops/jenkins-05-start-daemon.png" alt="Start Jenkins Daemon" width="49%" />
  <img src="screenshots/devsecops/jenkins-06-initial-admin-pwd.png" alt="Read initialAdminPassword" width="49%" />
</p>

**Unlock Jenkins UI** &nbsp;|&nbsp; **Install Suggested Plugins**

<p>
  <img src="screenshots/devsecops/jenkins-07-unlock-controller.png" alt="Unlock Jenkins UI" width="49%" />
  <img src="screenshots/devsecops/jenkins-08-install-plugins.png" alt="Install Suggested Plugins" width="49%" />
</p>

**Create Admin User** &nbsp;|&nbsp; **Configure Jenkins URL**

<p>
  <img src="screenshots/devsecops/jenkins-09-create-admin-user.png" alt="Create Admin User" width="49%" />
  <img src="screenshots/devsecops/jenkins-10-configure-url.png" alt="Configure Jenkins URL" width="49%" />
</p>

**Install JDK on Agent** &nbsp;|&nbsp; **Create Dedicated jenkins User**

<p>
  <img src="screenshots/devsecops/jenkins-11-agent-install-jdk.png" alt="Install JDK on Agent" width="49%" />
  <img src="screenshots/devsecops/jenkins-12-agent-create-user.png" alt="Create Dedicated jenkins User" width="49%" />
</p>

**Generate Ed25519 Key on Controller** &nbsp;|&nbsp; **Authorize Key on Agent**

<p>
  <img src="screenshots/devsecops/jenkins-13-controller-ssh-keygen.png" alt="Generate Ed25519 Key on Controller" width="49%" />
  <img src="screenshots/devsecops/jenkins-14-agent-authorized-keys.png" alt="Authorize Key on Agent" width="49%" />
</p>

**Test SSH Controller -> Agent** &nbsp;|&nbsp; **Add Permanent Node in Jenkins**

<p>
  <img src="screenshots/devsecops/jenkins-15-test-ssh-to-agent.png" alt="Test SSH Controller -> Agent" width="49%" />
  <img src="screenshots/devsecops/jenkins-16-ui-add-agent.png" alt="Add Permanent Node in Jenkins" width="49%" />
</p>

**Set Remote Root & devsecops Label** &nbsp;|&nbsp; **Select SSH Private Key Type**

<p>
  <img src="screenshots/devsecops/jenkins-17-ui-agent-label-dir.png" alt="Set Remote Root & devsecops Label" width="49%" />
  <img src="screenshots/devsecops/jenkins-18-ui-agent-key-1.png" alt="Select SSH Private Key Type" width="49%" />
</p>

**Add SSH Key Credential** &nbsp;|&nbsp; **Link Agent Private IP & Key**

<p>
  <img src="screenshots/devsecops/jenkins-19-ui-agent-key-2.png" alt="Add SSH Key Credential" width="49%" />
  <img src="screenshots/devsecops/jenkins-20-ui-link-private-ip.png" alt="Link Agent Private IP & Key" width="49%" />
</p>

**Fetch Agent Host Key**

<p><img src="screenshots/devsecops/jenkins-21-fetch-host-key.png" alt="Fetch Agent Host Key" width="75%" /></p>


---

## SonarQube + PostgreSQL Setup

**Install Java on SonarQube EC2** &nbsp;|&nbsp; **Install PostgreSQL**

<p>
  <img src="screenshots/devsecops/sonar-01-install-jre.png" alt="Install Java on SonarQube EC2" width="49%" />
  <img src="screenshots/devsecops/sonar-02-install-postgresql.png" alt="Install PostgreSQL" width="49%" />
</p>

**Create SonarQube DB & Role** &nbsp;|&nbsp; **Verify PostgreSQL Status**

<p>
  <img src="screenshots/devsecops/sonar-03-setup-postgresql.png" alt="Create SonarQube DB & Role" width="49%" />
  <img src="screenshots/devsecops/sonar-04-verify-postgresql.png" alt="Verify PostgreSQL Status" width="49%" />
</p>

**Tune vm.max_map_count & file-max** &nbsp;|&nbsp; **Configure Process ulimits**

<p>
  <img src="screenshots/devsecops/sonar-05-kernel-sysctl.png" alt="Tune vm.max_map_count & file-max" width="49%" />
  <img src="screenshots/devsecops/sonar-06-ulimits.png" alt="Configure Process ulimits" width="49%" />
</p>

**Create sonar System User** &nbsp;|&nbsp; **Extract SonarQube in /opt**

<p>
  <img src="screenshots/devsecops/sonar-07-dedicated-user.png" alt="Create sonar System User" width="49%" />
  <img src="screenshots/devsecops/sonar-08-install-sonarqube.png" alt="Extract SonarQube in /opt" width="49%" />
</p>

**Inspect sonar.properties** &nbsp;|&nbsp; **Configure PostgreSQL JDBC URL**

<p>
  <img src="screenshots/devsecops/sonar-09-config-properties.png" alt="Inspect sonar.properties" width="49%" />
  <img src="screenshots/devsecops/sonar-10-config-postgres-jdbc.png" alt="Configure PostgreSQL JDBC URL" width="49%" />
</p>

**Create SonarQube systemd Service** &nbsp;|&nbsp; **SonarQube First Login**

<p>
  <img src="screenshots/devsecops/sonar-11-systemd-service.png" alt="Create SonarQube systemd Service" width="49%" />
  <img src="screenshots/devsecops/sonar-12-login.png" alt="SonarQube First Login" width="49%" />
</p>

**Create jenkins-sonar CI User** &nbsp;|&nbsp; **Grant Execute Analysis Permission**

<p>
  <img src="screenshots/devsecops/sonar-13-create-ci-user.png" alt="Create jenkins-sonar CI User" width="49%" />
  <img src="screenshots/devsecops/sonar-14-grant-permissions.png" alt="Grant Execute Analysis Permission" width="49%" />
</p>

**Generate CI Analysis Token** &nbsp;|&nbsp; **Create Local Project Screen**

<p>
  <img src="screenshots/devsecops/sonar-15-generate-token.png" alt="Generate CI Analysis Token" width="49%" />
  <img src="screenshots/devsecops/sonar-16-project-create-page.png" alt="Create Local Project Screen" width="49%" />
</p>

**Clean as You Code Baseline**

<p><img src="screenshots/devsecops/sonar-17-default-quality-config.png" alt="Clean as You Code Baseline" width="75%" /></p>


---

## Agent Tooling & Credentials

**Add Trivy Repo Key** &nbsp;|&nbsp; **Install Trivy Binary**

<p>
  <img src="screenshots/devsecops/tools-01-install-trivy-1.png" alt="Add Trivy Repo Key" width="49%" />
  <img src="screenshots/devsecops/tools-02-install-trivy-2.png" alt="Install Trivy Binary" width="49%" />
</p>

**Install AWS CLI v2** &nbsp;|&nbsp; **Verify AWS CLI**

<p>
  <img src="screenshots/devsecops/tools-03-install-aws-cli.png" alt="Install AWS CLI v2" width="49%" />
  <img src="screenshots/devsecops/tools-04-verify-aws-cli.png" alt="Verify AWS CLI" width="49%" />
</p>

**Install Docker Engine** &nbsp;|&nbsp; **Add Users to docker Group**

<p>
  <img src="screenshots/devsecops/tools-05-install-docker.png" alt="Install Docker Engine" width="49%" />
  <img src="screenshots/devsecops/tools-06-add-docker-group.png" alt="Add Users to docker Group" width="49%" />
</p>

**Configure Maven-3.9 Tool** &nbsp;|&nbsp; **Configure Node-20 Tool**

<p>
  <img src="screenshots/devsecops/tools-07-jenkins-maven-tool.png" alt="Configure Maven-3.9 Tool" width="49%" />
  <img src="screenshots/devsecops/tools-08-jenkins-nodejs-tool.png" alt="Configure Node-20 Tool" width="49%" />
</p>

**Configure SonarScanner Plugin** &nbsp;|&nbsp; **Add GitHub Credential Type**

<p>
  <img src="screenshots/devsecops/tools-09-jenkins-sonar-plugin.png" alt="Configure SonarScanner Plugin" width="49%" />
  <img src="screenshots/devsecops/tools-10-cred-github-1.png" alt="Add GitHub Credential Type" width="49%" />
</p>

**Save GitHub Credential** &nbsp;|&nbsp; **Add Sonar Secret Text Type**

<p>
  <img src="screenshots/devsecops/tools-11-cred-github-2.png" alt="Save GitHub Credential" width="49%" />
  <img src="screenshots/devsecops/tools-12-cred-sonar-1.png" alt="Add Sonar Secret Text Type" width="49%" />
</p>

**Save Sonar Token Credential** &nbsp;|&nbsp; **Generate withCredentials Snippet**

<p>
  <img src="screenshots/devsecops/tools-13-cred-sonar-2.png" alt="Save Sonar Token Credential" width="49%" />
  <img src="screenshots/devsecops/tools-14-sonar-snippet-gen.png" alt="Generate withCredentials Snippet" width="49%" />
</p>


---

## Running Locally

```bash
# Maven
mvn spring-boot:run

# Docker Compose (App + Nginx + Certbot)
docker compose up --build
```
