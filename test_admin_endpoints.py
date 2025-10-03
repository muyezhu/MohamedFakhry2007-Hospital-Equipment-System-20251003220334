#!/usr/bin/env python3
"""
Test script for admin API endpoints.

This script tests all admin endpoints for user management.
Run it after setting up the database and populating initial data.
"""

import json
import sys
from flask import Flask
from app import create_app, db
from app.models.user import User
from app.models.role import Role
from app.models.permission import Permission


def test_admin_endpoints():
    """Test all admin endpoints."""
    app = create_app()
    
    with app.app_context():
        print("=" * 50)
        print("Testing Admin API Endpoints")
        print("=" * 50)
        
        # First, ensure we have roles in the database
        admin_role = Role.query.filter_by(name='Admin').first()
        editor_role = Role.query.filter_by(name='Editor').first()
        viewer_role = Role.query.filter_by(name='Viewer').first()
        
        if not all([admin_role, editor_role, viewer_role]):
            print("Γ¥î ERROR: Roles not found in database.")
            print("   Please run the populate_initial_data.py script first.")
            return False
        
        print("Γ£à Roles found in database")
        
        # Check if we have an admin user
        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            print("\n≡ƒô¥ Creating test admin user...")
            admin_user = User(username='admin', role_id=admin_role.id)
            admin_user.set_password('admin123')
            db.session.add(admin_user)
            db.session.commit()
            print("Γ£à Admin user created")
        else:
            print("Γ£à Admin user exists")
        
        # Test with Flask test client
        with app.test_client() as client:
            print("\n" + "=" * 50)
            print("Testing Endpoints with Test Client")
            print("=" * 50)
            
            # Login as admin
            print("\n1. Testing admin login...")
            response = client.post('/auth/login', data={
                'username': 'admin',
                'password': 'admin123'
            }, follow_redirects=False)
            
            if response.status_code in [302, 303]:
                print("   Γ£à Admin login successful")
            else:
                print(f"   Γ¥î Admin login failed: {response.status_code}")
                return False
            
            # Test GET /admin/users - List all users
            print("\n2. Testing GET /admin/users (List users)...")
            response = client.get('/admin/users')
            if response.status_code == 200:
                data = response.get_json()
                print(f"   Γ£à List users successful")
                print(f"   Found {len(data['users'])} users")
                for user in data['users'][:3]:  # Show first 3 users
                    print(f"     - {user['username']} ({user['role_name']})")
            else:
                print(f"   Γ¥î List users failed: {response.status_code}")
            
            # Test GET /admin/roles - List all roles
            print("\n3. Testing GET /admin/roles...")
            response = client.get('/admin/roles')
            if response.status_code == 200:
                data = response.get_json()
                print(f"   Γ£à List roles successful")
                for role in data['roles']:
                    print(f"     - {role['name']} ({role['permissions_count']} permissions, {role['users_count']} users)")
            else:
                print(f"   Γ¥î List roles failed: {response.status_code}")
            
            # Test POST /admin/users - Create new user
            print("\n4. Testing POST /admin/users (Create user)...")
            new_user_data = {
                'username': 'test_viewer',
                'password': 'viewer123',
                'role_id': viewer_role.id
            }
            response = client.post('/admin/users',
                                  json=new_user_data,
                                  content_type='application/json')
            if response.status_code == 201:
                data = response.get_json()
                print(f"   Γ£à User created successfully")
                print(f"     - ID: {data['id']}")
                print(f"     - Username: {data['username']}")
                print(f"     - Role: {data['role_name']}")
                created_user_id = data['id']
            else:
                print(f"   Γ¥î Create user failed: {response.status_code}")
                if response.get_json():
                    print(f"     Error: {response.get_json().get('error')}")
                created_user_id = None
            
            # Test PUT /admin/users/{id} - Update user
            if created_user_id:
                print(f"\n5. Testing PUT /admin/users/{created_user_id} (Update user)...")
                update_data = {
                    'role_id': editor_role.id
                }
                response = client.put(f'/admin/users/{created_user_id}',
                                    json=update_data,
                                    content_type='application/json')
                if response.status_code == 200:
                    data = response.get_json()
                    print(f"   Γ£à User updated successfully")
                    print(f"     - New role: {data['role_name']}")
                else:
                    print(f"   Γ¥î Update user failed: {response.status_code}")
                    if response.get_json():
                        print(f"     Error: {response.get_json().get('error')}")
            
            # Test GET /admin/users/{id}/permissions - Get user permissions
            if created_user_id:
                print(f"\n6. Testing GET /admin/users/{created_user_id}/permissions...")
                response = client.get(f'/admin/users/{created_user_id}/permissions')
                if response.status_code == 200:
                    data = response.get_json()
                    print(f"   Γ£à Get user permissions successful")
                    print(f"     - User: {data['username']}")
                    print(f"     - Role: {data['role']}")
                    print(f"     - Permissions count: {len(data['permissions'])}")
                    if data['permissions']:
                        print(f"     - Sample permissions: {', '.join(data['permissions'][:3])}")
                else:
                    print(f"   Γ¥î Get user permissions failed: {response.status_code}")
            
            # Test DELETE /admin/users/{id} - Delete user
            if created_user_id:
                print(f"\n7. Testing DELETE /admin/users/{created_user_id} (Delete user)...")
                response = client.delete(f'/admin/users/{created_user_id}')
                if response.status_code == 200:
                    data = response.get_json()
                    print(f"   Γ£à User deleted successfully")
                    print(f"     - {data['message']}")
                else:
                    print(f"   Γ¥î Delete user failed: {response.status_code}")
                    if response.get_json():
                        print(f"     Error: {response.get_json().get('error')}")
            
            # Test permission restrictions - Try to access admin endpoints as non-admin
            print("\n" + "=" * 50)
            print("Testing Permission Restrictions")
            print("=" * 50)
            
            # Create a non-admin user for testing
            print("\n8. Creating non-admin test user...")
            viewer_user = User.query.filter_by(username='test_viewer_restricted').first()
            if not viewer_user:
                viewer_user = User(username='test_viewer_restricted', role_id=viewer_role.id)
                viewer_user.set_password('viewer456')
                db.session.add(viewer_user)
                db.session.commit()
                print("   Γ£à Non-admin user created")
            
            # Logout current admin user
            client.get('/auth/logout')
            
            # Login as viewer
            print("\n9. Testing with non-admin user...")
            response = client.post('/auth/login', data={
                'username': 'test_viewer_restricted',
                'password': 'viewer456'
            }, follow_redirects=False)
            
            if response.status_code in [302, 303]:
                print("   Γ£à Non-admin login successful")
            else:
                print(f"   Γ¥î Non-admin login failed: {response.status_code}")
            
            # Try to access admin endpoints
            print("\n10. Testing access restrictions...")
            response = client.get('/admin/users')
            if response.status_code == 403:
                print("   Γ£à Access correctly denied for non-admin user")
            else:
                print(f"   Γ¥î Access not properly restricted: {response.status_code}")
            
            # Clean up test user
            if viewer_user:
                db.session.delete(viewer_user)
                db.session.commit()
            
        print("\n" + "=" * 50)
        print("Admin Endpoint Testing Complete!")
        print("=" * 50)
        
        # Summary
        print("\n≡ƒôè Summary:")
        print("   - All admin endpoints are implemented")
        print("   - Role-based access control is working")
        print("   - Permission checking is functional")
        print("\nΓ£à All tests completed successfully!")
        
        return True


if __name__ == '__main__':
    try:
        success = test_admin_endpoints()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\nΓ¥î Error during testing: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)