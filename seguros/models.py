from simple_history.models import HistoricalRecords
import calendar
from datetime import date
from decimal import Decimal, ROUND_DOWN

from django.core.validators import RegexValidator
from django.db import models, transaction

def sumar_meses(fecha, meses):
    anio, mes = divmod(fecha.month - 1 + meses, 12)
    anio, mes = fecha.year + anio, mes + 1
    return date(anio, mes, min(fecha.day, calendar.monthrange(anio, mes)[1]))

class Cliente(models.Model):
    # Formato: V-12345678, E-12345678, J-12345678-9, G-20000000-1
    cedula = models.CharField(
        "Cédula / RIF", max_length=20, unique=True,
        validators=[RegexValidator(r'^[VEJG]-\d{5,9}(-\d)?$', 'Use el formato V-12345678 o J-12345678-9')],
    )
    nombre = models.CharField("Nombres o razón social", max_length=150)
    apellido = models.CharField(max_length=100, blank=True)  # vacío para J y G
    fecha_nacimiento = models.DateField(null=True, blank=True)
    telefono = models.CharField(max_length=20)
    email = models.EmailField(unique=True)
    direccion = models.TextField(blank=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)
    history = HistoricalRecords()

    def __str__(self):
        return f"{self.nombre} {self.apellido}".strip() + f" ({self.cedula})"

class Aseguradora(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    rif = models.CharField(max_length=20, unique=True)
    telefono = models.CharField(max_length=20, blank=True)
    logo = models.ImageField(upload_to='aseguradoras/', blank=True)

    def __str__(self):
        return self.nombre

class Poliza(models.Model):
    RAMOS = [
        ('SALUD', 'Salud / HCM'),
        ('AUTO', 'Automóvil'),
        ('FUNERARIO', 'Funerario'),
        ('PATRIMONIAL', 'Patrimonial'),
        ('HOGAR', 'Hogar'),
        ('VIDA', 'Vida'),
    ]
    ESTADOS = [
        ('ACTIVA', 'Activa'),
        ('VENCIDA', 'Vencida'),
        ('ANULADA', 'Anulada'),
    ]
    FORMAS_PAGO = [
        ('MENSUAL', 'Mensual'),
        ('TRIMESTRAL', 'Trimestral'),
        ('CUATRIMESTRAL', 'Cuatrimestral'),
        ('SEMESTRAL', 'Semestral'),
        ('ANUAL', 'Anual'),
    ]
    MESES_POR_CUOTA = {'MENSUAL': 1, 'TRIMESTRAL': 3, 'CUATRIMESTRAL': 4, 'SEMESTRAL': 6, 'ANUAL': 12}

    numero_poliza = models.CharField(max_length=50, unique=True)
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, related_name='polizas')
    aseguradora = models.ForeignKey(Aseguradora, on_delete=models.PROTECT)
    ramo = models.CharField(max_length=20, choices=RAMOS)
    forma_pago = models.CharField(max_length=15, choices=FORMAS_PAGO, default='ANUAL')
    fecha_inicio = models.DateField()
    fecha_vencimiento = models.DateField()
    prima_anual = models.DecimalField(max_digits=12, decimal_places=2)
    porcentaje_impuesto = models.DecimalField(
        "Impuesto (%)",
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        help_text="Ej. 16.00 para IVA o 0.00 si está exenta",
    )
    estado = models.CharField(max_length=15, choices=ESTADOS, default='ACTIVA')
    documento_pdf = models.FileField('Póliza Digital (PDF)', upload_to='polizas_docs/', blank=True, null=True)
    history = HistoricalRecords()

    @property
    def monto_impuesto(self):
        return (self.prima_anual * (self.porcentaje_impuesto / Decimal('100'))).quantize(Decimal('0.01'))

    @property
    def prima_total(self):
        return self.prima_anual + self.monto_impuesto

    @transaction.atomic
    def generar_cuotas(self, forzar=False):
        """Crea las cuotas de un año sobre la prima total con impuesto."""
        if forzar and not self.pagos.exists():
            self.cuotas.all().delete()
        if self.cuotas.exists():
            return
        paso = self.MESES_POR_CUOTA[self.forma_pago]
        total = 12 // paso
        monto_total = self.prima_total
        base = (monto_total / total).quantize(Decimal('0.01'), rounding=ROUND_DOWN)
        for i in range(total):
            # La última cuota absorbe los céntimos del redondeo
            monto = base if i < total - 1 else monto_total - base * (total - 1)
            Cuota.objects.create(
                poliza=self, numero=i + 1, monto=monto,
                fecha_vencimiento=sumar_meses(self.fecha_inicio, i * paso),
            )

    def __str__(self):
        return f"{self.numero_poliza} - {self.cliente}"

class Cuota(models.Model):
    poliza = models.ForeignKey(Poliza, on_delete=models.CASCADE, related_name='cuotas')
    numero = models.PositiveSmallIntegerField()
    fecha_vencimiento = models.DateField()
    monto = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        ordering = ['fecha_vencimiento']
        constraints = [models.UniqueConstraint(fields=['poliza', 'numero'], name='cuota_unica_por_poliza')]

    @property
    def pagada(self):
        abonado = self.pagos.aggregate(t=models.Sum('monto'))['t'] or 0
        return abonado >= self.monto

    def __str__(self):
        return f"Cuota {self.numero} - {self.poliza.numero_poliza}"

class Pago(models.Model):
    poliza = models.ForeignKey(Poliza, on_delete=models.PROTECT, related_name='pagos')
    cuota = models.ForeignKey(Cuota, on_delete=models.PROTECT, related_name='pagos', null=True, blank=True)
    fecha_pago = models.DateField()
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    referencia = models.CharField(max_length=100, blank=True)
    tasa_bcv = models.DecimalField('Tasa BCV (Bs/$)', max_digits=12, decimal_places=4, blank=True, null=True)
    monto_bs = models.DecimalField('Monto en Bolívares (Bs.)', max_digits=16, decimal_places=2, blank=True, null=True)
    history = HistoricalRecords()

    def __str__(self):
        return f"Pago {self.monto} - Póliza {self.poliza.numero_poliza}"

class Siniestro(models.Model):
    TIPOS = [
        ('PERSONA', 'Persona'),
        ('PATRIMONIAL', 'Patrimonial'),
        ('AUTO', 'Auto'),
    ]
    poliza = models.ForeignKey(Poliza, on_delete=models.PROTECT, related_name='siniestros')
    tipo = models.CharField(max_length=15, choices=TIPOS, blank=True)
    # Solo si el afectado no es el titular de la póliza
    nombre_afectado = models.CharField(max_length=100, blank=True)
    apellido_afectado = models.CharField(max_length=100, blank=True)
    fecha_ocurrencia = models.DateField()
    descripcion = models.TextField()
    monto_reclamado = models.DecimalField(max_digits=12, decimal_places=2)
    indemnizado = models.BooleanField(default=False)
    soporte = models.FileField('Soporte / Foto / Informe', upload_to='siniestros_docs/', blank=True, null=True)
    history = HistoricalRecords()

    def __str__(self):
        return f"Siniestro #{self.id} - {self.poliza.numero_poliza}"

