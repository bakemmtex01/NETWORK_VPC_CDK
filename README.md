# AWS VPC Network — CDK (Python)

Built with **AWS CDK v2** and **Kiro AI**.

## Architecture

```
10.0.0.0/24  (VPC)
│
├── 10.0.0.0/25   Public Subnet  (AZ-a)
│     ├── Internet Gateway  ──► Internet
│     └── NAT Gateway (Elastic IP)
│
└── 10.0.0.128/25  Private Subnet (AZ-a)
      └── Route → NAT Gateway → Internet
```

### Resources Deployed

| Resource | Details |
|---|---|
| VPC | `10.0.0.0/24`, DNS hostnames + support enabled |
| Public Subnet | `10.0.0.0/25`, auto-assign public IPs |
| Private Subnet | `10.0.0.128/25`, no public IPs |
| Internet Gateway | Attached to VPC |
| Elastic IP | Allocated for NAT Gateway |
| NAT Gateway | Placed in public subnet |
| Public Route Table | `0.0.0.0/0` → Internet Gateway |
| Private Route Table | `0.0.0.0/0` → NAT Gateway |
| VPC Flow Logs | ALL traffic → CloudWatch Logs (90-day retention) |
| IAM Role | Grants Flow Logs service write access to CloudWatch |

---

## Prerequisites

- Python 3.9+
- AWS CDK v2: `npm install -g aws-cdk`
- AWS CLI configured: `aws configure`
- AWS account bootstrapped: `cdk bootstrap`

---our

## Quick Start

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Synthesise CloudFormation template (no AWS calls)
cdk synth

# 4. Review the diff against your AWS account
cdk diff

# 5. Deploy
cdk deploy

# Tear down when done
cdk destroy
```

### Deploy to a specific account/region

```bash
cdk deploy \
  --context account=123456789012 \
  --context region=eu-west-1
```

---

## Stack Outputs

After deployment the following values are exported and visible in the
CloudFormation console:

| Export Name | Description |
|---|---|
| `KiroVpcId` | VPC ID |
| `KiroVpcCidr` | VPC CIDR (`10.0.0.0/24`) |
| `KiroPublicSubnetId` | Public Subnet ID |
| `KiroPrivateSubnetId` | Private Subnet ID |
| `KiroIgwId` | Internet Gateway ID |
| `KiroNatGwId` | NAT Gateway ID |
| `KiroNatEip` | Elastic IP for NAT Gateway |
| `KiroPublicRtId` | Public Route Table ID |
| `KiroPrivateRtId` | Private Route Table ID |
| `KiroFlowLogGroup` | CloudWatch Log Group name | new branch setup

---

## Cost Notes

- **NAT Gateway** is the main cost driver (~$0.045/hr + data processing).
- **Elastic IP** incurs charges when not associated with a running instance.
- **VPC Flow Logs** → CloudWatch Logs ingestion and storage fees apply.
- Run `cdk destroy` to remove all resources when not in use.

---

## Project Structure

```
network_vpc_cdk/
├── app.py                  # CDK app entry point
├── cdk.json                # CDK configuration
├── requirements.txt        # Python dependencies
├── setup.py
├── README.md
└── vpc_stack/
    ├── __init__.py
    └── vpc_stack.py        # VPC stack definition
```
# NETWORK_VPC_CDK
