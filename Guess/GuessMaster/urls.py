from django.urls import path
from . import views

urlpatterns = [
    path('', views.game, name='game'),
    path('new/', views.new_game_view, name='new_game'),
]