from django.urls import path
from analysis_app import views

urlpatterns = [path('', views.index, name='index'), path('results/<int:pk>/', views.detail, name='detail')]
