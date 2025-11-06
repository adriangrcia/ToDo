from flask import Flask, render_template, request, redirect, url_for, jsonify
from flask_cors import CORS
from models import db, Task


def create_app(config: dict = None):
    app = Flask(__name__, template_folder='templates', static_folder='static')
    # default config
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///todo.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    # allow overriding config (useful for tests)
    if config:
        app.config.update(config)
    CORS(app)

    db.init_app(app)

    with app.app_context():
        db.create_all()

    @app.route('/')
    def index():
        tasks = Task.query.order_by(Task.id.desc()).all()
        return render_template('index.html', tasks=tasks)

    @app.route('/add', methods=['POST'])
    def add():
        title = request.form.get('title', '').strip()
        if not title:
            return redirect(url_for('index'))

        t = Task(title=title)
        t.description = request.form.get('description')
        # parse datetime-local value
        due_val = request.form.get('due_date')
        if due_val:
            try:
                # replace 'T' if present
                from dateutil import parser as dateparser
                t.due_date = dateparser.parse(due_val)
            except Exception:
                pass
        try:
            t.priority = int(request.form.get('priority') or 2)
        except Exception:
            t.priority = 2
        tags = request.form.get('tags')
        if tags:
            t.tags = tags
        rm = request.form.get('reminder_minutes')
        if rm:
            try:
                t.reminder_minutes = int(rm)
            except Exception:
                t.reminder_minutes = None

        db.session.add(t)
        db.session.commit()
        return redirect(url_for('index'))

    @app.route('/toggle/<int:task_id>')
    def toggle(task_id):
        t = Task.query.get_or_404(task_id)
        t.done = not t.done
        db.session.commit()
        return redirect(url_for('index'))

    @app.route('/delete/<int:task_id>')
    def delete(task_id):
        t = Task.query.get_or_404(task_id)
        db.session.delete(t)
        db.session.commit()
        return redirect(url_for('index'))

    # --- JSON API for React frontend ---
    @app.route('/api/tasks', methods=['GET'])
    def api_list():
        # filtering params: q (text), tag, done, priority, due_before, due_after, sort
        q = request.args.get('q', type=str)
        tag = request.args.get('tag', type=str)
        done = request.args.get('done')
        priority = request.args.get('priority', type=int)
        due_before = request.args.get('due_before')
        due_after = request.args.get('due_after')
        sort = request.args.get('sort', 'id_desc')

        query = Task.query
        if q:
            like = f"%{q}%"
            query = query.filter((Task.title.ilike(like)) | (Task.description.ilike(like)))
        if tag:
            query = query.filter(Task.tags.ilike(f"%{tag}%"))
        if done is not None:
            if done.lower() in ('1', 'true', 'yes'):
                query = query.filter_by(done=True)
            elif done.lower() in ('0', 'false', 'no'):
                query = query.filter_by(done=False)
        if priority:
            query = query.filter_by(priority=priority)
        from dateutil import parser as dateparser
        if due_before:
            try:
                dbefore = dateparser.parse(due_before)
                query = query.filter(Task.due_date <= dbefore)
            except Exception:
                pass
        if due_after:
            try:
                dafter = dateparser.parse(due_after)
                query = query.filter(Task.due_date >= dafter)
            except Exception:
                pass

        if sort == 'due_asc':
            query = query.order_by(Task.due_date.asc().nulls_last())
        elif sort == 'due_desc':
            query = query.order_by(Task.due_date.desc().nulls_last())
        elif sort == 'priority_asc':
            query = query.order_by(Task.priority.asc())
        elif sort == 'priority_desc':
            query = query.order_by(Task.priority.desc())
        else:
            query = query.order_by(Task.id.desc())

        tasks = query.all()
        return jsonify([t.to_dict() for t in tasks])

    @app.route('/api/tasks', methods=['POST'])
    def api_create():
        data = request.get_json() or {}
        title = (data.get('title') or '').strip()
        if not title:
            return jsonify({'error': 'title required'}), 400
        if len(title) > 200:
            return jsonify({'error': 'title too long (max 200)'}), 400

        t = Task(title=title)
        # optional fields
        t.description = data.get('description')
        import dateutil.parser
        if data.get('due_date'):
            try:
                t.due_date = dateutil.parser.parse(data.get('due_date'))
            except Exception:
                pass
        if data.get('priority'):
            try:
                t.priority = int(data.get('priority'))
            except Exception:
                pass
        if data.get('tags'):
            # accept list or comma string
            tags = data.get('tags')
            if isinstance(tags, list):
                t.tags = ','.join([str(x).strip() for x in tags if x])
            else:
                t.tags = str(tags)
        if data.get('reminder_minutes') is not None:
            try:
                t.reminder_minutes = int(data.get('reminder_minutes'))
            except Exception:
                pass
        db.session.add(t)
        db.session.commit()
        return jsonify(t.to_dict()), 201

    # Note: single PATCH handler `api_update` below handles toggling `done` and updating fields.

    @app.route('/api/tasks/<int:task_id>', methods=['PATCH'])
    def api_update(task_id):
        t = Task.query.get_or_404(task_id)
        data = request.get_json() or {}
        if 'title' in data:
            title = (data.get('title') or '').strip()
            if not title:
                return jsonify({'error': 'title required'}), 400
            if len(title) > 200:
                return jsonify({'error': 'title too long (max 200)'}), 400
            t.title = title
        if 'description' in data:
            t.description = data.get('description')
        if 'done' in data:
            t.done = bool(data['done'])
        if 'due_date' in data:
            import dateutil.parser
            if data.get('due_date'):
                try:
                    t.due_date = dateutil.parser.parse(data.get('due_date'))
                except Exception:
                    pass
            else:
                t.due_date = None
        if 'priority' in data:
            try:
                t.priority = int(data.get('priority'))
            except Exception:
                pass
        if 'tags' in data:
            tags = data.get('tags')
            if isinstance(tags, list):
                t.tags = ','.join([str(x).strip() for x in tags if x])
            else:
                t.tags = str(tags) if tags else None
        if 'reminder_minutes' in data:
            try:
                t.reminder_minutes = int(data.get('reminder_minutes'))
            except Exception:
                t.reminder_minutes = None
        db.session.commit()
        return jsonify(t.to_dict())

    @app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
    def api_delete(task_id):
        t = Task.query.get_or_404(task_id)
        db.session.delete(t)
        db.session.commit()
        return jsonify({'status': 'ok'})

    @app.route('/api/search', methods=['GET'])
    def api_search():
        # wrapper around api_list using q parameter
        return api_list()

    @app.route('/api/reminders', methods=['GET'])
    def api_reminders():
        # return tasks that have due_date and reminder_minutes set and are within the reminder window
        from datetime import datetime, timedelta
        now = datetime.utcnow()
        window_minutes = request.args.get('window', type=int, default=60)
        soon = now + timedelta(minutes=window_minutes)
        results = []
        for t in Task.query.filter(Task.due_date != None).all():
            if t.reminder_minutes is None:
                continue
            remind_at = t.due_date - timedelta(minutes=t.reminder_minutes)
            if now <= remind_at <= soon:
                results.append(t.to_dict())
        return jsonify(results)

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
