from datetime import date, timedelta
from .models import Cliente, Cuota, Poliza

def notificaciones_y_cumpleanos(request):
    if not request.user.is_authenticated:
        return {}

    hoy = date.today()
    en_7_dias = hoy + timedelta(days=7)
    vistas = set(request.session.get('notificaciones_vistas', []))
    cumples_vistos = set(request.session.get('cumples_vistos', []))

    # Cumpleaños hoy
    cumpleanos_hoy = []
    for c in Cliente.objects.exclude(fecha_nacimiento__isnull=True).filter(
        fecha_nacimiento__month=hoy.month,
        fecha_nacimiento__day=hoy.day,
    ):
        cid = f"cumple_{c.pk}_{hoy.year}"
        c.visto = cid in cumples_vistos
        c.notif_id = cid
        cumpleanos_hoy.append(c)

    # Cumpleaños próximos 7 días (sin contar hoy, soporta cambio de año)
    cumpleanos_proximos = []
    for c in Cliente.objects.exclude(fecha_nacimiento__isnull=True):
        for anio in (hoy.year, hoy.year + 1):
            try:
                cumple = c.fecha_nacimiento.replace(year=anio)
            except ValueError:
                cumple = c.fecha_nacimiento.replace(year=anio, day=28)
            if hoy < cumple <= en_7_dias:
                cid = f"cumple_{c.pk}_{anio}"
                c.visto = cid in cumples_vistos
                c.notif_id = cid
                cumpleanos_proximos.append(c)
                break

    cumples_no_vistos = sum(1 for c in cumpleanos_hoy if not c.visto) + sum(1 for c in cumpleanos_proximos if not c.visto)

    # Notificaciones
    notificaciones = []
    polizas_por_vencer = Poliza.objects.filter(
        estado='ACTIVA',
        fecha_vencimiento__gte=hoy,
        fecha_vencimiento__lte=hoy + timedelta(days=30),
    ).select_related('cliente')[:10]
    for p in polizas_por_vencer:
        nid = f"venc_{p.pk}"
        notificaciones.append({
            'id': nid,
            'tipo': 'vencimiento',
            'texto': f'Póliza {p.numero_poliza} vence el {p.fecha_vencimiento}',
            'url': f'/polizas/{p.pk}/',
            'leida': nid in vistas,
        })

    cuotas_pendientes = Cuota.objects.filter(
        fecha_vencimiento__gte=hoy,
        fecha_vencimiento__lte=en_7_dias,
    ).select_related('poliza', 'poliza__cliente')[:10]
    for c in cuotas_pendientes:
        if not c.pagada:
            nid = f"cuota_{c.pk}"
            notificaciones.append({
                'id': nid,
                'tipo': 'cuota',
                'texto': f'Cuota #{c.numero} de {c.poliza.numero_poliza} vence {c.fecha_vencimiento}',
                'url': f'/polizas/{c.poliza.pk}/',
                'leida': nid in vistas,
            })

    no_leidas = sum(1 for n in notificaciones if not n['leida'])

    return {
        'cumpleanos_hoy': cumpleanos_hoy,
        'cumpleanos_proximos': cumpleanos_proximos,
        'notificaciones': notificaciones,
        'total_notificaciones': no_leidas,
        'total_cumpleanos': cumples_no_vistos,
    }
