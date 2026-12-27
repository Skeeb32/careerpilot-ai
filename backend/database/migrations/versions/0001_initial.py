"""Initial careerpilot schema."""
from alembic import op
import sqlalchemy as sa
revision='0001_initial'; down_revision=None; branch_labels=None; depends_on=None
def upgrade():
    op.create_table('users',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('email',sa.String(320),nullable=False),sa.Column('name',sa.String(120),nullable=False),sa.Column('password_hash',sa.String(255),nullable=False),sa.Column('created_at',sa.DateTime(),nullable=False)); op.create_index('ix_users_email','users',['email'],unique=True)
    op.create_table('applications',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('user_id',sa.Integer(),sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),sa.Column('company',sa.String(160),nullable=False),sa.Column('role',sa.String(160),nullable=False),sa.Column('status',sa.String(32),nullable=False),sa.Column('location',sa.String(160),nullable=False),sa.Column('salary',sa.String(80),nullable=False),sa.Column('link',sa.String(1000),nullable=False),sa.Column('notes',sa.Text(),nullable=False),sa.Column('applied_at',sa.DateTime()),sa.Column('created_at',sa.DateTime(),nullable=False)); op.create_index('ix_applications_user_id','applications',['user_id']); op.create_index('ix_applications_status','applications',['status'])
    op.create_table('resumes',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('user_id',sa.Integer(),sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),sa.Column('filename',sa.String(255),nullable=False),sa.Column('text',sa.Text(),nullable=False),sa.Column('created_at',sa.DateTime(),nullable=False)); op.create_index('ix_resumes_user_id','resumes',['user_id'])
def downgrade():
    op.drop_table('resumes'); op.drop_table('applications'); op.drop_index('ix_users_email',table_name='users'); op.drop_table('users')
