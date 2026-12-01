"""Merge independent service and incident revisions."""

revision = "0002_merge_heads"
down_revision = ("0001_services", "0001_incidents")
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
