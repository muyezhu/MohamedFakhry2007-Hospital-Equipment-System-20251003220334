"""
Admin routes for user management.

This module contains endpoints for administrators to manage users,
including creating, reading, updating, and deleting user accounts.
"""

import logging
from functools import wraps
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from werkzeug.exceptions import BadRequest, NotFound, Forbidden, Unauthorized
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app import db
from app.models.user import User
from app.models.role import Role
from app.models.permission import Permission

# Set up logger
logger = logging.getLogger('app')

# Create the admin blueprint
admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


def admin_required(f):
    """
    Decorator to ensure that the current user has admin privileges.
    
    This decorator checks if:
    1. User is authenticated (via @login_required)
    2. User has the 'Admin' role
    """
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            logger.warning(f"Unauthenticated access attempt to admin endpoint")
            return jsonify({'error': 'Authentication required'}), 401
        
        # Check if user has admin role
        if not current_user.role or current_user.role.name != 'Admin':
            logger.warning(f"User {current_user.username} attempted to access admin endpoint without admin privileges")
            return jsonify({'error': 'Admin privileges required'}), 403
        
        return f(*args, **kwargs)
    return decorated_function


def validate_user_data(data, is_update=False):
    """
    Validate user data for create/update operations.
    
    Args:
        data: Dictionary containing user data
        is_update: Boolean indicating if this is an update operation
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    # For create operation, username and password are required
    if not is_update:
        if not data.get('username'):
            return False, 'Username is required'
        if not data.get('password'):
            return False, 'Password is required'
        
        # Check username length
        if len(data.get('username', '')) < 3:
            return False, 'Username must be at least 3 characters long'
        if len(data.get('username', '')) > 80:
            return False, 'Username cannot exceed 80 characters'
            
        # Check password strength (basic validation)
        if len(data.get('password', '')) < 6:
            return False, 'Password must be at least 6 characters long'
    
    # If updating password, check its strength
    if data.get('password'):
        if len(data.get('password', '')) < 6:
            return False, 'Password must be at least 6 characters long'
    
    # Validate role_id if provided
    if 'role_id' in data:
        if data['role_id'] is not None:
            try:
                role_id = int(data['role_id'])
                role = Role.query.get(role_id)
                if not role:
                    return False, f'Role with ID {role_id} does not exist'
            except (ValueError, TypeError):
                return False, 'Invalid role_id format'
    
    return True, None


@admin_bp.route('/users', methods=['POST'])
@admin_required
def create_user():
    """
    Create a new user.
    
    Expected JSON payload:
    {
        "username": "string",
        "password": "string",
        "role_id": integer (optional)
    }
    
    Returns:
        JSON response with created user data or error message
    """
    try:
        data = request.get_json()
        
        if not data:
            logger.warning("No data provided for user creation")
            return jsonify({'error': 'No data provided'}), 400
        
        # Validate input data
        is_valid, error_message = validate_user_data(data)
        if not is_valid:
            logger.warning(f"Invalid user data: {error_message}")
            return jsonify({'error': error_message}), 400
        
        # Check if user already exists
        existing_user = User.query.filter_by(username=data['username']).first()
        if existing_user:
            logger.warning(f"Attempt to create duplicate user: {data['username']}")
            return jsonify({'error': 'Username already exists'}), 409
        
        # Create new user
        new_user = User(username=data['username'])
        new_user.set_password(data['password'])
        
        # Set role if provided, otherwise default to the first available role
        if 'role_id' in data:
            new_user.role_id = data['role_id']
        else:
            # Get default role (e.g., Viewer)
            viewer_role = Role.query.filter_by(name='Viewer').first()
            if viewer_role:
                new_user.role_id = viewer_role.id
            else:
                # If no Viewer role exists, get any role
                default_role = Role.query.first()
                if default_role:
                    new_user.role_id = default_role.id
                else:
                    logger.error("No roles found in database")
                    return jsonify({'error': 'No roles configured in system'}), 500
        
        # Save to database
        db.session.add(new_user)
        db.session.commit()
        
        logger.info(f"User {new_user.username} created successfully by {current_user.username}")
        
        # Return created user data
        return jsonify({
            'id': new_user.id,
            'username': new_user.username,
            'role_id': new_user.role_id,
            'role_name': new_user.role.name if new_user.role else None,
            'message': 'User created successfully'
        }), 201
        
    except IntegrityError as e:
        db.session.rollback()
        logger.error(f"Database integrity error: {str(e)}")
        return jsonify({'error': 'Database integrity error'}), 409
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating user: {str(e)}", exc_info=True)
        return jsonify({'error': 'An unexpected error occurred'}), 500


@admin_bp.route('/users', methods=['GET'])
@admin_required
def list_users():
    """
    List all users.
    
    Query parameters:
    - page: Page number (default: 1)
    - per_page: Items per page (default: 10, max: 100)
    - sort: Sort field (username, id, role_name)
    - order: Sort order (asc, desc)
    
    Returns:
        JSON response with list of users and pagination info
    """
    try:
        # Get pagination parameters
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 10, type=int), 100)
        sort_field = request.args.get('sort', 'id')
        sort_order = request.args.get('order', 'asc')
        
        # Build query
        query = User.query.join(Role, User.role_id == Role.id)
        
        # Apply sorting
        if sort_field == 'username':
            order_by = User.username.asc() if sort_order == 'asc' else User.username.desc()
        elif sort_field == 'role_name':
            order_by = Role.name.asc() if sort_order == 'asc' else Role.name.desc()
        else:  # Default to ID
            order_by = User.id.asc() if sort_order == 'asc' else User.id.desc()
        
        query = query.order_by(order_by)
        
        # Paginate results
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        # Format user data
        users_data = []
        for user in pagination.items:
            users_data.append({
                'id': user.id,
                'username': user.username,
                'role_id': user.role_id,
                'role_name': user.role.name if user.role else None,
                'permissions': [perm.name for perm in user.role.permissions] if user.role else []
            })
        
        logger.info(f"User list accessed by {current_user.username}")
        
        return jsonify({
            'users': users_data,
            'pagination': {
                'total': pagination.total,
                'pages': pagination.pages,
                'page': page,
                'per_page': per_page
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error listing users: {str(e)}", exc_info=True)
        return jsonify({'error': 'An unexpected error occurred'}), 500


@admin_bp.route('/users/<int:user_id>', methods=['PUT'])
@admin_required
def update_user(user_id):
    """
    Update a user's details and role.
    
    Expected JSON payload (all fields optional):
    {
        "username": "string",
        "password": "string",
        "role_id": integer
    }
    
    Args:
        user_id: ID of the user to update
        
    Returns:
        JSON response with updated user data or error message
    """
    try:
        # Get the user to update
        user = User.query.get(user_id)
        if not user:
            logger.warning(f"Attempt to update non-existent user ID: {user_id}")
            return jsonify({'error': f'User with ID {user_id} not found'}), 404
        
        # Prevent users from modifying their own admin status
        if user.id == current_user.id and 'role_id' in request.get_json():
            logger.warning(f"User {current_user.username} attempted to change their own role")
            return jsonify({'error': 'Cannot modify your own role'}), 403
        
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Validate input data
        is_valid, error_message = validate_user_data(data, is_update=True)
        if not is_valid:
            logger.warning(f"Invalid update data: {error_message}")
            return jsonify({'error': error_message}), 400
        
        # Check if new username already exists (if username is being changed)
        if 'username' in data and data['username'] != user.username:
            existing_user = User.query.filter_by(username=data['username']).first()
            if existing_user:
                logger.warning(f"Attempt to change username to existing username: {data['username']}")
                return jsonify({'error': 'Username already exists'}), 409
        
        # Update fields if provided
        if 'username' in data:
            user.username = data['username']
        
        if 'password' in data:
            user.set_password(data['password'])
        
        if 'role_id' in data:
            user.role_id = data['role_id']
        
        # Save changes
        db.session.commit()
        
        logger.info(f"User {user.username} (ID: {user_id}) updated by {current_user.username}")
        
        # Return updated user data
        return jsonify({
            'id': user.id,
            'username': user.username,
            'role_id': user.role_id,
            'role_name': user.role.name if user.role else None,
            'message': 'User updated successfully'
        }), 200
        
    except IntegrityError as e:
        db.session.rollback()
        logger.error(f"Database integrity error: {str(e)}")
        return jsonify({'error': 'Database integrity error'}), 409
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error updating user {user_id}: {str(e)}", exc_info=True)
        return jsonify({'error': 'An unexpected error occurred'}), 500


@admin_bp.route('/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(user_id):
    """
    Delete a user.
    
    Args:
        user_id: ID of the user to delete
        
    Returns:
        JSON response indicating success or error
    """
    try:
        # Get the user to delete
        user = User.query.get(user_id)
        if not user:
            logger.warning(f"Attempt to delete non-existent user ID: {user_id}")
            return jsonify({'error': f'User with ID {user_id} not found'}), 404
        
        # Prevent users from deleting themselves
        if user.id == current_user.id:
            logger.warning(f"User {current_user.username} attempted to delete themselves")
            return jsonify({'error': 'Cannot delete your own account'}), 403
        
        # Prevent deleting the last admin user
        if user.role and user.role.name == 'Admin':
            admin_count = User.query.join(Role).filter(Role.name == 'Admin').count()
            if admin_count <= 1:
                logger.warning(f"Attempt to delete the last admin user")
                return jsonify({'error': 'Cannot delete the last admin user'}), 403
        
        # Store username for logging before deletion
        username = user.username
        
        # Delete the user
        db.session.delete(user)
        db.session.commit()
        
        logger.info(f"User {username} (ID: {user_id}) deleted by {current_user.username}")
        
        return jsonify({
            'message': f'User {username} deleted successfully'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting user {user_id}: {str(e)}", exc_info=True)
        return jsonify({'error': 'An unexpected error occurred'}), 500


@admin_bp.route('/roles', methods=['GET'])
@admin_required
def list_roles():
    """
    List all available roles.
    
    This endpoint is useful for populating role selection dropdowns
    when creating or updating users.
    
    Returns:
        JSON response with list of roles
    """
    try:
        roles = Role.query.all()
        roles_data = []
        
        for role in roles:
            roles_data.append({
                'id': role.id,
                'name': role.name,
                'permissions_count': len(role.permissions),
                'users_count': len(role.users)
            })
        
        logger.info(f"Roles list accessed by {current_user.username}")
        
        return jsonify({
            'roles': roles_data
        }), 200
        
    except Exception as e:
        logger.error(f"Error listing roles: {str(e)}", exc_info=True)
        return jsonify({'error': 'An unexpected error occurred'}), 500


@admin_bp.route('/users/<int:user_id>/permissions', methods=['GET'])
@admin_required
def get_user_permissions(user_id):
    """
    Get all permissions for a specific user based on their role.
    
    Args:
        user_id: ID of the user
        
    Returns:
        JSON response with user's permissions
    """
    try:
        user = User.query.get(user_id)
        if not user:
            logger.warning(f"Attempt to get permissions for non-existent user ID: {user_id}")
            return jsonify({'error': f'User with ID {user_id} not found'}), 404
        
        permissions = []
        if user.role:
            permissions = [perm.name for perm in user.role.permissions]
        
        logger.info(f"Permissions for user {user.username} accessed by {current_user.username}")
        
        return jsonify({
            'user_id': user.id,
            'username': user.username,
            'role': user.role.name if user.role else None,
            'permissions': permissions
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting user permissions: {str(e)}", exc_info=True)
        return jsonify({'error': 'An unexpected error occurred'}), 500