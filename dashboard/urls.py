from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.overview, name="overview"),
    path("login/", views.Login.as_view(), name="login"),
    path("logout/", LogoutView.as_view(next_page="dashboard:login"), name="logout"),
    path("password/", views.require()(views.ChangePassword.as_view()), name="password"),
    path("media/", views.media_list, name="media"),
    path("media/<int:pk>/", views.media_edit, name="media-edit"),
    path("media/<int:pk>/delete/", views.media_delete, name="media-delete"),
    path("enquiries/", views.enquiry_list, name="enquiries"),
    path("enquiries/export.csv", views.enquiry_export, name="enquiry-export"),
    path("enquiries/<int:pk>/", views.enquiry_detail, name="enquiry"),
    path("users/", views.user_list, name="users"),
    path("users/add/", views.user_edit, name="user-add"),
    path("users/<int:pk>/", views.user_edit, name="user-edit"),
    path("users/<int:pk>/delete/", views.user_delete, name="user-delete"),
    path("<slug:key>/", views.list_view, name="list"),
    path("<slug:key>/add/", views.add_view, name="add"),
    path("<slug:key>/<int:pk>/", views.edit_view, name="edit"),
    path("<slug:key>/<int:pk>/delete/", views.delete_view, name="delete"),
    path("<slug:key>/<int:pk>/toggle/", views.toggle_view, name="toggle"),
    path("<slug:key>/<int:pk>/move/<slug:direction>/", views.move_view, name="move"),
]
