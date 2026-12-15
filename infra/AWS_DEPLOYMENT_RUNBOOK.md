# AU Saarthi — AWS Sandbox Deployment & Cost Guardrail Runbook

This runbook follows every rule in the **AUreka / Searce Participant Guide** (`USD 100` budget, `ap-south-1` Mumbai only, IAM Identity Center SSO, no static access keys).

## 1. Cost-Safe Architecture Choices
- **Used (Pay-Per-Use, $0 Idle):** AWS Lambda, API Gateway HTTP API, S3 (private), DynamoDB (`PAY_PER_REQUEST`, 7-day TTL), CloudWatch Logs (`7-day retention`), Amazon Bedrock on-demand (`maxTokens: 450`), SSM Parameter Store (`SecureString`).
- **Explicitly Avoided (Per Guide Section 7.1):** No OpenSearch Serverless, no NAT Gateway, no EKS, no RDS, no Load Balancers, no SageMaker endpoints, no Bedrock provisioned throughput.
- **Estimated Hackathon Cost:** Under **$2–$5 USD** total (well below the `$15` first alert and `$90` safety ceiling).

## 2. First-Time SSO Login (Team Leader / Members)
```powershell
aws configure sso
# SSO session name: au-hackathon
# SSO start URL: https://au-sfb-poc.awsapps.com/start
# SSO region: ap-south-1
# Account & role: AU-SFB-TeamNN / TeamDeveloper
# Default client region: ap-south-1
# Profile name: team

aws sso login --profile team
aws sts get-caller-identity --profile team
```

## 3. Store Optional ChatGPT / OpenAI Key Securely (If Granted)
Never commit API keys to Git or put them in plain env vars inside `template.yaml`:
```powershell
aws ssm put-parameter --name "/au-saarthi/openai-api-key" --type "SecureString" --value "YOUR_KEY" --region ap-south-1 --profile team
```

## 4. Build & Deploy in Mumbai (`ap-south-1`)
```powershell
sam build -t infra/template.yaml
sam deploy --guided --stack-name au-saarthi-mvp --region ap-south-1 --profile team --capabilities CAPABILITY_IAM
```

## 5. End-of-Hackathon Cleanup (One Command)
```powershell
# Empty S3 bucket first if non-empty, then delete entire stack cleanly:
sam delete --stack-name au-saarthi-mvp --region ap-south-1 --profile team
```
