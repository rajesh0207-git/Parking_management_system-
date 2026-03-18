from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('dashboard-data/', views.dashboard_data, name='dashboard_data'),
    path('category/', views.category_view, name='category'),
    path('vehicle-entry/', views.vehicle_entry, name='vehicle_entry'),
    path('vehicle-list/', views.vehicle_list, name='vehicle_list'),
    path('vehicle-exit/<int:id>/', views.vehicle_exit, name='vehicle_exit'),
    path('reports/', views.reports, name='reports'),
    path('category/delete/<int:id>/', views.delete_category, name='delete_category'),
    path('category/edit/<int:id>/', views.edit_category, name='edit_category'),
    path('invoice/<int:id>/', views.invoice, name='invoice'),
]