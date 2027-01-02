from django.urls import path

from . import views

urlpatterns = [
    path("", views.page, name="home"),
    path("residential/", views.page, {"name": "residential"}, name="residential"),
    path("commercial/", views.page, {"name": "commercial"}, name="commercial"),
    path("about/", views.page, {"name": "about"}, name="about"),
    path("contact/", views.page, {"name": "contact"}, name="contact"),
    path("projects/category/<slug:slug>/", views.category, name="category"),
    path("projects/<slug:slug>/", views.project, name="project"),
    path("services/<slug:slug>/", views.service, name="service"),
    path("enquiry/", views.enquiry, name="enquiry"),
    path("robots.txt", views.robots),
    path("sitemap.xml", views.sitemap),
]
