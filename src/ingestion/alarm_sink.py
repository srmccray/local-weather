"""Where failure alarms go (TASK-0110, ADR-0033 §5): the stack's monitoring SNS topic.

A port, so tests use a recording fake and never reach AWS (ADR-0020). Messages carry the
provider, the error class and the HTTP status only: never a URL, query or key (ADR-0021).
"""

from __future__ import annotations

from typing import Any, Protocol

import boto3

SUBJECT = "local-weather collection"


class AlarmSink(Protocol):
    def send(self, message: str) -> None: ...


class SnsAlarmSink:
    def __init__(self, topic_arn: str, sns: Any | None = None) -> None:
        self.topic_arn = topic_arn
        self.sns = sns or boto3.client("sns")

    def send(self, message: str) -> None:
        self.sns.publish(TopicArn=self.topic_arn, Subject=SUBJECT, Message=message)


def alarm_sink_from_arn(topic_arn: str) -> AlarmSink | None:
    """The SNS sink for a configured topic; none locally and in tests."""
    return SnsAlarmSink(topic_arn) if topic_arn else None
