from __future__ import annotations

from pathlib import Path

from backend.extensions import db
from backend.models import (
    ArtifactStatus,
    ArtifactType,
    GeneratedArtifact,
    NotificationChannel,
    NotificationLog,
    NotificationType,
)


def create_generated_artifact(
    *,
    owner_user_id: int,
    artifact_type: ArtifactType,
    title: str,
    file_name: str,
    file_path: Path,
    mime_type: str,
    status: ArtifactStatus = ArtifactStatus.READY,
) -> GeneratedArtifact:
    artifact = GeneratedArtifact(
        owner_user_id=owner_user_id,
        artifact_type=artifact_type,
        status=status,
        title=title,
        file_name=file_name,
        file_path=str(file_path),
        mime_type=mime_type,
    )
    db.session.add(artifact)
    db.session.flush()
    return artifact


def create_notification(
    *,
    recipient_user_id: int,
    notification_type: NotificationType,
    subject: str,
    message: str,
    channel: NotificationChannel = NotificationChannel.IN_APP,
    artifact: GeneratedArtifact | None = None,
) -> NotificationLog:
    notification = NotificationLog(
        recipient_user_id=recipient_user_id,
        artifact=artifact,
        channel=channel,
        notification_type=notification_type,
        subject=subject,
        message=message,
    )
    db.session.add(notification)
    db.session.flush()
    return notification
