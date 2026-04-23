from django.contrib import admin
from django.urls import path
from core import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.login_view, name='login'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('fiche-paie/', views.fiche_paie, name='fiche_paie'),
    path('api/employee/add/', views.employee_add, name='employee_add'),
    path('api/employee/<int:emp_id>/', views.employee_detail, name='employee_detail'),
    path('api/employee/<int:emp_id>/update/', views.employee_update, name='employee_update'),
    path('api/employee/<int:emp_id>/delete/', views.employee_delete, name='employee_delete'),
    path('api/fiches/', views.get_fiches, name='get_fiches'),
    path('api/fiche-paie/save/', views.save_fiche_paie, name='save_fiche_paie'),
]