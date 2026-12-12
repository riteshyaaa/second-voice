"""Private Phase 5B dataset, test job and model lifecycle records."""
from alembic import op
import sqlalchemy as sa

revision = "0017_phase5b"
down_revision = "0016_phase5a"
branch_labels = depends_on = None


def upgrade():
    op.create_table("adaptation_datasets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("revision", sa.String(64), nullable=False, unique=True),
        sa.Column("manifest_checksum", sa.String(64), nullable=False),
        sa.Column("membership", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_adaptation_datasets_user_id", "adaptation_datasets", ["user_id"])
    op.create_table("adaptation_jobs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("dataset_id", sa.Integer(), sa.ForeignKey("adaptation_datasets.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("config", sa.JSON(), nullable=False),
        sa.Column("config_checksum", sa.String(64), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("step", sa.Integer(), nullable=False),
        sa.Column("attempt", sa.Integer(), nullable=False),
        sa.Column("error_code", sa.String(80)),
        sa.Column("artifact_id", sa.Integer()),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_adaptation_jobs_user_id", "adaptation_jobs", ["user_id"])
    op.create_index("ix_adaptation_jobs_dataset_id", "adaptation_jobs", ["dataset_id"])
    op.create_index("ix_adaptation_jobs_status", "adaptation_jobs", ["status"])
    op.create_index("uq_adaptation_one_running", "adaptation_jobs", ["status"], unique=True,
        postgresql_where=sa.text("status = 'running'"), sqlite_where=sa.text("status = 'running'"))
    op.create_table("adaptation_models",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("job_id", sa.Integer(), sa.ForeignKey("adaptation_jobs.id", ondelete="RESTRICT"), nullable=False, unique=True),
        sa.Column("dataset_revision", sa.String(64), nullable=False),
        sa.Column("base_model", sa.String(160), nullable=False),
        sa.Column("base_revision", sa.String(80), nullable=False),
        sa.Column("trainer", sa.String(40), nullable=False),
        sa.Column("format", sa.String(40), nullable=False),
        sa.Column("checksum", sa.String(64), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("storage_key", sa.String(128), nullable=False, unique=True),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("evaluation", sa.JSON()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("user_id", "version", name="uq_adaptation_model_version"))
    op.create_index("ix_adaptation_models_user_id", "adaptation_models", ["user_id"])
    op.create_index("ix_adaptation_models_status", "adaptation_models", ["status"])


def downgrade():
    op.drop_table("adaptation_models")
    op.drop_table("adaptation_jobs")
    op.drop_table("adaptation_datasets")
