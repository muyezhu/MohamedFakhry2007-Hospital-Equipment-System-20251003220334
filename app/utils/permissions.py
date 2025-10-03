"""
Permission utilities for role-based access control.

This module provides helper functions for checking user permissions
throughout the application.
"""

import logging
from functools import wraps
from flask import jsonify
from flask_login import current_user

logger = logging.getLogger('app')


class PermissionChecker:
    """Helper class for checking user permissions."""
    
    # Define permission constants matching the Permission model
    # Dashboard permissions
    VIEW_DASHBOARD = "View Dashboard"
    
    # PPM permissions
    VIEW_PPM_EQUIPMENT = "View PPM Equipment"
    MANAGE_PPM_EQUIPMENT = "Create/Edit/Delete PPM Equipment"
    DOWNLOAD_PPM_TEMPLATE = "Download PPM Template"
    IMPORT_PPM_BULK = "Import PPM in Bulk"
    EXPORT_PPM_MACHINES = "Export all PPM machines"
    GENERATE_PPM_BARCODE = "Generate PPM Barcode"
    PRINT_PPM_BARCODE = "Print PPM Barcode"
    VIEW_PRINT_PPM_HISTORY = "View & Print PPM history log"
    EDIT_PPM_STATUS = "Edit PPM status in table view"
    
    # OCM permissions
    VIEW_OCM_EQUIPMENT = "View OCM Equipment"
    MANAGE_OCM_EQUIPMENT = "Create/Edit/Delete OCM Equipment"
    DOWNLOAD_OCM_TEMPLATE = "Download OCM Template"
    IMPORT_OCM_BULK = "Import OCM in Bulk"
    EXPORT_OCM_MACHINES = "Export all OCM machines"
    GENERATE_OCM_BARCODE = "Generate OCM Barcode"
    PRINT_OCM_BARCODE = "Print OCM Barcode"
    VIEW_PRINT_OCM_HISTORY = "View & Print OCM history log"
    EDIT_OCM_STATUS = "Edit OCM status in table view"
    
    # Training permissions
    VIEW_TRAINING_RECORDS = "View Training Records"
    CREATE_TRAINING_RECORDS = "Create Training Records"
    EDIT_DELETE_TRAINING_RECORDS = "Edit/Delete Training Records"
    VIEW_PRINT_TRAINING_HISTORY = "View & Print Training history log"
    
    # Reports permissions
    VIEW_SAVE_PRINT_REPORTS = "View/Save/Print/Download Reports"
    
    # Import/Export permissions
    IMPORT_EXPORT_DATA = "Import/Export Data"
    
    # Audit permissions
    VIEW_AUDIT_LOGS = "View Audit Logs"
    
    # Settings permissions
    USER_MANAGEMENT = "User Management"
    VIEW_EDIT_SETTINGS = "View/Edit Settings"
    THEME_SETTINGS = "Theme Settings"
    BULK_OPERATIONS = "Bulk Operations on Equipment"
    
    @staticmethod
    def has_permission(permission_name):
        """
        Check if the current user has a specific permission.
        
        Args:
            permission_name: Name of the permission to check
            
        Returns:
            Boolean indicating if user has the permission
        """
        if not current_user.is_authenticated:
            return False
        
        if not current_user.role:
            logger.warning(f"User {current_user.username} has no role assigned")
            return False
        
        # Check if the permission exists in user's role permissions
        for permission in current_user.role.permissions:
            if permission.name == permission_name:
                return True
        
        return False
    
    @staticmethod
    def has_any_permission(*permission_names):
        """
        Check if the current user has any of the specified permissions.
        
        Args:
            *permission_names: Variable number of permission names to check
            
        Returns:
            Boolean indicating if user has any of the permissions
        """
        for permission_name in permission_names:
            if PermissionChecker.has_permission(permission_name):
                return True
        return False
    
    @staticmethod
    def has_all_permissions(*permission_names):
        """
        Check if the current user has all of the specified permissions.
        
        Args:
            *permission_names: Variable number of permission names to check
            
        Returns:
            Boolean indicating if user has all of the permissions
        """
        for permission_name in permission_names:
            if not PermissionChecker.has_permission(permission_name):
                return False
        return True
    
    @staticmethod
    def is_admin():
        """
        Check if the current user has the Admin role.
        
        Returns:
            Boolean indicating if user is an admin
        """
        if not current_user.is_authenticated:
            return False
        
        if not current_user.role:
            return False
        
        return current_user.role.name == 'Admin'
    
    @staticmethod
    def is_editor():
        """
        Check if the current user has the Editor role.
        
        Returns:
            Boolean indicating if user is an editor
        """
        if not current_user.is_authenticated:
            return False
        
        if not current_user.role:
            return False
        
        return current_user.role.name == 'Editor'
    
    @staticmethod
    def is_viewer():
        """
        Check if the current user has the Viewer role.
        
        Returns:
            Boolean indicating if user is a viewer
        """
        if not current_user.is_authenticated:
            return False
        
        if not current_user.role:
            return False
        
        return current_user.role.name == 'Viewer'
    
    @staticmethod
    def get_user_permissions():
        """
        Get all permissions for the current user.
        
        Returns:
            List of permission names
        """
        if not current_user.is_authenticated:
            return []
        
        if not current_user.role:
            return []
        
        return [permission.name for permission in current_user.role.permissions]


def require_permission(permission_name):
    """
    Decorator to require a specific permission for a route.
    
    Args:
        permission_name: Name of the required permission
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                logger.warning("Unauthenticated access attempt to protected endpoint")
                return jsonify({'error': 'Authentication required'}), 401
            
            if not PermissionChecker.has_permission(permission_name):
                logger.warning(
                    f"User {current_user.username} attempted to access endpoint "
                    f"without required permission: {permission_name}"
                )
                return jsonify({'error': f'Permission required: {permission_name}'}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def require_any_permission(*permission_names):
    """
    Decorator to require any of the specified permissions for a route.
    
    Args:
        *permission_names: Variable number of permission names
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                logger.warning("Unauthenticated access attempt to protected endpoint")
                return jsonify({'error': 'Authentication required'}), 401
            
            if not PermissionChecker.has_any_permission(*permission_names):
                logger.warning(
                    f"User {current_user.username} attempted to access endpoint "
                    f"without any of required permissions: {permission_names}"
                )
                return jsonify({'error': f'One of these permissions required: {", ".join(permission_names)}'}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def require_all_permissions(*permission_names):
    """
    Decorator to require all of the specified permissions for a route.
    
    Args:
        *permission_names: Variable number of permission names
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                logger.warning("Unauthenticated access attempt to protected endpoint")
                return jsonify({'error': 'Authentication required'}), 401
            
            if not PermissionChecker.has_all_permissions(*permission_names):
                logger.warning(
                    f"User {current_user.username} attempted to access endpoint "
                    f"without all required permissions: {permission_names}"
                )
                return jsonify({'error': f'All of these permissions required: {", ".join(permission_names)}'}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def require_role(role_name):
    """
    Decorator to require a specific role for a route.
    
    Args:
        role_name: Name of the required role
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                logger.warning("Unauthenticated access attempt to protected endpoint")
                return jsonify({'error': 'Authentication required'}), 401
            
            if not current_user.role or current_user.role.name != role_name:
                logger.warning(
                    f"User {current_user.username} attempted to access endpoint "
                    f"without required role: {role_name}"
                )
                return jsonify({'error': f'Role required: {role_name}'}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator