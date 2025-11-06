import os
import tempfile

import pytest
import sys
import os

# ensure project root is on sys.path so `from app import create_app` works
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app import create_app
from models import db, Task


@pytest.fixture
def client():
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    # close the low-level fd immediately so SQLite can open it without lock issues on Windows
    os.close(db_fd)

    app = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///' + db_path,
    })

    with app.app_context():
        db.create_all()
        client = app.test_client()

    try:
        yield client
    finally:
        # ensure SQLAlchemy sessions and engine are closed so the file can be deleted on Windows
        try:
            with app.app_context():
                db.session.remove()
                try:
                    engine = db.get_engine(app)
                except Exception:
                    engine = getattr(db, 'engine', None)
                if engine is not None:
                    try:
                        engine.dispose()
                    except Exception:
                        pass
        except Exception:
            pass

        try:
            os.unlink(db_path)
        except Exception:
            pass


def test_index_empty(client):
    rv = client.get('/api/tasks')
    assert rv.status_code == 200
    assert rv.get_json() == []


def test_add_task(client):
    rv = client.post('/api/tasks', json={'title': 'Comprar leche'})
    assert rv.status_code == 201
    data = rv.get_json()
    assert data['title'] == 'Comprar leche'
    # now list
    rv2 = client.get('/api/tasks')
    assert any(t['title'] == 'Comprar leche' for t in rv2.get_json())


def test_update_title_and_validation(client):
    # create
    rv = client.post('/api/tasks', json={'title': 'Tarea vieja'})
    assert rv.status_code == 201
    tid = rv.get_json()['id']

    # update title
    rv2 = client.patch(f'/api/tasks/{tid}', json={'title': 'Tarea nueva'})
    assert rv2.status_code == 200
    assert rv2.get_json()['title'] == 'Tarea nueva'

    # too long title
    long_title = 'x' * 201
    rv3 = client.post('/api/tasks', json={'title': long_title})
    assert rv3.status_code == 400
    assert 'too long' in rv3.get_json().get('error', '')


def test_tags_search_and_reminder(client):
    # create with tags and due_date and reminder
    from datetime import datetime, timedelta
    due = (datetime.utcnow() + timedelta(minutes=30)).isoformat()
    rv = client.post('/api/tasks', json={
        'title': 'Tarea con tag',
        'tags': ['home', 'urgent'],
        'due_date': due,
        'reminder_minutes': 20
    })
    assert rv.status_code == 201
    tid = rv.get_json()['id']

    # search by tag
    rv2 = client.get('/api/tasks', query_string={'tag': 'urgent'})
    assert any('Tarea con tag' == t['title'] for t in rv2.get_json())

    # reminders: with window=15 the task's reminder (in ~10 minutes) should be included
    rv3 = client.get('/api/reminders', query_string={'window': 15})
    assert rv3.status_code == 200
    assert any(t['id'] == tid for t in rv3.get_json())

    rv4 = client.get('/api/reminders', query_string={'window': 60})
    assert rv4.status_code == 200
    assert any(t['id'] == tid for t in rv4.get_json())
