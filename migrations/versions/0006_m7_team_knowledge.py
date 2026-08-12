"""M7 team members, tasks, comments and knowledge base.

Revision ID: 0006_m7_team_knowledge
Revises: 0005_m6_case_analysis
Create Date: 2026-08-12
"""

from alembic import op

from app.storage import metadata


revision = "0006_m7_team_knowledge"
down_revision = "0005_m6_case_analysis"
branch_labels = None
depends_on = None


def upgrade():
    metadata.create_all(bind=op.get_bind())


def downgrade():
    for table_name in (
        "knowledge_versions",
        "knowledge_articles",
        "task_comments",
        "case_tasks",
        "team_members",
    ):
        op.drop_table(table_name)
