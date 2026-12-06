"""Phase 5A contextual preferences and separately consented calibration.

Historical generic calibration consent never grants training permission.
"""
from alembic import op
import sqlalchemy as sa

revision = "0016_phase5a"
down_revision = "f140e919def2"
branch_labels = depends_on = None


def upgrade():
    op.add_column("user_preferences", sa.Column("use_personalization", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("user_preferences", sa.Column("cloud_personalization", sa.Boolean(), nullable=False, server_default=sa.false()))
    for column in (
        sa.Column("reference_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("language", sa.String(16), nullable=False, server_default="en"),
        sa.Column("checksum", sa.String(64), nullable=False, server_default=""),
        sa.Column("reference_confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("training_consent", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("consent_updated_at", sa.DateTime(timezone=True), nullable=True),
    ):
        op.add_column("calibration_clips", column)


def downgrade():
    for name in ("consent_updated_at", "training_consent", "reference_confirmed_at", "checksum", "language", "reference_text"):
        op.drop_column("calibration_clips", name)
    op.drop_column("user_preferences", "cloud_personalization")
    op.drop_column("user_preferences", "use_personalization")
