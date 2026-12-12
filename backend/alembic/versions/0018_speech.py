"""Speech controls and exact confirmation binding."""
import sqlalchemy as sa
from alembic import op

revision = "0018_speech"
down_revision = "0017_phase5b"


def upgrade():
    for name in ("tts_pitch", "tts_volume"):
        op.add_column("user_preferences", sa.Column(name, sa.Float(), nullable=False, server_default="1"))
    op.add_column("user_preferences", sa.Column("tts_provider", sa.String(16), nullable=False, server_default="device"))
    op.add_column("confirmation_events", sa.Column("binding", sa.String(64), nullable=True))


def downgrade():
    op.drop_column("confirmation_events", "binding")
    for name in ("tts_pitch", "tts_volume", "tts_provider"):
        op.drop_column("user_preferences", name)
