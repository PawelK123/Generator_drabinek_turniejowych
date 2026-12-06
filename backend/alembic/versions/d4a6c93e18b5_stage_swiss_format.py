"""etap szwajcarski: stages.sets_per_match i stages.points_per_set

Revision ID: d4a6c93e18b5
Revises: b81f2d6a40c7
Create Date: 2026-11-17 19:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'd4a6c93e18b5'
down_revision: Union[str, Sequence[str], None] = 'b81f2d6a40c7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Dodaje ustawienia formatu meczu dla systemu szwajcarskiego."""
    op.add_column('stages', sa.Column('sets_per_match', sa.Integer(), nullable=True))
    op.add_column('stages', sa.Column('points_per_set', sa.Integer(), nullable=True))
    op.create_check_constraint(
        'ck_stage_sets_per_match_range',
        'stages',
        'sets_per_match IS NULL OR sets_per_match BETWEEN 2 AND 6',
    )
    op.create_check_constraint(
        'ck_stage_points_per_set_range',
        'stages',
        'points_per_set IS NULL OR points_per_set BETWEEN 1 AND 10',
    )


def downgrade() -> None:
    op.drop_constraint('ck_stage_points_per_set_range', 'stages', type_='check')
    op.drop_constraint('ck_stage_sets_per_match_range', 'stages', type_='check')
    op.drop_column('stages', 'points_per_set')
    op.drop_column('stages', 'sets_per_match')
