from decimal import Decimal
from django import forms
from django.contrib.auth.models import User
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
            'prima_anual', 'porcentaje_impuesto', 'estado', 'documento_pdf'
        ]
        widgets = {
            'fecha_inicio': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'fecha_vencimiento': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
        }

    def clean(self):
        datos = super().clean()
        inicio = datos.get('fecha_inicio')
        fin = datos.get('fecha_vencimiento')
        forma = datos.get('forma_pago')
        if inicio and fin:
            if fin <= inicio:
                self.add_error('fecha_vencimiento', 'La fecha de vencimiento debe ser posterior a la fecha de inicio.')
            dias = (fin - inicio).days
            minimos = {'ANUAL': 300, 'SEMESTRAL': 180, 'TRIMESTRAL': 270}
            if forma in minimos and dias < minimos[forma]:
                self.add_error('fecha_vencimiento', f'Para pago {forma.lower()}, la vigencia debe cubrir al menos {minimos[forma]} días (1 año recomendado).')
        return datos

class PagoForm(EstiloBootstrapMixin, forms.ModelForm):
    class Meta:
        model = Pago
        fields = ['cuota', 'fecha_pago', 'monto', 'tasa_bcv', 'monto_bs', 'referencia']
        widgets = {
            'fecha_pago': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'tasa_bcv': forms.NumberInput(attrs={'step': '0.0001', 'placeholder': 'Opcional si paga en Bs.'}),
            'monto_bs': forms.NumberInput(attrs={'step': '0.01', 'placeholder': 'Se calcula solo si pones tasa'}),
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
        tasa, bs = datos.get('tasa_bcv'), datos.get('monto_bs')

        if cuota and monto is not None:
            if monto <= 0:
                self.add_error('monto', 'El monto debe ser mayor que cero.')
            elif monto > self.saldo(cuota):
                self.add_error('monto', f'El monto supera el saldo de la cuota (${self.saldo(cuota)}).')
            elif tasa and not bs:
                datos['monto_bs'] = (monto * tasa).quantize(Decimal('0.01'))
        return datos

class SiniestroForm(EstiloBootstrapMixin, forms.ModelForm):
    class Meta:
        model = Siniestro
        fields = ['poliza', 'tipo', 'nombre_afectado', 'apellido_afectado', 'fecha_ocurrencia', 'descripcion', 'monto_reclamado', 'indemnizado', 'soporte']
        widgets = {
            'fecha_ocurrencia': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'descripcion': forms.Textarea(attrs={'rows': 3}),
        }


class RegistroPersonalForm(EstiloBootstrapMixin, forms.ModelForm):
    ROLES = [
        ('ADMIN', 'Administrador (Acceso total)'),
        ('OPERADOR', 'Operador (Crear y editar registros)'),
        ('SOLO_VISTA', 'Solo Vista / Auditor (Solo lectura)'),
    ]
    password = forms.CharField(label="Contraseña inicial", widget=forms.PasswordInput)
    rol = forms.ChoiceField(label="Perfil / Nivel de acceso", choices=ROLES)

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']
        labels = {
            'username': 'Usuario de acceso',
            'first_name': 'Nombre',
            'last_name': 'Apellido',
            'email': 'Correo electrónico (para recuperar clave)',
        }


class ResetClaveAdminForm(EstiloBootstrapMixin, forms.Form):
    nueva_clave = forms.CharField(label="Nueva contraseña temporal", widget=forms.PasswordInput, min_length=6)
    confirmar_clave = forms.CharField(label="Confirmar nueva contraseña", widget=forms.PasswordInput, min_length=6)

    def clean(self):
        datos = super().clean()
        if datos.get('nueva_clave') != datos.get('confirmar_clave'):
            self.add_error('confirmar_clave', 'Las contraseñas no coinciden.')
        return datos


class EditarPersonalForm(EstiloBootstrapMixin, forms.ModelForm):
    ROLES = [
        ('ADMIN', 'Administrador (Acceso total)'),
        ('OPERADOR', 'Operador (Crear y editar registros)'),
        ('SOLO_VISTA', 'Solo Vista / Auditor (Solo lectura)'),
    ]
    rol = forms.ChoiceField(label="Perfil / Nivel de acceso", choices=ROLES)

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']
        labels = {
            'username': 'Usuario de acceso',
            'first_name': 'Nombre',
            'last_name': 'Apellido',
            'email': 'Correo electrónico',
        }
