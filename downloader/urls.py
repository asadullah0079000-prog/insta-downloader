from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('api/preview/', views.preview_media, name='preview'),
    path('api/download/', views.download_media, name='download'),
    path('api/profile/', views.download_profile, name='profile'),
    path('api/thumbnail/', views.proxy_thumbnail, name='thumbnail'),
    path('privacy/', views.privacy, name='privacy'),
    path('terms/', views.terms, name='terms'),
    path('dmca/', views.dmca, name='dmca'),
    path('about/', views.about, name='about'),
]