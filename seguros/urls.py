from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Auth
    path('login/', auth_views.LoginView.as_view(template_name='seguros/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Aplicación
    path('', views.dashboard, name='dashboard'),
    path('aseguradoras/', views.lista_aseguradoras, name='lista_aseguradoras'),
    path('aseguradoras/nueva/', views.crear_aseguradora, name='crear_aseguradora'),
    path('aseguradoras/<int:pk>/editar/', views.editar_aseguradora, name='editar_aseguradora'),

    path('clientes/', views.lista_clientes, name='lista_clientes'),
    path('clientes/nuevo/', views.crear_cliente, name='crear_cliente'),
    path('clientes/<int:pk>/', views.detalle_cliente, name='detalle_cliente'),
    path('clientes/<int:pk>/editar/', views.editar_cliente, name='editar_cliente'),

    path('polizas/', views.lista_polizas, name='lista_polizas'),
    path('polizas/nueva/', views.crear_poliza, name='crear_poliza'),
    path('polizas/<int:pk>/', views.detalle_poliza, name='detalle_poliza'),
    path('polizas/<int:pk>/editar/', views.editar_poliza, name='editar_poliza'),
    path('polizas/<int:pk>/renovar/', views.renovar_poliza, name='renovar_poliza'),

    path('pagos/nuevo/', views.registrar_pago, name='registrar_pago'),

    path('siniestros/', views.lista_siniestros, name='lista_siniestros'),
    path('siniestros/nuevo/', views.crear_siniestro, name='crear_siniestro'),
    path('siniestros/<int:pk>/editar/', views.editar_siniestro, name='editar_siniestro'),

    # Reportes imprimibles
    path('reportes/poliza/<int:pk>/', views.reporte_poliza, name='reporte_poliza'),
    path('reportes/cartera/', views.reporte_cartera, name='reporte_cartera'),
    path('reportes/siniestros/', views.reporte_siniestros, name='reporte_siniestros'),

    # Notificaciones
    path('notificaciones/leer/<str:notif_id>/', views.leer_notificacion, name='leer_notificacion'),
    path('notificaciones/marcar-leidas/', views.marcar_notificaciones_leidas, name='marcar_notificaciones_leidas'),
    path('cumpleanos/ver/<str:cumple_id>/<int:cliente_pk>/', views.ver_cumpleanos, name='ver_cumpleanos'),
]

