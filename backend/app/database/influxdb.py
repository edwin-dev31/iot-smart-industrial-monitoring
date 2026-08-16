import os
from dotenv import load_dotenv
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

from .base import Database

load_dotenv()


class InfluxClient(Database):
    def __init__(self):
        self.url = os.getenv("INFLUXDB_URL", "http://localhost:8086")
        self.token = os.getenv("INFLUXDB_TOKEN") or None
        self.username = os.getenv("INFLUXDB_USERNAME")
        self.password = os.getenv("INFLUXDB_PASSWORD")
        self.org = os.getenv("INFLUXDB_ORG", "iot")
        self.bucket = os.getenv("INFLUXDB_BUCKET", "sensors")

        if not self.token and not self.username:
            raise ValueError("Missing INFLUXDB_TOKEN or INFLUXDB_USERNAME env var")

        self._client = InfluxDBClient(
            url=self.url,
            token=self.token,
            username=self.username,
            password=self.password,
            org=self.org,
        )
        self._write_api = self._client.write_api(write_options=SYNCHRONOUS)

    def write(self, measurement: str, fields: dict, tags: dict | None = None) -> None:
        point = Point(measurement)
        if tags:
            for k, v in tags.items():
                point = point.tag(k, v)
        for k, v in fields.items():
            point = point.field(k, v)
        self._write_api.write(bucket=self.bucket, record=point)

    def query(self, query_str: str) -> list:
        tables = self._client.query_api().query(query_str, org=self.org)
        return [record.values for table in tables for record in table.records]

    def close(self) -> None:
        self._client.close()
