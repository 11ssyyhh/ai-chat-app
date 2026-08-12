"""Knowledge base file attachments.

Revision ID: 0007_knowledge_files
Revises: 0006_m7_team_knowledge
Create Date: 2026-08-12
"""

import sqlalchemy as sa
from alembic import op


revision = "0007_knowledge_files"
down_revision = "0006_m7_team_knowledge"
branch_labels = None
depends_on = None

_COLUMNS = {
    "file_name": sa.Column("file_name", sa.String(255), nullable=True),
    "file_path": sa.Column("file_path", sa.String(500), nullable=True),
    "file_type": sa.Column("file_type", sa.String(50), nullable=True),
    "file_size": sa.Column("file_size", sa.Integer(), nullable=True),
}


def upgrade():
    for table in ("knowledge_articles", "knowledge_versions"):
        for column in _COLUMNS.values():
            op.add_column(table, column)


def downgrade():
    for table in ("knowledge_articles", "knowledge_versions"):
        for column in _COLUMNS:
            op.drop_column(table, column)
