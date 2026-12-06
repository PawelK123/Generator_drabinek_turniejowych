"""format meczu przy etapie: stages.sets_to_win, usuniecie tournaments.best_of

Revision ID: b81f2d6a40c7
Revises: 7c3e91b4d5a2
Create Date: 2026-11-17 19:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'b81f2d6a40c7'
down_revision: Union[str, Sequence[str], None] = '7c3e91b4d5a2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Format meczu (do N wygranych setów) przenosimy z turnieju do etapu."""
    op.add_column('stages', sa.Column('sets_to_win', sa.Integer(), nullable=True))
    op.create_check_constraint(
        'ck_stage_sets_to_win_range',
        'stages',
        'sets_to_win IS NULL OR sets_to_win BETWEEN 2 AND 4',
    )
    op.drop_column('tournaments', 'best_of')


def downgrade() -> None:
    op.add_column(
        'tournaments',
        sa.Column('best_of', sa.Integer(), server_default=sa.text('5'), nullable=False),
    )
    op.drop_constraint('ck_stage_sets_to_win_range', 'stages', type_='check')
    op.drop_column('stages', 'sets_to_win')
