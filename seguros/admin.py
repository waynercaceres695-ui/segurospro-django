from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin
from .models import Aseguradora, Cliente, Poliza, Cuota, Pago, Siniestro

@admin.register(Cliente)
class ClienteAdmin(SimpleHistoryAdmin):
    list_display = ('cedula', 'nombre', 'apellido', 'telefono', 'email')
    search_fields = ('cedula', 'nombre', 'apellido')

@admin.register(Poliza)
class PolizaAdmin(SimpleHistoryAdmin):
    list_display = ('numero_poliza', 'cliente', 'aseguradora', 'ramo', 'estado', 'prima_total')
    list_filter = ('estado', 'aseguradora', 'ramo')

@admin.register(Pago)
class PagoAdmin(SimpleHistoryAdmin):
    list_display = ('poliza', 'cuota', 'fecha_pago', 'monto', 'tasa_bcv', 'monto_bs')

@admin.register(Siniestro)
class SiniestroAdmin(SimpleHistoryAdmin):
    list_display = ('id', 'poliza', 'tipo', 'fecha_ocurrencia', 'monto_reclamado', 'indemnizado')

admin.site.register(Aseguradora)
admin.site.register(Cuota)
