from django.urls import path
from .views import manage_users, toggle_user_active, edit_user, delete_user

urlpatterns = [
    path("manage-users/", manage_users, name="manage_users"),
    path("toggle-user/<int:user_id>/", toggle_user_active, name="toggle_user_active"),
    path("edit-user/<int:user_id>/", edit_user, name="edit_user"),
    path("delete-user/<int:user_id>/", delete_user, name="delete_user"),
]
