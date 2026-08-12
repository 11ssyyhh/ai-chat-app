"""M5 case lifecycle: profile fields, parties, deadlines, milestones, closures.

Revision ID: 0003_m5_case_lifecycle
Revises: 0002_m3_governance
Create Date: 2026-08-12
"""

import sqlalchemy as sa
from alembic import op


revision = "0003_m5_case_lifecycle"
down_revision = "0002_m3_governance"
branch_labels = None
depends_on = None


def _existing_columns(table: str) -> set[str]:
    return {column["name"] for column in sa.inspect(op.get_bind()).get_columns(table)}


def upgrade():
    columns = _existing_columns("cases")
    lifecycle_columns = (
        ("lifecycle_stage", sa.Column("lifecycle_stage", sa.String(length=20), nullable=False, server_default="接待")),
        ("cause", sa.Column("cause", sa.String(length=120), nullable=False, server_default="")),
        ("amount", sa.Column("amount", sa.String(length=40), nullable=False, server_default="")),
        ("jurisdiction", sa.Column("jurisdiction", sa.String(length=200), nullable=False, server_default="")),
        ("assigned_lawyer", sa.Column("assigned_lawyer", sa.String(length=80), nullable=False, server_default="")),
    )
    for name, column in lifecycle_columns:
        if name not in columns:
            op.add_column("cases", column)

    from app.storage import metadata

    metadata.create_all(bind=op.get_bind())


def downgrade():
    for table_name in (
        "case_closures",
        "case_milestones",
        "case_deadlines",
        "case_parties",
    ):
        op.drop_table(table_name)
    op.drop_column("cases", "assigned_lawyer")
    op.drop_column("cases", "jurisdiction")
    op.drop_column("cases", "amount")
    op.drop_column("cases", "cause")
    op.drop_column("cases", "lifecycle_stage")
