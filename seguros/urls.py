from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Auth
    path('login/', auth_views.LoginView.as_view(template_name='seguros/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Cambio de contraseña (usuario logueado)
    path('password/cambiar/', auth_views.PasswordChangeView.as_view(
        template_name='seguros/password_form.html',
        success_url='/password/cambiar/listo/'
    ), name='password_change'),
    path('password/cambiar/listo/', auth_views.PasswordChangeDoneView.as_view(
        template_name='seguros/password_done.html'
    ), name='password_change_done'),

    # Restablecer contraseña olvidada (desde el login)
    path('password/recuperar/', auth_views.PasswordResetView.as_view(
        template_name='seguros/password_reset_form.html',
        email_template_name='seguros/password_reset_email.html',
        success_url='/password/recuperar/enviado/'
    ), name='password_reset'),
    path('password/recuperar/enviado/', auth_views.PasswordResetDoneView.as_view(
        template_name='seguros/password_reset_done.html'
    ), name='password_reset_done'),
    path('password/recuperar/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='seguros/password_reset_confirm.html',
        success_url='/password/recuperar/completado/'
    ), name='password_reset_confirm'),
    path('password/recuperar/completado/', auth_views.PasswordResetCompleteView.as_view(
        template_name='seguros/password_reset_complete.html'
    ), name='password_reset_complete'),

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
    path('personal/', views.lista_personal, name='lista_personal'),
    path('personal/nuevo/', views.crear_personal, name='crear_personal'),
    path('personal/<int:pk>/estado/', views.toggle_personal, name='toggle_personal'),
    path('personal/<int:pk>/editar/', views.editar_personal, name='editar_personal'),
    path('personal/<int:pk>/clave/', views.resetear_clave_personal, name='resetear_clave_personal'),

    # Reportes imprimibles
    path('reportes/poliza/<int:pk>/', views.reporte_poliza, name='reporte_poliza'),
    path('reportes/cartera/', views.reporte_cartera, name='reporte_cartera'),
    path('reportes/siniestros/', views.reporte_siniestros, name='reporte_siniestros'),

    # Notificaciones
    path('notificaciones/leer/<str:notif_id>/', views.leer_notificacion, name='leer_notificacion'),
    path('notificaciones/marcar-leidas/', views.marcar_notificaciones_leidas, name='marcar_notificaciones_leidas'),
    path('cumpleanos/ver/<str:cumple_id>/<int:cliente_pk>/', views.ver_cumpleanos, name='ver_cumpleanos'),
]

