"""Allocate permanent public identifiers independently of transactional inserts."""

from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.execute("CREATE SEQUENCE employee_numbers START 200")
    op.execute("CREATE SEQUENCE incident_numbers START 1024")


def downgrade():
    op.execute("DROP SEQUENCE incident_numbers")
    op.execute("DROP SEQUENCE employee_numbers")
