from functools import wraps

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required

from app.services.user_service import UserService

admin_bp = Blueprint('admin', __name__)


def admin_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify({"error": "Authentication required"}), 401

        if not current_user.role or current_user.role.name != 'Admin':
            return jsonify({"error": "Admin privileges required"}), 403

        return func(*args, **kwargs)

    return wrapper


@admin_bp.route('/users', methods=['POST'])
@login_required
@admin_required
def create_user():
    if not request.is_json:
        return jsonify({"error": "Request must be JSON"}), 400

    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')
    role_id = data.get('role_id')

    if role_id is None:
        return jsonify({"error": "role_id is required"}), 400

    try:
        user = UserService.create_user(username=username, password=password, role_id=role_id)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(user), 201


@admin_bp.route('/users', methods=['GET'])
@login_required
@admin_required
def list_users():
    users = UserService.list_users()
    return jsonify(users), 200


@admin_bp.route('/users/<int:user_id>', methods=['PUT'])
@login_required
@admin_required
def update_user(user_id: int):
    if not request.is_json:
        return jsonify({"error": "Request must be JSON"}), 400

    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')
    role_id = data.get('role_id')

    try:
        user = UserService.update_user(
            user_id=user_id,
            username=username,
            password=password,
            role_id=role_id,
        )
    except LookupError as exc:
        return jsonify({"error": str(exc)}), 404
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(user), 200


@admin_bp.route('/users/<int:user_id>', methods=['DELETE'])
@login_required
@admin_required
def delete_user(user_id: int):
    try:
        UserService.delete_user(user_id)
    except LookupError as exc:
        return jsonify({"error": str(exc)}), 404
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify({"message": "User deleted"}), 200
