from django.urls import path
from . import views 

urlpatterns = [
    path('', views.index, name='index'),
    # path('login/', views.login_view, name='login'),
     path('accounts/signup/', views.signup, name='signup'),
    # path('logout/', views.logout_view, name='logout'),
    path('events/', views.events_list, name='events_list'),
    path('events/<int:event_id>/', views.event_detail, name='event_detail'),
    path('events/new', views.create_event, name='create_event'),
    path('events/<int:event_id>/edit/', views.edit_event, name='edit_event'),
    path('events/<int:event_id>/scan/', views.scanner, name='scan_qr_code'),
    path('tickets/', views.tickets_list, name='tickets_list'),
    path('tickets/<str:ticket_code>/', views.ticket_detail, name='ticket_detail'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('api/register_event/', views.register_event, name='register_event'),

]