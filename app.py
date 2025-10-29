#!/usr/bin/env python3
import os
import aws_cdk as cdk
from items_stack import ItemsStack

app = cdk.App()

environment = app.node.try_get_context("environment") or "dev"
region = os.environ.get("CDK_DEFAULT_REGION", "eu-central-1")
account = os.environ.get("CDK_DEFAULT_ACCOUNT", os.environ.get("AWS_ACCOUNT_ID"))

ItemsStack(app, f"cce-items-{environment}",
    env=cdk.Environment(
        account=account,
        region=region
    ),
    environment=environment,
    description="Serverless items API",
    tags={
        "Environment": environment,
        "Project": "CCE-Challenge"
    }
)

app.synth()