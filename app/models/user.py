from flask_login import UserMixin
from app import db
from app.models.role import Role  # Import Role model
import bcrypt

class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    role_id = db.Column(db.Integer, db.ForeignKey('roles.id'), nullable=False)  # Added role_id

    # Relationship to Role
    role = db.relationship('Role', backref=db.backref('users', lazy=True))

    def set_password(self, password):
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    def check_password(self, password):
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))

    def has_permission(self, permission_name):
        """Check if the user has a specific permission through their role."""
        if not self.role:
            return False
        return any(perm.name == permission_name for perm in self.role.permissions)
    
    def has_any_permission(self, *permission_names):
        """Check if the user has any of the specified permissions."""
        if not self.role:
            return False
        user_permissions = {perm.name for perm in self.role.permissions}
        return any(perm_name in user_permissions for perm_name in permission_names)
    
    def has_all_permissions(self, *permission_names):
        """Check if the user has all of the specified permissions."""
        if not self.role:
            return False
        user_permissions = {perm.name for perm in self.role.permissions}
        return all(perm_name in user_permissions for perm_name in permission_names)
    
    def is_admin(self):
        """Check if the user has the Admin role."""
        return self.role and self.role.name == 'Admin'
    
    def is_editor(self):
        """Check if the user has the Editor role."""
        return self.role and self.role.name == 'Editor'
    
    def is_viewer(self):
        """Check if the user has the Viewer role."""
        return self.role and self.role.name == 'Viewer'
    
    def get_permissions(self):
        """Get all permissions for this user."""
        if not self.role:
            return []
        return [perm.name for perm in self.role.permissions]

    def __repr__(self):
        return f'<User {self.username}>'
