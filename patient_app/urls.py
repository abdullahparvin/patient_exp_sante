from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about", views.about_page, name="about"),
    path("contact", views.contact_page, name="contact"),
    path("register", views.register, name="register"),
    path("login", views.login_page, name="login"),
    path("logout", views.logout_page, name="logout"),
    path("info", views.get_info, name="info"),
    path("ask", views.ask, name="ask"),
]
