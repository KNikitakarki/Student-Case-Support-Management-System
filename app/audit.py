from app.extensions import db
from app.models import AuditLog


def log_action(action, user_id=None, case_id=None, details=None):
    """Write one entry to the audit log. Never pass case text in details."""
    db.session.add(AuditLog(action=action, user_id=user_id, case_id=case_id, details=details))
    db.session.commit()
