from django import forms
from .models import Aseguradora, Cliente, Poliza, Pago, Siniestro

class EstiloBootstrapMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'form-check-input'
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs['class'] = 'form-select'
            else:
                field.widget.attrs['class'] = 'form-control'

class AseguradoraForm(EstiloBootstrapMixin, forms.ModelForm):
    class Meta:
        model = Aseguradora
        fields = ['nombre', 'rif', 'telefono', 'logo']

class ClienteForm(EstiloBootstrapMixin, forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ['cedula', 'nombre', 'apellido', 'fecha_nacimiento', 'telefono', 'email', 'direccion']
        widgets = {
            'fecha_nacimiento': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'direccion': forms.Textarea(attrs={'rows': 2}),
        }

class PolizaForm(EstiloBootstrapMixin, forms.ModelForm):
    class Meta:
        model = Poliza
        fields = [
            'numero_poliza', 'cliente', 'aseguradora', 'ramo',
            'forma_pago', 'fecha_inicio', 'fecha_vencimiento',
            'prima_anual', 'porcentaje_impuesto', 'estado'
        ]
        widgets = {
            'fecha_inicio': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'fecha_vencimiento': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
        }

class PagoForm(EstiloBootstrapMixin, forms.ModelForm):
    class Meta:
        model = Pago
        fields = ['cuota', 'fecha_pago', 'monto', 'referencia']
        widgets = {
            'fecha_pago': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }

    def __init__(self, *args, poliza, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.poliza = poliza
        pendientes = [c.pk for c in poliza.cuotas.all() if not c.pagada]
        campo = self.fields['cuota']
        campo.queryset = poliza.cuotas.filter(pk__in=pendientes)
        campo.required = True
        campo.label_from_instance = lambda c: (
            f"Cuota {c.numero} - vence {c.fecha_vencimiento:%d/%m/%Y} - debe ${self.saldo(c)}")

    @staticmethod
    def saldo(cuota):
        return cuota.monto - sum(p.monto for p in cuota.pagos.all())

    def clean(self):
        datos = super().clean()
        cuota, monto = datos.get('cuota'), datos.get('monto')
        if cuota and monto is not None:
            if monto <= 0:
                self.add_error('monto', 'El monto debe ser mayor que cero.')
            elif monto > self.saldo(cuota):
                self.add_error('monto', f'El monto supera el saldo de la cuota (${self.saldo(cuota)}).')
        return datos

class SiniestroForm(EstiloBootstrapMixin, forms.ModelForm):
    class Meta:
        model = Siniestro
        fields = ['poliza', 'tipo', 'nombre_afectado', 'apellido_afectado', 'fecha_ocurrencia', 'descripcion', 'monto_reclamado', 'indemnizado']
        widgets = {
            'fecha_ocurrencia': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'descripcion': forms.Textarea(attrs={'rows': 3}),
        }

