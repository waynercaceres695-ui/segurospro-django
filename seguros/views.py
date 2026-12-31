import hashlib
from django.conf import settings
from datetime import date, timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from .forms import EditarPersonalForm, ResetClaveAdminForm, RegistroPersonalForm, AseguradoraForm, ClienteForm, PagoForm, PolizaForm, SiniestroForm
from .models import Aseguradora, Cliente, Cuota, Pago, Poliza, Siniestro

def clientes_cumpleanos(rango='hoy'):
    hoy = date.today()
    qs = Cliente.objects.exclude(fecha_nacimiento__isnull=True)
    if rango == 'hoy':
        return qs.filter(fecha_nacimiento__month=hoy.month, fecha_nacimiento__day=hoy.day)
    elif rango == 'semana':
        dias = [hoy + timedelta(days=i) for i in range(7)]
        condicion = Q()
        for d in dias:
            condicion |= Q(fecha_nacimiento__month=d.month, fecha_nacimiento__day=d.day)
        return qs.filter(condicion)
    elif rango == 'mes':
        return qs.filter(fecha_nacimiento__month=hoy.month)
    return qs.none()

@login_required
def dashboard(request):
    rango_cumple = request.GET.get('cumple', 'semana')
    hoy = date.today()
    vencimientos = list(Poliza.objects.select_related('cliente')
        .exclude(estado='ANULADA')
        .filter(fecha_vencimiento__lte=hoy + timedelta(days=30))
        .order_by('fecha_vencimiento'))
    for p in vencimientos:
        p.dias = (p.fecha_vencimiento - hoy).days
    contexto = {
        'total_clientes': Cliente.objects.count(),
        'polizas_activas': Poliza.objects.filter(estado='ACTIVA').count(),
        'total_siniestros': Siniestro.objects.filter(indemnizado=False).count(),
        'ultimas_polizas': Poliza.objects.select_related('cliente', 'aseguradora').order_by('-id')[:5],
        'proximas_cuotas': Cuota.objects.select_related('poliza', 'poliza__cliente').order_by('fecha_vencimiento')[:5],
        'cumpleaneros': clientes_cumpleanos(rango_cumple),
        'rango_cumple': rango_cumple,
        'vencimientos': vencimientos,
    }
    return render(request, 'seguros/dashboard.html', contexto)

@login_required
def lista_aseguradoras(request):
    aseguradoras = Aseguradora.objects.all().order_by('nombre')
    return render(request, 'seguros/lista_aseguradoras.html', {'aseguradoras': aseguradoras})

@login_required
def crear_aseguradora(request):
    form = AseguradoraForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        form.save()
        messages.success(request, 'Aseguradora registrada correctamente.')
        return redirect('lista_aseguradoras')
    return render(request, 'seguros/formulario.html', {'form': form, 'titulo': 'Nueva Aseguradora', 'volver': 'lista_aseguradoras'})

@login_required
def editar_aseguradora(request, pk):
    aseguradora = get_object_or_404(Aseguradora, pk=pk)
    form = AseguradoraForm(request.POST or None, request.FILES or None, instance=aseguradora)
    if form.is_valid():
        form.save()
        messages.success(request, 'Aseguradora actualizada correctamente.')
        return redirect('lista_aseguradoras')
    return render(request, 'seguros/formulario.html', {'form': form, 'titulo': f'Editar Aseguradora: {aseguradora.nombre}', 'volver': 'lista_aseguradoras'})

@login_required
def lista_clientes(request):
    q = request.GET.get('q', '').strip()
    clientes = Cliente.objects.prefetch_related('polizas__aseguradora').order_by('-fecha_registro')
    if q:
        clientes = clientes.filter(Q(cedula__icontains=q) | Q(nombre__icontains=q) | Q(apellido__icontains=q) | Q(email__icontains=q))
    for c in clientes:
        c.aseguradoras_unicas = list({p.aseguradora.id: p.aseguradora for p in c.polizas.all()}.values())
    return render(request, 'seguros/lista_clientes.html', {'clientes': clientes, 'q': q})

@login_required
def crear_cliente(request):
    form = ClienteForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, 'Cliente registrado correctamente.')
        return redirect('lista_clientes')
    aseguradoras = Aseguradora.objects.all().order_by('nombre')
    return render(request, 'seguros/formulario.html', {'form': form, 'titulo': 'Nuevo Cliente', 'volver': 'lista_clientes', 'aseguradoras': aseguradoras})

@login_required
def detalle_cliente(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    polizas = cliente.polizas.select_related('aseguradora').order_by('-id')
    aseguradoras_unicas = list({p.aseguradora.id: p.aseguradora for p in polizas}.values())
    siniestros = Siniestro.objects.filter(poliza__cliente=cliente).select_related('poliza', 'poliza__aseguradora').order_by('-fecha_ocurrencia')
    return render(request, 'seguros/detalle_cliente.html', {'cliente': cliente, 'polizas': polizas, 'aseguradoras_unicas': aseguradoras_unicas, 'siniestros': siniestros})

@login_required
def editar_cliente(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    form = ClienteForm(request.POST or None, instance=cliente)
    if form.is_valid():
        form.save()
        messages.success(request, 'Datos del cliente actualizados.')
        return redirect('detalle_cliente', pk=cliente.pk)
    return render(request, 'seguros/formulario.html', {'form': form, 'titulo': f'Editar Cliente: {cliente.nombre}', 'volver': 'lista_clientes'})

@login_required
def lista_polizas(request):
    q = request.GET.get('q', '').strip()
    estado = request.GET.get('estado', '').strip()
    polizas = Poliza.objects.select_related('cliente', 'aseguradora').order_by('-id')
    if q:
        polizas = polizas.filter(Q(numero_poliza__icontains=q) | Q(cliente__cedula__icontains=q) | Q(cliente__nombre__icontains=q) | Q(cliente__apellido__icontains=q) | Q(aseguradora__nombre__icontains=q))
    if estado:
        polizas = polizas.filter(estado=estado)
    return render(request, 'seguros/lista_polizas.html', {'polizas': polizas, 'q': q, 'estado': estado})

@login_required
def crear_poliza(request):
    form = PolizaForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        poliza = form.save()
        poliza.generar_cuotas()
        messages.success(request, f'Póliza {poliza.numero_poliza} creada con sus cuotas.')
        return redirect('detalle_poliza', pk=poliza.pk)
    return render(request, 'seguros/formulario.html', {'form': form, 'titulo': 'Nueva Póliza', 'volver': 'lista_polizas'})

@login_required
def detalle_poliza(request, pk):
    poliza = get_object_or_404(Poliza.objects.select_related('cliente', 'aseguradora'), pk=pk)
    cuotas = poliza.cuotas.all()
    pagos = poliza.pagos.order_by('-fecha_pago')
    return render(request, 'seguros/detalle_poliza.html', {'poliza': poliza, 'cuotas': cuotas, 'pagos': pagos})

@login_required
def editar_poliza(request, pk):
    poliza = get_object_or_404(Poliza, pk=pk)
    form = PolizaForm(request.POST or None, request.FILES or None, instance=poliza)
    if form.is_valid():
        campos_financieros = {'prima_anual', 'porcentaje_impuesto', 'forma_pago', 'fecha_inicio'}
        cambio_financiero = bool(campos_financieros.intersection(form.changed_data))
        poliza = form.save()
        if cambio_financiero:
            if poliza.pagos.exists():
                messages.warning(request, f'Póliza {poliza.numero_poliza} actualizada, pero las cuotas anteriores se conservaron porque ya existen pagos registrados.')
            else:
                poliza.generar_cuotas(forzar=True)
                messages.success(request, f'Póliza {poliza.numero_poliza} actualizada y cuotas recalculadas.')
        else:
            messages.success(request, f'Póliza {poliza.numero_poliza} actualizada.')
        return redirect('detalle_poliza', pk=poliza.pk)
    return render(request, 'seguros/formulario.html', {'form': form, 'titulo': f'Editar Póliza: {poliza.numero_poliza}', 'volver': 'lista_polizas'})

@login_required
def registrar_pago(request):
    pk = request.GET.get('poliza', '')
    if not pk.isdigit():
        messages.info(request, 'Elija una póliza y use el botón "Registrar Pago".')
        return redirect('lista_polizas')
    poliza = get_object_or_404(Poliza, pk=pk)
    form = PagoForm(request.POST or None, poliza=poliza)
    if form.is_valid():
        form.save()
        messages.success(request, 'Pago registrado correctamente.')
        return redirect('detalle_poliza', pk=poliza.pk)
    return render(request, 'seguros/formulario.html', {'form': form, 'titulo': f'Registrar Pago - Póliza {poliza.numero_poliza}', 'volver': 'lista_polizas'})

@login_required
def lista_siniestros(request):
    siniestros = Siniestro.objects.select_related('poliza', 'poliza__cliente', 'poliza__aseguradora').order_by('-fecha_ocurrencia')
    return render(request, 'seguros/lista_siniestros.html', {'siniestros': siniestros})

@login_required
def crear_siniestro(request):
    form = SiniestroForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        form.save()
        messages.success(request, 'Siniestro reportado correctamente.')
        return redirect('lista_siniestros')
    return render(request, 'seguros/formulario.html', {'form': form, 'titulo': 'Reportar Siniestro', 'volver': 'lista_siniestros'})

@login_required
def editar_siniestro(request, pk):
    siniestro = get_object_or_404(Siniestro, pk=pk)
    form = SiniestroForm(request.POST or None, request.FILES or None, instance=siniestro)
    if form.is_valid():
        form.save()
        messages.success(request, f'Siniestro #{siniestro.id} actualizado.')
        return redirect('lista_siniestros')
    return render(request, 'seguros/formulario.html', {'form': form, 'titulo': f'Editar Siniestro #{siniestro.id}', 'volver': 'lista_siniestros'})

@login_required
def reporte_poliza(request, pk):
    poliza = get_object_or_404(Poliza.objects.select_related('cliente', 'aseguradora'), pk=pk)
    cuotas = poliza.cuotas.all()
    pagos = poliza.pagos.order_by('fecha_pago')
    total_pagado = pagos.aggregate(t=Sum('monto'))['t'] or 0
    saldo_pendiente = poliza.prima_total - total_pagado
    return render(request, 'seguros/reporte_poliza.html', {'poliza': poliza, 'cuotas': cuotas, 'pagos': pagos, 'total_pagado': total_pagado, 'saldo_pendiente': saldo_pendiente})

@login_required
def reporte_cartera(request):
    estado = request.GET.get('estado', '')
    polizas = Poliza.objects.select_related('cliente', 'aseguradora').order_by('aseguradora__nombre', 'numero_poliza')
    if estado:
        polizas = polizas.filter(estado=estado)
    total_primas = polizas.aggregate(t=Sum('prima_anual'))['t'] or 0
    return render(request, 'seguros/reporte_cartera.html', {'polizas': polizas, 'total_primas': total_primas, 'estado_filtro': estado})

@login_required
def reporte_siniestros(request):
    siniestros = Siniestro.objects.select_related('poliza', 'poliza__cliente', 'poliza__aseguradora').order_by('-fecha_ocurrencia')
    total_reclamado = siniestros.aggregate(t=Sum('monto_reclamado'))['t'] or 0
    return render(request, 'seguros/reporte_siniestros.html', {'siniestros': siniestros, 'total_reclamado': total_reclamado})

@login_required
def leer_notificacion(request, notif_id):
    vistas = request.session.get('notificaciones_vistas', [])
    if notif_id not in vistas:
        vistas.append(notif_id)
        request.session['notificaciones_vistas'] = vistas
        request.session.modified = True
    return redirect(request.GET.get('next', '/'))

@login_required
def marcar_notificaciones_leidas(request):
    from .context_processors import notificaciones_y_cumpleanos
    datos = notificaciones_y_cumpleanos(request)
    vistas = set(request.session.get('notificaciones_vistas', []))
    for n in datos.get('notificaciones', []):
        vistas.add(n['id'])
    request.session['notificaciones_vistas'] = list(vistas)
    request.session.modified = True
    return redirect(request.META.get('HTTP_REFERER', 'dashboard'))

@login_required
def ver_cumpleanos(request, cumple_id, cliente_pk):
    vistos = request.session.get('cumples_vistos', [])
    if cumple_id not in vistos:
        vistos.append(cumple_id)
        request.session['cumples_vistos'] = vistos
        request.session.modified = True
    return redirect('detalle_cliente', pk=cliente_pk)

@login_required
def lista_polizas(request):
    q = request.GET.get('q', '').strip()
    estado = request.GET.get('estado', '').strip()
    polizas = Poliza.objects.select_related('cliente', 'aseguradora').order_by('-id')
    if q:
        polizas = polizas.filter(Q(numero_poliza__icontains=q) | Q(cliente__cedula__icontains=q) | Q(cliente__nombre__icontains=q) | Q(cliente__apellido__icontains=q) | Q(aseguradora__nombre__icontains=q))
    if estado:
        polizas = polizas.filter(estado=estado)
    return render(request, 'seguros/lista_polizas.html', {'polizas': polizas, 'q': q, 'estado': estado})

@login_required
def crear_poliza(request):
    form = PolizaForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        poliza = form.save()
        poliza.generar_cuotas()
        messages.success(request, f'Póliza {poliza.numero_poliza} creada con sus cuotas.')
        return redirect('detalle_poliza', pk=poliza.pk)
    return render(request, 'seguros/formulario.html', {'form': form, 'titulo': 'Nueva Póliza', 'volver': 'lista_polizas'})

@login_required
def detalle_poliza(request, pk):
    poliza = get_object_or_404(Poliza.objects.select_related('cliente', 'aseguradora'), pk=pk)
    cuotas = poliza.cuotas.all()
    pagos = poliza.pagos.order_by('-fecha_pago')
    return render(request, 'seguros/detalle_poliza.html', {'poliza': poliza, 'cuotas': cuotas, 'pagos': pagos})

@login_required
def editar_poliza(request, pk):
    poliza = get_object_or_404(Poliza, pk=pk)
    form = PolizaForm(request.POST or None, request.FILES or None, instance=poliza)
    if form.is_valid():
        campos_financieros = {'prima_anual', 'porcentaje_impuesto', 'forma_pago', 'fecha_inicio'}
        cambio_financiero = bool(campos_financieros.intersection(form.changed_data))
        poliza = form.save()
        if cambio_financiero:
            if poliza.pagos.exists():
                messages.warning(request, f'Póliza {poliza.numero_poliza} actualizada, pero las cuotas anteriores se conservaron porque ya existen pagos registrados.')
            else:
                poliza.generar_cuotas(forzar=True)
                messages.success(request, f'Póliza {poliza.numero_poliza} actualizada y cuotas recalculadas.')
        else:
            messages.success(request, f'Póliza {poliza.numero_poliza} actualizada.')
        return redirect('detalle_poliza', pk=poliza.pk)
    return render(request, 'seguros/formulario.html', {'form': form, 'titulo': f'Editar Póliza: {poliza.numero_poliza}', 'volver': 'lista_polizas'})

@login_required
def registrar_pago(request):
    pk = request.GET.get('poliza', '')
    if not pk.isdigit():
        messages.info(request, 'Elija una póliza y use el botón "Registrar Pago".')
        return redirect('lista_polizas')
    poliza = get_object_or_404(Poliza, pk=pk)
    form = PagoForm(request.POST or None, poliza=poliza)
    if form.is_valid():
        form.save()
        messages.success(request, 'Pago registrado correctamente.')
        return redirect('detalle_poliza', pk=poliza.pk)
    return render(request, 'seguros/formulario.html', {'form': form, 'titulo': f'Registrar Pago - Póliza {poliza.numero_poliza}', 'volver': 'lista_polizas'})

@login_required
def lista_siniestros(request):
    siniestros = Siniestro.objects.select_related('poliza', 'poliza__cliente', 'poliza__aseguradora').order_by('-fecha_ocurrencia')
    return render(request, 'seguros/lista_siniestros.html', {'siniestros': siniestros})

@login_required
def crear_siniestro(request):
    form = SiniestroForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        form.save()
        messages.success(request, 'Siniestro reportado correctamente.')
        return redirect('lista_siniestros')
    return render(request, 'seguros/formulario.html', {'form': form, 'titulo': 'Reportar Siniestro', 'volver': 'lista_siniestros'})

@login_required
def editar_siniestro(request, pk):
    siniestro = get_object_or_404(Siniestro, pk=pk)
    form = SiniestroForm(request.POST or None, request.FILES or None, instance=siniestro)
    if form.is_valid():
        form.save()
        messages.success(request, f'Siniestro #{siniestro.id} actualizado.')
        return redirect('lista_siniestros')
    return render(request, 'seguros/formulario.html', {'form': form, 'titulo': f'Editar Siniestro #{siniestro.id}', 'volver': 'lista_siniestros'})

@login_required
def reporte_poliza(request, pk):
    poliza = get_object_or_404(Poliza.objects.select_related('cliente', 'aseguradora'), pk=pk)
    cuotas = poliza.cuotas.all()
    pagos = poliza.pagos.order_by('fecha_pago')
    total_pagado = pagos.aggregate(t=Sum('monto'))['t'] or 0
    saldo_pendiente = poliza.prima_total - total_pagado
    return render(request, 'seguros/reporte_poliza.html', {'poliza': poliza, 'cuotas': cuotas, 'pagos': pagos, 'total_pagado': total_pagado, 'saldo_pendiente': saldo_pendiente})

@login_required
def reporte_cartera(request):
    estado = request.GET.get('estado', '')
    polizas = Poliza.objects.select_related('cliente', 'aseguradora').order_by('aseguradora__nombre', 'numero_poliza')
    if estado:
        polizas = polizas.filter(estado=estado)
    total_primas = polizas.aggregate(t=Sum('prima_anual'))['t'] or 0
    return render(request, 'seguros/reporte_cartera.html', {'polizas': polizas, 'total_primas': total_primas, 'estado_filtro': estado})

@login_required
def reporte_siniestros(request):
    siniestros = Siniestro.objects.select_related('poliza', 'poliza__cliente', 'poliza__aseguradora').order_by('-fecha_ocurrencia')
    total_reclamado = siniestros.aggregate(t=Sum('monto_reclamado'))['t'] or 0
    return render(request, 'seguros/reporte_siniestros.html', {'siniestros': siniestros, 'total_reclamado': total_reclamado})

@login_required
def leer_notificacion(request, notif_id):
    vistas = request.session.get('notificaciones_vistas', [])
    if notif_id not in vistas:
        vistas.append(notif_id)
        request.session['notificaciones_vistas'] = vistas
        request.session.modified = True
    return redirect(request.GET.get('next', '/'))

@login_required
def marcar_notificaciones_leidas(request):
    from .context_processors import notificaciones_y_cumpleanos
    datos = notificaciones_y_cumpleanos(request)
    vistas = set(request.session.get('notificaciones_vistas', []))
    for n in datos.get('notificaciones', []):
        vistas.add(n['id'])
    request.session['notificaciones_vistas'] = list(vistas)
    request.session.modified = True
    return redirect(request.META.get('HTTP_REFERER', 'dashboard'))

@login_required
def ver_cumpleanos(request, cumple_id, cliente_pk):
    vistos = request.session.get('cumples_vistos', [])
    if cumple_id not in vistos:
        vistos.append(cumple_id)
        request.session['cumples_vistos'] = vistos
        request.session.modified = True
    return redirect('detalle_cliente', pk=cliente_pk)


@login_required
def renovar_poliza(request, pk):
    from .models import sumar_meses
    anterior = get_object_or_404(Poliza, pk=pk)
    nueva_inicio = anterior.fecha_vencimiento
    nueva_fin = sumar_meses(nueva_inicio, 12)
    datos_iniciales = {
        'numero_poliza': f"{anterior.numero_poliza}-R",
        'cliente': anterior.cliente,
        'aseguradora': anterior.aseguradora,
        'ramo': anterior.ramo,
        'forma_pago': anterior.forma_pago,
        'fecha_inicio': nueva_inicio,
        'fecha_vencimiento': nueva_fin,
        'prima_anual': anterior.prima_anual,
        'porcentaje_impuesto': anterior.porcentaje_impuesto,
        'estado': 'ACTIVA',
    }
    form = PolizaForm(request.POST or None, request.FILES or None, initial=datos_iniciales)
    if form.is_valid():
        nueva = form.save()
        nueva.generar_cuotas()
        if anterior.estado == 'ACTIVA':
            anterior.estado = 'VENCIDA'
            anterior.save(update_fields=['estado'])
        messages.success(request, f'Póliza renovada como {nueva.numero_poliza} con sus nuevas cuotas.')
        return redirect('detalle_poliza', pk=nueva.pk)
    return render(request, 'seguros/formulario.html', {
        'form': form,
        'titulo': f'Renovar Póliza {anterior.numero_poliza}',
        'volver': 'lista_polizas',
    })

@login_required
def recibo_pago(request, pk):
    pago = get_object_or_404(Pago.objects.select_related('poliza', 'poliza__cliente', 'poliza__aseguradora', 'cuota'), pk=pk)
    cadena = f"{pago.id}|{pago.poliza.numero_poliza}|{pago.monto}|{pago.fecha_pago}|{settings.SECRET_KEY}"
    codigo_verificacion = hashlib.sha256(cadena.encode('utf-8')).hexdigest()[:16].upper()
    return render(request, 'seguros/recibo_pago.html', {
        'pago': pago,
        'codigo_verificacion': codigo_verificacion,
    })


@login_required
def lista_personal(request):
    if not request.user.is_superuser:
        messages.error(request, 'Acceso restringido solo a administradores.')
        return redirect('dashboard')
    from django.contrib.auth.models import User
    usuarios = User.objects.all().order_by('-is_superuser', 'username')
    return render(request, 'seguros/lista_personal.html', {'usuarios': usuarios})

@login_required
def crear_personal(request):
    if not request.user.is_superuser:
        messages.error(request, 'Acceso restringido solo a administradores.')
        return redirect('dashboard')
    from django.contrib.auth.models import Group, Permission
    form = RegistroPersonalForm(request.POST or None)
    if form.is_valid():
        user = form.save(commit=False)
        user.set_password(form.cleaned_data['password'])
        rol = form.cleaned_data['rol']
        user.is_superuser = (rol == 'ADMIN')
        user.is_staff = (rol == 'ADMIN')
        user.save()
        if rol == 'SOLO_VISTA':
            grupo, _ = Group.objects.get_or_create(name='Solo Vista')
            perms = Permission.objects.filter(content_type__app_label='seguros', codename__startswith='view_')
            grupo.permissions.set(perms)
            user.groups.add(grupo)
        messages.success(request, f'Usuario {user.username} registrado correctamente.')
        return redirect('lista_personal')
    return render(request, 'seguros/formulario.html', {'form': form, 'titulo': 'Registrar Personal', 'volver': 'lista_personal'})

@login_required
def toggle_personal(request, pk):
    if not request.user.is_superuser:
        return redirect('dashboard')
    from django.contrib.auth.models import User
    u = get_object_or_404(User, pk=pk)
    if u != request.user:
        u.is_active = not u.is_active
        u.save(update_fields=['is_active'])
        estado_txt = 'activado' if u.is_active else 'desactivado'
        messages.info(request, f'Usuario {u.username} {estado_txt}.')
    return redirect('lista_personal')


@login_required
def resetear_clave_personal(request, pk):
    if not request.user.is_superuser:
        messages.error(request, 'Acceso restringido solo a administradores.')
        return redirect('dashboard')
    from django.contrib.auth.models import User
    u = get_object_or_404(User, pk=pk)
    form = ResetClaveAdminForm(request.POST or None)
    if form.is_valid():
        u.set_password(form.cleaned_data['nueva_clave'])
        u.save(update_fields=['password'])
        messages.success(request, f'Contraseña actualizada correctamente para {u.username}.')
        return redirect('lista_personal')
    return render(request, 'seguros/formulario.html', {
        'form': form,
        'titulo': f'Asignar nueva clave a: {u.username}',
        'volver': 'lista_personal',
    })


@login_required
def editar_personal(request, pk):
    if not request.user.is_superuser:
        messages.error(request, 'Acceso restringido solo a administradores.')
        return redirect('dashboard')
    from django.contrib.auth.models import User, Group, Permission
    u = get_object_or_404(User, pk=pk)

    if u.is_superuser:
        rol_actual = 'ADMIN'
    elif u.groups.filter(name='Solo Vista').exists():
        rol_actual = 'SOLO_VISTA'
    else:
        rol_actual = 'OPERADOR'

    form = EditarPersonalForm(request.POST or None, instance=u, initial={'rol': rol_actual})
    if u.is_superuser and request.user.pk != 1:
        form.fields['rol'].disabled = True
    if form.is_valid():
        user = form.save(commit=False)
        rol = form.cleaned_data['rol']
        user.is_superuser = (rol == 'ADMIN')
        user.is_staff = (rol == 'ADMIN')
        user.save()

        grupo, _ = Group.objects.get_or_create(name='Solo Vista')
        if rol == 'SOLO_VISTA':
            perms = Permission.objects.filter(content_type__app_label='seguros', codename__startswith='view_')
            grupo.permissions.set(perms)
            user.groups.add(grupo)
        else:
            user.groups.remove(grupo)

        messages.success(request, f'Datos y permisos actualizados para {user.username}.')
        return redirect('lista_personal')

    return render(request, 'seguros/formulario.html', {
        'form': form,
        'titulo': f'Editar Personal: {u.username}',
        'volver': 'lista_personal',
    })
