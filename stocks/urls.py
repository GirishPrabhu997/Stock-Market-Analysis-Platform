from django.urls import path
from django.contrib.auth import views as auth_views
from . import views 

urlpatterns = [
    path('', views.index, name='index'), 
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
    path('get_stock_data/', views.get_stock_data, name='get_stock_data'),
    path('execute_trade/', views.execute_trade, name='execute_trade'),
    path('get_portfolio_data/', views.get_portfolio_data, name='get_portfolio_data'),
]