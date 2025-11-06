from flask_sqlalchemy import SQLAlchemy
from datetime import datetime


db = SQLAlchemy()


class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    done = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, onupdate=datetime.utcnow)
    # advanced fields
    due_date = db.Column(db.DateTime, nullable=True)
    priority = db.Column(db.Integer, default=2, nullable=False)  # 1=high,2=normal,3=low
    tags = db.Column(db.String(300), nullable=True)  # comma-separated
    reminder_minutes = db.Column(db.Integer, nullable=True)  # minutes before due_date to remind

    def __repr__(self):
        return f"<Task {self.id} {self.title} done={self.done}>"

    @property
    def tags_list(self):
        if not self.tags:
            return []
        return [t.strip() for t in self.tags.split(',') if t.strip()]

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'done': self.done,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'priority': self.priority,
            'tags': self.tags_list,
            'reminder_minutes': self.reminder_minutes,
        }
