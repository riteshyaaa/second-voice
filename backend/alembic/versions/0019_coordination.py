"""PostgreSQL shared authority and durable dispatch. SQLite stays local."""
from alembic import op

revision = "0019_coordination"
down_revision = "0018_speech"


def upgrade():
    if op.get_bind().dialect.name == "postgresql":
        op.execute("""CREATE TABLE sv_coord (
            scope varchar(32) NOT NULL, token varchar(64) NOT NULL,
            owner bigint, binding varchar(64), expires timestamptz NOT NULL,
            PRIMARY KEY(scope, token))""")
        op.execute("CREATE INDEX sv_expiry ON sv_coord(scope, expires)")
        op.execute("""ALTER TABLE adaptation_jobs ADD COLUMN dispatch_at timestamptz,
                    ADD COLUMN lease_until timestamptz""")
        op.execute("CREATE INDEX sv_dispatch ON adaptation_jobs(dispatch_at) WHERE status='queued'")


def downgrade():
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP TABLE sv_coord")
        op.execute("ALTER TABLE adaptation_jobs DROP COLUMN dispatch_at, DROP COLUMN lease_until")
