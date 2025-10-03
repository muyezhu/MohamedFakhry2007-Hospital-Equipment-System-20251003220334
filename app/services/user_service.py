from app import db
from app.models.user import User
from app.models.role import Role

class UserService:
    @staticmethod
    def create_user(data):
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        role_id = data.get('role_id')

        if not all([username, email, password, role_id]):
            raise ValueError("Missing required fields: username, email, password, role_id")

        if User.query.filter_by(username=username).first() or User.query.filter_by(email=email).first():
            raise ValueError("User with this username or email already exists")

        role = Role.query.get(role_id)
        if not role:
            raise ValueError("Invalid role_id")

        new_user = User(
            username=username,
            email=email,
            role_id=role_id
        )
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        return new_user

    @staticmethod
    def get_all_users():
        return User.query.all()

    @staticmethod
    def get_user_by_id(user_id):
        return User.query.get(user_id)

    @staticmethod
    def update_user(user_id, data):
        user = UserService.get_user_by_id(user_id)
        if not user:
            return None

        if 'username' in data:
            user.username = data['username']
        if 'email' in data:
            user.email = data['email']
        if 'password' in data:
            user.set_password(data['password'])
        if 'role_id' in data:
            role = Role.query.get(data['role_id'])
            if not role:
                raise ValueError("Invalid role_id")
            user.role_id = data['role_id']

        db.session.commit()
        return user

    @staticmethod
    def delete_user(user_id):
        user = UserService.get_user_by_id(user_id)
        if not user:
            return False
        
        db.session.delete(user)
        db.session.commit()
        return True