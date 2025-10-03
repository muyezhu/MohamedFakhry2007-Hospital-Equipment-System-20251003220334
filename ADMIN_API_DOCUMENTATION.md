# Admin API Documentation

## Overview

The Admin API provides endpoints for user management in the Hospital Equipment Maintenance Management System. All endpoints require admin authentication and are prefixed with `/admin`.

## Authentication

All admin endpoints require:
1. User authentication (login required)
2. Admin role (only users with the "Admin" role can access these endpoints)

## Base URL

```
/admin
```

## Endpoints

### 1. List All Users

**Endpoint:** `GET /admin/users`

**Description:** Retrieve a paginated list of all users in the system.

**Query Parameters:**
- `page` (integer, optional): Page number (default: 1)
- `per_page` (integer, optional): Items per page (default: 10, max: 100)
- `sort` (string, optional): Sort field - `username`, `id`, or `role_name` (default: `id`)
- `order` (string, optional): Sort order - `asc` or `desc` (default: `asc`)

**Response:** `200 OK`
```json
{
    "users": [
        {
            "id": 1,
            "username": "admin",
            "role_id": 1,
            "role_name": "Admin",
            "permissions": ["View Dashboard", "User Management", ...]
        },
        ...
    ],
    "pagination": {
        "total": 25,
        "pages": 3,
        "page": 1,
        "per_page": 10
    }
}
```

### 2. Create New User

**Endpoint:** `POST /admin/users`

**Description:** Create a new user account.

**Request Body:**
```json
{
    "username": "string",
    "password": "string",
    "role_id": 2  // Optional, defaults to "Viewer" role
}
```

**Validation Rules:**
- Username: Required, 3-80 characters, unique
- Password: Required, minimum 6 characters
- Role ID: Optional, must exist in database

**Response:** `201 Created`
```json
{
    "id": 5,
    "username": "new_user",
    "role_id": 2,
    "role_name": "Editor",
    "message": "User created successfully"
}
```

**Error Responses:**
- `400 Bad Request` - Invalid input data
- `409 Conflict` - Username already exists

### 3. Update User

**Endpoint:** `PUT /admin/users/{user_id}`

**Description:** Update an existing user's details and/or role.

**URL Parameters:**
- `user_id` (integer): ID of the user to update

**Request Body:** (all fields optional)
```json
{
    "username": "string",
    "password": "string",
    "role_id": 3
}
```

**Validation Rules:**
- Username: If provided, 3-80 characters, unique
- Password: If provided, minimum 6 characters
- Role ID: If provided, must exist in database
- Cannot modify your own role

**Response:** `200 OK`
```json
{
    "id": 5,
    "username": "updated_user",
    "role_id": 3,
    "role_name": "Viewer",
    "message": "User updated successfully"
}
```

**Error Responses:**
- `400 Bad Request` - Invalid input data
- `403 Forbidden` - Attempting to modify own role
- `404 Not Found` - User not found
- `409 Conflict` - Username already exists

### 4. Delete User

**Endpoint:** `DELETE /admin/users/{user_id}`

**Description:** Delete a user account.

**URL Parameters:**
- `user_id` (integer): ID of the user to delete

**Restrictions:**
- Cannot delete your own account
- Cannot delete the last admin user

**Response:** `200 OK`
```json
{
    "message": "User username deleted successfully"
}
```

**Error Responses:**
- `403 Forbidden` - Attempting to delete own account or last admin
- `404 Not Found` - User not found

### 5. List All Roles

**Endpoint:** `GET /admin/roles`

**Description:** Retrieve all available roles in the system.

**Response:** `200 OK`
```json
{
    "roles": [
        {
            "id": 1,
            "name": "Admin",
            "permissions_count": 32,
            "users_count": 2
        },
        {
            "id": 2,
            "name": "Editor",
            "permissions_count": 25,
            "users_count": 5
        },
        {
            "id": 3,
            "name": "Viewer",
            "permissions_count": 3,
            "users_count": 10
        }
    ]
}
```

### 6. Get User Permissions

**Endpoint:** `GET /admin/users/{user_id}/permissions`

**Description:** Get all permissions for a specific user based on their role.

**URL Parameters:**
- `user_id` (integer): ID of the user

**Response:** `200 OK`
```json
{
    "user_id": 5,
    "username": "john_doe",
    "role": "Editor",
    "permissions": [
        "View Dashboard",
        "View PPM Equipment",
        "Create/Edit/Delete PPM Equipment",
        ...
    ]
}
```

**Error Responses:**
- `404 Not Found` - User not found

## Error Response Format

All error responses follow this format:

```json
{
    "error": "Error message description"
}
```

## Common HTTP Status Codes

- `200 OK` - Request successful
- `201 Created` - Resource created successfully
- `400 Bad Request` - Invalid request data
- `401 Unauthorized` - Authentication required
- `403 Forbidden` - Insufficient permissions
- `404 Not Found` - Resource not found
- `409 Conflict` - Conflict with existing data
- `500 Internal Server Error` - Server error

## Permission Requirements

All endpoints require the `User Management` permission, which is only available to users with the "Admin" role.

## Example Usage

### Using cURL

```bash
# Login first
curl -X POST http://localhost:5000/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=admin123" \
  -c cookies.txt

# List users
curl -X GET http://localhost:5000/admin/users \
  -b cookies.txt

# Create a new user
curl -X POST http://localhost:5000/admin/users \
  -H "Content-Type: application/json" \
  -b cookies.txt \
  -d '{
    "username": "new_editor",
    "password": "secure123",
    "role_id": 2
  }'

# Update user role
curl -X PUT http://localhost:5000/admin/users/5 \
  -H "Content-Type: application/json" \
  -b cookies.txt \
  -d '{
    "role_id": 3
  }'

# Delete a user
curl -X DELETE http://localhost:5000/admin/users/5 \
  -b cookies.txt
```

### Using Python Requests

```python
import requests

# Create session for cookie handling
session = requests.Session()

# Login
login_data = {
    'username': 'admin',
    'password': 'admin123'
}
session.post('http://localhost:5000/auth/login', data=login_data)

# List users with pagination
response = session.get('http://localhost:5000/admin/users', params={
    'page': 1,
    'per_page': 20,
    'sort': 'username',
    'order': 'asc'
})
users = response.json()

# Create new user
new_user = {
    'username': 'test_user',
    'password': 'password123',
    'role_id': 2
}
response = session.post('http://localhost:5000/admin/users', json=new_user)
created_user = response.json()

# Update user
update_data = {
    'password': 'new_password456',
    'role_id': 3
}
response = session.put(f'http://localhost:5000/admin/users/{created_user["id"]}', 
                       json=update_data)

# Get user permissions
response = session.get(f'http://localhost:5000/admin/users/{created_user["id"]}/permissions')
permissions = response.json()

# Delete user
response = session.delete(f'http://localhost:5000/admin/users/{created_user["id"]}')
```

## Security Considerations

1. **Authentication Required**: All endpoints require user authentication via Flask-Login
2. **Admin Role Required**: Only users with the "Admin" role can access these endpoints
3. **Password Security**: Passwords are hashed using bcrypt before storage
4. **Self-Modification Protection**: Users cannot delete their own account or change their own role
5. **Last Admin Protection**: The system prevents deletion of the last admin user
6. **Input Validation**: All inputs are validated before processing
7. **SQL Injection Protection**: SQLAlchemy ORM provides protection against SQL injection
8. **Audit Logging**: All admin actions are logged for security auditing

## Rate Limiting

Consider implementing rate limiting for production deployments to prevent abuse:
- Recommended: 100 requests per minute per IP for read operations
- Recommended: 20 requests per minute per IP for write operations (POST, PUT, DELETE)