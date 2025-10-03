from flask import Blueprint, jsonify, request
from app.utils.decorators import admin_required
from app.services.user_service import UserService

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/users', methods=['POST'])
@admin_required
def create_user():
    data = request.get_json()
    try:
        new_user = UserService.create_user(data)
        return jsonify(new_user.to_dict()), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

@admin_bp.route('/users', methods=['GET'])
@admin_required
def get_users():
    users = UserService.get_all_users()
    return jsonify([user.to_dict() for user in users]), 200

@admin_bp.route('/users/<int:id>', methods=['PUT'])
@admin_required
def update_user(id):
    data = request.get_json()
    try:
        updated_user = UserService.update_user(id, data)
        if updated_user:
            return jsonify(updated_user.to_dict()), 200
        return jsonify({"error": "User not found"}), 404
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

@admin_bp.route('/users/<int:id>', methods=['DELETE'])
@admin_required
def delete_user(id):
    if UserService.delete_user(id):
        return jsonify({"message": f"User {id} deleted successfully"}), 200
    return jsonify({"error": "User not found"}), 404