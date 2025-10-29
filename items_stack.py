from aws_cdk import (
    Stack,
    Duration,
    RemovalPolicy,
    CfnOutput,
    aws_lambda as lambda_,
    aws_apigateway as apigateway,
    aws_dynamodb as dynamodb,
    aws_s3 as s3,
    aws_events as events,
    aws_events_targets as targets,
)
from constructs import Construct

class ItemsStack(Stack):
    def __init__(self, scope: Construct, id: str, environment: str, **kwargs) -> None:
        super().__init__(scope, id, **kwargs)

        # DynamoDB
        items_table = dynamodb.Table(
            self, "Items",
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            partition_key=dynamodb.Attribute(
                name="id",
                type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="created_at",
                type=dynamodb.AttributeType.STRING
            ),
            point_in_time_recovery=True,
            removal_policy=RemovalPolicy.DESTROY
        )

        # Index for queries
        items_table.add_global_secondary_index(
            index_name="pk-created_at-index",
            partition_key=dynamodb.Attribute(
                name="pk",
                type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="created_at",
                type=dynamodb.AttributeType.STRING
            )
        )

        # Reports bucket
        reports_bucket = s3.Bucket(
            self, "Summaries",
            encryption=s3.BucketEncryption.S3_MANAGED,
            lifecycle_rules=[s3.LifecycleRule(
                id="delete-old-reports",
                expiration=Duration.days(90),
                enabled=True
            )],
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True
        )

        # Lambda
        items_function = lambda_.Function(
            self, "Function",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="handler.handler",
            code=lambda_.Code.from_asset("src"),
            memory_size=512,
            timeout=Duration.seconds(30),
            environment={
                "ITEMS_TABLE": items_table.table_name,
                "REPORTS_BUCKET": reports_bucket.bucket_name,
                "ENVIRONMENT": environment
            }
        )

        items_table.grant_read_write_data(items_function)
        reports_bucket.grant_read_write(items_function)

        # API Gateway
        api = apigateway.RestApi(
            self, "Api",
            rest_api_name=f"items-api-{environment}",
            description="Items API",
            deploy_options=apigateway.StageOptions(
                stage_name=environment,
                tracing_enabled=True,
                metrics_enabled=True,
                logging_level=apigateway.MethodLoggingLevel.ERROR
            ),
            default_cors_preflight_options=apigateway.CorsOptions(
                allow_origins=apigateway.Cors.ALL_ORIGINS,
                allow_methods=apigateway.Cors.ALL_METHODS,
                allow_headers=["*"]
            )
        )

        lambda_integration = apigateway.LambdaIntegration(
            items_function,
            request_templates={"application/json": '{ "statusCode": "200" }'}
        )

        # Routes
        items = api.root.add_resource("items")

        # POST /items
        items.add_method("POST", lambda_integration)

        # GET /items
        items.add_method("GET", lambda_integration)

        # GET /items/{id}
        item_by_id = items.add_resource("{id}")
        item_by_id.add_method("GET", lambda_integration)

        # Weekly schedule
        enable_weekly_summary = self.node.try_get_context("enableWeeklySummary") != "false"

        if enable_weekly_summary:
            events.Rule(
                self, "WeeklySummaryRule",
                schedule=events.Schedule.expression("cron(0 2 ? * MON *)"),
                targets=[targets.LambdaFunction(items_function)]
            )

        # Outputs
        CfnOutput(self, "ApiEndpoint",
            value=api.url,
            description="API Gateway endpoint URL"
        )

        CfnOutput(self, "TableName",
            value=items_table.table_name,
            description="DynamoDB table name"
        )

        CfnOutput(self, "SummariesBucketName",
            value=reports_bucket.bucket_name,
            description="S3 bucket for summaries"
        )

        CfnOutput(self, "FunctionArn",
            value=items_function.function_arn,
            description="Lambda function ARN"
        )