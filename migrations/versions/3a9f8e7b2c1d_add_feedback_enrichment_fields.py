"""Add feedback category, agent_type, confidence_score fields

Revision ID: 3a9f8e7b2c1d
Revises: v4_2_add_confidence_audit_trigger_type
Create Date: 2026-04-23 10:00:00.000000

Note:
    This revision originally ALTERed ``message_feedbacks`` before that table
    was created (``053eaa2f0a66``). The same columns are applied later in
    ``c61a28a53622`` after the table exists, so this upgrade is intentionally
    a no-op to keep the merge graph intact on fresh installs.
"""
from typing import Sequence, Union

# revision identifiers, used by Alembic.
revision: str = "3a9f8e7b2c1d"
down_revision: Union[str, None] = "v4_2_confidence_trigger"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """No-op: columns are added in c61a28a53622 after message_feedbacks exists."""


def downgrade() -> None:
    """No-op: paired with the no-op upgrade above."""
