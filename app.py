#!/usr/bin/env python3
"""
AWS VPC Network CDK Application
Builds a production-ready VPC with public/private subnets,
Internet Gateway, NAT Gateway, Route Tables, and VPC Flow Logs.
"""

import aws_cdk as cdk
from vpc_stack.vpc_stack import VpcNetworkStack

app = cdk.App()

VpcNetworkStack(
    app,
    "VpcNetworkStack",
    env=cdk.Environment(
        account=app.node.try_get_context("account"),
        region=app.node.try_get_context("region") or "us-east-1",
    ),
    description="AWS VPC Network: public/private subnets, IGW, NAT GW, route tables, flow logs",
)

app.synth()
