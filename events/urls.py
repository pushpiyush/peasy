from django.urls import path
from . import views 

urlpatterns = [
    path('', views.index, name='index'),
    path('events/<int:event_id>/', views.event_detail, name='event_detail'),
    path('events/new', views.create_event, name='create_event'),
    path('events/<int:event_id>/edit/', views.edit_event, name='edit_event'),
    path('events/<int:event_id>/scan/', views.scanner, name='scanner'),
    path('events/<int:event_id>/attendees/', views.attendees, name='attendees'),
    path('tickets/', views.tickets_list, name='tickets_list'),
    path('tickets/<str:ticket_code>/', views.ticket_detail, name='ticket_detail'),
    path('clubs/', views.clubs, name='clubs' ),
    path('clubs/new', views.create_club, name='create_club' ),
    path('clubs/<int:club_id>/', views.club_detail, name='club_detail' ),
    path('clubs/<int:club_id>/manage', views.manage_club, name='manage_club' ),
    path('clubs/<int:club_id>/members', views.club_members, name='club_members' ),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('accounts/signup/', views.signup, name='signup'),
    path('api/register_event/', views.register_event, name='register_event'),

]