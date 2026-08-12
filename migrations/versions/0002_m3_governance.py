"""M3 governance tables: skills, drafts, process nodes, support and feedback.

Revision ID: 0002_m3_governance
Revises: 0001_m1_initial
Create Date: 2026-08-11
"""

from alembic import op

from app.storage import metadata


revision = "0002_m3_governance"
down_revision = "0001_m1_initial"
branch_labels = None
depends_on = None


def upgrade():
    metadata.create_all(bind=op.get_bind())


def downgrade():
    for table_name in (
        "tenant_skill_settings",
        "skill_audits",
        "document_drafts",
        "document_audits",
        "case_process_nodes",
        "support_tickets",
        "feedback_items",
        "skills",
    ):
        op.drop_table(table_name)
