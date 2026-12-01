"""Add incident assignments and audit history."""
import sqlalchemy as sa
from alembic import op

revision = "0004_incident_events"
down_revision = "0003_users"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("incidents") as batch:
        batch.add_column(sa.Column("description", sa.Text(), nullable=True))
        batch.add_column(sa.Column("assignee_id", sa.Integer(), nullable=True))
        batch.create_foreign_key("fk_incidents_assignee", "users", ["assignee_id"], ["id"])
    op.create_table(
        "incident_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("incident_id", sa.Integer(), sa.ForeignKey("incidents.id"), nullable=False),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("action", sa.String(30), nullable=False),
        sa.Column("detail", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_incident_events_incident_id", "incident_events", ["incident_id"])


def downgrade():
    op.drop_table("incident_events")
    with op.batch_alter_table("incidents") as batch:
        batch.drop_constraint("fk_incidents_assignee", type_="foreignkey")
        batch.drop_column("assignee_id")
        batch.drop_column("description")
