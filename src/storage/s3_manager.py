import os
from botocore.exceptions import ClientError
import boto3
from src.utils.logger import setup_logger


logger = setup_logger("S3_Manager")


class S3Manager:
    def __init__(self):
        self.bucket_name = os.getenv("S3_BUCKET_NAME")
        self.client = boto3.client(
            "s3",
            endpoint_url=os.getenv("S3_ENDPOINT_URL"),
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
            region_name=os.getenv("AWS_REGION", "ap-southeast-1"),
        )

    def ensure_bucket(self):
        try:
            self.client.head_bucket(Bucket=self.bucket_name)
        except ClientError:
            region = os.getenv("AWS_REGION", "ap-southeast-1")
            if region == "us-east-1":
                self.client.create_bucket(Bucket=self.bucket_name)
            else:
                self.client.create_bucket(
                    Bucket=self.bucket_name,
                    CreateBucketConfiguration={"LocationConstraint": region},
                )

    def upload_html(self, key: str, html: str):
        self.ensure_bucket()
        self.client.put_object(
            Bucket=self.bucket_name,
            Key=key,
            Body=html.encode("utf-8"),
            ContentType="text/html; charset=utf-8",
        )

    def get_html(self, key: str) -> str:
        response = self.client.get_object(Bucket=self.bucket_name, Key=key)
        return response["Body"].read().decode("utf-8", errors="ignore")
