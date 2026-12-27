"""Speed up account-scoped application list queries."""
from alembic import op
revision = "0002_application_list_index"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

def upgrade():
    op.create_index("ix_applications_user_status_created", "applications", ["user_id", "status", "created_at"])

def downgrade():
    op.drop_index("ix_applications_user_status_created", table_name="applications")
