from tortoise import fields, migrations
from tortoise.fields.base import OnDelete
from tortoise.migrations import operations as ops
from uuid import uuid4


class Migration(migrations.Migration):
    dependencies = [('user', '0001_initial')]

    operations = [
        ops.CreateModel(
            name='UserSession',
            fields=[
                ('id', fields.IntField(generated=True, primary_key=True, unique=True, db_index=True)),
                ('uid', fields.UUIDField(default=uuid4, unique=True)),
                ('user', fields.ForeignKeyField('user.User', source_field='user_id', db_constraint=True, to_field='id', on_delete=OnDelete.CASCADE)),
                ('expires_at', fields.DatetimeField()),
            ],
            options={'table': 'usersession', 'app': 'user', 'pk_attr': 'id'},
            bases=['BaseModel'],
        ),
    ]
