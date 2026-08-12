"""M6 case analysis reports.

Revision ID: 0005_m6_case_analysis
Revises: 0004_m5_modules
Create Date: 2026-08-12
"""

from alembic import op

from app.storage import metadata


revision = "0005_m6_case_analysis"
down_revision = "0004_m5_modules"
branch_labels = None
depends_on = None


def upgrade():
    metadata.create_all(bind=op.get_bind())


def downgrade():
    op.drop_table("case_analysis_reports")
