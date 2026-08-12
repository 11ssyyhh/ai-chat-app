"""M5 module center tables: clients, research notes, time entries.

Revision ID: 0004_m5_modules
Revises: 0003_m5_case_lifecycle
Create Date: 2026-08-12
"""

from alembic import op

from app.storage import metadata


revision = "0004_m5_modules"
down_revision = "0003_m5_case_lifecycle"
branch_labels = None
depends_on = None


def upgrade():
    metadata.create_all(bind=op.get_bind())


def downgrade():
    for table_name in (
        "time_entries",
        "research_notes",
        "clients",
    ):
        op.drop_table(table_name)
