from django.contrib import admin
from .models import Cliente, Aseguradora, Poliza, Cuota, Pago, Siniestro


class CuotaInline(admin.TabularInline):
    model = Cuota
    extra = 0
    readonly_fields = ('numero', 'fecha_vencimiento', 'monto', 'estado_pago')
    can_delete = False

    @admin.display(description="Pagada", boolean=True)
    def estado_pago(self, obj):
        return obj.pagada


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('cedula', 'nombre', 'apellido', 'telefono', 'email', 'fecha_registro')
    search_fields = ('cedula', 'nombre', 'apellido', 'email')
    list_filter = ('fecha_registro',)


@admin.register(Aseguradora)
class AseguradoraAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'rif', 'telefono')
    search_fields = ('nombre', 'rif')


@admin.register(Poliza)
class PolizaAdmin(admin.ModelAdmin):
    list_display = ('numero_poliza', 'cliente', 'aseguradora', 'ramo', 'forma_pago', 'estado')
    list_filter = ('estado', 'ramo', 'forma_pago', 'aseguradora')
    search_fields = ('numero_poliza', 'cliente__cedula', 'cliente__nombre', 'cliente__apellido')
    inlines = [CuotaInline]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        obj.generar_cuotas()


@admin.register(Cuota)
class CuotaAdmin(admin.ModelAdmin):
    list_display = ('poliza', 'numero', 'fecha_vencimiento', 'monto', 'estado_pago')
    list_filter = ('fecha_vencimiento',)
    search_fields = ('poliza__numero_poliza', 'poliza__cliente__cedula')

    @admin.display(description="Pagada", boolean=True)
    def estado_pago(self, obj):
        return obj.pagada


@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    list_display = ('poliza', 'cuota', 'fecha_pago', 'monto', 'referencia')
    list_filter = ('fecha_pago',)
    search_fields = ('poliza__numero_poliza', 'referencia')


@admin.register(Siniestro)
class SiniestroAdmin(admin.ModelAdmin):
    list_display = ('id', 'poliza', 'tipo', 'fecha_ocurrencia', 'monto_reclamado', 'indemnizado')
    list_filter = ('tipo', 'indemnizado', 'fecha_ocurrencia')
    search_fields = ('poliza__numero_poliza', 'nombre_afectado', 'apellido_afectado')

