"""
VPC Network Stack
=================
Resources created:
  - VPC                  (CIDR: 10.0.0.0/24)
  - Public Subnet        (10.0.0.0/25  — AZ-a)
  - Private Subnet       (10.0.0.128/25 — AZ-a)
  - Internet Gateway     (attached to VPC)
  - Elastic IP           (for NAT Gateway)
  - NAT Gateway          (in public subnet)
  - Public Route Table   (0.0.0.0/0 → IGW)
  - Private Route Table  (0.0.0.0/0 → NAT GW)
  - VPC Flow Logs        (to CloudWatch Logs)
  - IAM Role             (for Flow Logs → CloudWatch)
  - CloudWatch Log Group (flow log destination)
"""

from aws_cdk import (
    Stack,
    CfnOutput,
    Tags,
    RemovalPolicy,
    Duration,
    aws_ec2 as ec2,
    aws_logs as logs,
    aws_iam as iam,
)
from constructs import Construct


class VpcNetworkStack(Stack):
    """Creates a complete, production-ready VPC network."""

    # ── CIDR plan ──────────────────────────────────────────────────────────
    VPC_CIDR        = "10.0.0.0/24"   # 256 addresses total
    PUBLIC_CIDR     = "10.0.0.0/25"   # 128 addresses  (10.0.0.0  – 10.0.0.127)
    PRIVATE_CIDR    = "10.0.0.128/25" # 128 addresses  (10.0.0.128 – 10.0.0.255)
    # ───────────────────────────────────────────────────────────────────────

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # ── 1. VPC ─────────────────────────────────────────────────────────
        vpc = ec2.CfnVPC(
            self, "Vpc",
            cidr_block=self.VPC_CIDR,
            enable_dns_hostnames=True,
            enable_dns_support=True,
            tags=[{"key": "Name", "value": "kiro-vpc"}],
        )

        # ── 2. Subnets ─────────────────────────────────────────────────────
        # Resolve the first AZ at deploy time via Fn::Select
        az = Stack.of(self).availability_zones[0]

        public_subnet = ec2.CfnSubnet(
            self, "PublicSubnet",
            vpc_id=vpc.ref,
            cidr_block=self.PUBLIC_CIDR,
            availability_zone=az,
            map_public_ip_on_launch=True,
            tags=[{"key": "Name", "value": "kiro-public-subnet"},
                  {"key": "Type", "value": "Public"}],
        )

        private_subnet = ec2.CfnSubnet(
            self, "PrivateSubnet",
            vpc_id=vpc.ref,
            cidr_block=self.PRIVATE_CIDR,
            availability_zone=az,
            map_public_ip_on_launch=False,
            tags=[{"key": "Name", "value": "kiro-private-subnet"},
                  {"key": "Type", "value": "Private"}],
        )

        # ── 3. Internet Gateway ────────────────────────────────────────────
        igw = ec2.CfnInternetGateway(
            self, "InternetGateway",
            tags=[{"key": "Name", "value": "kiro-igw"}],
        )

        ec2.CfnVPCGatewayAttachment(
            self, "IgwAttachment",
            vpc_id=vpc.ref,
            internet_gateway_id=igw.ref,
        )

        # ── 4. Elastic IP + NAT Gateway ────────────────────────────────────
        eip = ec2.CfnEIP(
            self, "NatEip",
            domain="vpc",
            tags=[{"key": "Name", "value": "kiro-nat-eip"}],
        )

        nat_gateway = ec2.CfnNatGateway(
            self, "NatGateway",
            subnet_id=public_subnet.ref,
            allocation_id=eip.attr_allocation_id,
            tags=[{"key": "Name", "value": "kiro-nat-gw"}],
        )
        # NAT GW depends on the IGW being attached first
        nat_gateway.add_dependency(igw)

        # ── 5. Route Tables ────────────────────────────────────────────────

        # --- Public route table ---
        public_rt = ec2.CfnRouteTable(
            self, "PublicRouteTable",
            vpc_id=vpc.ref,
            tags=[{"key": "Name", "value": "kiro-public-rt"}],
        )

        # Default route → IGW
        ec2.CfnRoute(
            self, "PublicDefaultRoute",
            route_table_id=public_rt.ref,
            destination_cidr_block="0.0.0.0/0",
            gateway_id=igw.ref,
        )

        # Associate public subnet with public RT
        ec2.CfnSubnetRouteTableAssociation(
            self, "PublicSubnetRtAssoc",
            subnet_id=public_subnet.ref,
            route_table_id=public_rt.ref,
        )

        # --- Private route table ---
        private_rt = ec2.CfnRouteTable(
            self, "PrivateRouteTable",
            vpc_id=vpc.ref,
            tags=[{"key": "Name", "value": "kiro-private-rt"}],
        )

        # Default route → NAT Gateway
        ec2.CfnRoute(
            self, "PrivateDefaultRoute",
            route_table_id=private_rt.ref,
            destination_cidr_block="0.0.0.0/0",
            nat_gateway_id=nat_gateway.ref,
        )

        # Associate private subnet with private RT
        ec2.CfnSubnetRouteTableAssociation(
            self, "PrivateSubnetRtAssoc",
            subnet_id=private_subnet.ref,
            route_table_id=private_rt.ref,
        )

        # ── 6. VPC Flow Logs ───────────────────────────────────────────────

        # CloudWatch Log Group (retain 90 days)
        flow_log_group = logs.LogGroup(
            self, "VpcFlowLogGroup",
            log_group_name="/aws/vpc/flow-logs/kiro-vpc",
            retention=logs.RetentionDays.THREE_MONTHS,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # IAM Role allowing VPC Flow Logs to write to CloudWatch
        flow_log_role = iam.Role(
            self, "VpcFlowLogRole",
            assumed_by=iam.ServicePrincipal("vpc-flow-logs.amazonaws.com"),
            description="Allows VPC Flow Logs to publish to CloudWatch Logs",
        )

        flow_log_group.grant_write(flow_log_role)

        # Additional permissions required by the Flow Logs service
        flow_log_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "logs:CreateLogGroup",
                    "logs:CreateLogStream",
                    "logs:PutLogEvents",
                    "logs:DescribeLogGroups",
                    "logs:DescribeLogStreams",
                ],
                resources=["*"],
            )
        )

        # Flow Log resource (ALL traffic: ACCEPT + REJECT)
        ec2.CfnFlowLog(
            self, "VpcFlowLog",
            resource_id=vpc.ref,
            resource_type="VPC",
            traffic_type="ALL",
            log_destination_type="cloud-watch-logs",
            log_group_name=flow_log_group.log_group_name,
            deliver_logs_permission_arn=flow_log_role.role_arn,
            log_format=(
                "${version} ${account-id} ${interface-id} ${srcaddr} ${dstaddr} "
                "${srcport} ${dstport} ${protocol} ${packets} ${bytes} "
                "${start} ${end} ${action} ${log-status}"
            ),
            tags=[{"key": "Name", "value": "kiro-vpc-flow-log"}],
        )

        # ── 7. Stack Outputs ───────────────────────────────────────────────
        CfnOutput(self, "VpcId",
                  value=vpc.ref,
                  description="VPC ID",
                  export_name="KiroVpcId")

        CfnOutput(self, "VpcCidr",
                  value=self.VPC_CIDR,
                  description="VPC CIDR block",
                  export_name="KiroVpcCidr")

        CfnOutput(self, "PublicSubnetId",
                  value=public_subnet.ref,
                  description="Public Subnet ID",
                  export_name="KiroPublicSubnetId")

        CfnOutput(self, "PrivateSubnetId",
                  value=private_subnet.ref,
                  description="Private Subnet ID",
                  export_name="KiroPrivateSubnetId")

        CfnOutput(self, "InternetGatewayId",
                  value=igw.ref,
                  description="Internet Gateway ID",
                  export_name="KiroIgwId")

        CfnOutput(self, "NatGatewayId",
                  value=nat_gateway.ref,
                  description="NAT Gateway ID",
                  export_name="KiroNatGwId")

        CfnOutput(self, "NatEipAddress",
                  value=eip.ref,
                  description="Elastic IP address for NAT Gateway",
                  export_name="KiroNatEip")

        CfnOutput(self, "PublicRouteTableId",
                  value=public_rt.ref,
                  description="Public Route Table ID",
                  export_name="KiroPublicRtId")

        CfnOutput(self, "PrivateRouteTableId",
                  value=private_rt.ref,
                  description="Private Route Table ID",
                  export_name="KiroPrivateRtId")

        CfnOutput(self, "FlowLogGroupName",
                  value=flow_log_group.log_group_name,
                  description="CloudWatch Log Group for VPC Flow Logs",
                  export_name="KiroFlowLogGroup")
