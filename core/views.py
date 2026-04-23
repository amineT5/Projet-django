import json
from datetime import datetime
from decimal import Decimal

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.db.models import Sum, Count, Avg, Q
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import Department, Employee, FichePaie


def login_view(request):
    """Login view with glassmorphism style"""
    error = ''
    
    if request.method == 'POST':
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            error = "Identifiants incorrects. Veuillez réessayer."
    
    return render(request, 'core/login.html', {'error': error})


def logout_view(request):
    """Logout view"""
    logout(request)
    return redirect('login')


@login_required
def dashboard(request):
    """Main dashboard view"""
    employees = Employee.objects.select_related('department').all()
    departments = Department.objects.all()
    
    # Handle delete
    if request.GET.get('delete'):
        emp_id = request.GET.get('delete')
        if emp_id.isdigit():
            Employee.objects.filter(id=int(emp_id)).delete()
        return redirect('dashboard')
    
    # Stats
    total_emp = employees.count()
    total_depts = departments.count()
    total_payroll = employees.aggregate(Sum('salary'))['salary__sum'] or 0
    avg_salary = employees.aggregate(Avg('salary'))['salary__avg'] or 0
    
    # Fiches data for chart
    fiches_data = (
        Employee.objects
        .annotate(total_fiches=Count('fiches_paie'))
        .values('first_name', 'last_name', 'total_fiches')
        .order_by('-total_fiches')[:10]
    )
    
    # Department salary data
    dept_salary_data = (
        Department.objects
        .annotate(total_salary=Sum('employees__salary'))
        .values('name', 'total_salary')
    )
    
    context = {
        'employees': employees,
        'departments': departments,
        'total_emp': total_emp,
        'total_depts': total_depts,
        'total_payroll': float(total_payroll),
        'avg_salary': round(float(avg_salary), 0),
        'fiches_data': list(fiches_data),
        'dept_salary_data': list(dept_salary_data),
        'fiches_names': json.dumps([f"{e['first_name']} {e['last_name']}" for e in fiches_data]),
        'fiches_counts': json.dumps([e['total_fiches'] for e in fiches_data]),
    }
    
    return render(request, 'core/dashboard.html', context)


@login_required
def fiche_paie(request):
    """Fiche de paie generation view"""
    employees = Employee.objects.select_related('department').all()
    selected = None
    mois = datetime.now().strftime('%Y-%m')
    transport = 50
    prime = 0
    
    # Get employee if specified
    emp_id = request.GET.get('emp_id') or request.POST.get('emp_id')
    if emp_id:
        selected = get_object_or_404(Employee.objects.select_related('department'), id=int(emp_id))
    
    if request.POST.get('mois'):
        mois = request.POST.get('mois')
    
    if request.POST.get('transport'):
        transport = float(request.POST.get('transport', 50))
    
    if request.POST.get('prime'):
        prime = float(request.POST.get('prime', 0))
    
    # Calculations
    brut = float(selected.salary) if selected else 0
    cnss = round(brut * 0.0918, 3)
    irpp = round(max(0, (brut - cnss - 125) * 0.25), 3)
    deductions = cnss + irpp
    net = brut - deductions + transport + prime
    
    context = {
        'employees': employees,
        'selected': selected,
        'mois': mois,
        'transport': transport,
        'prime': prime,
        'brut': brut,
        'cnss': cnss,
        'irpp': irpp,
        'deductions': deductions,
        'net': net,
    }
    
    return render(request, 'core/fiche_paie.html', context)


@login_required
@csrf_exempt
def employee_add(request):
    """AJAX endpoint to add employee"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Method not allowed'}, status=405)
    
    try:
        data = request.POST
        employee = Employee.objects.create(
            first_name=data.get('first_name', '').strip(),
            last_name=data.get('last_name', '').strip(),
            email=data.get('email', '').strip(),
            department_id=int(data.get('department_id', 0)),
            salary=Decimal(data.get('salary', 0))
        )
        
        return JsonResponse({
            'success': True,
            'employee': {
                'id': employee.id,
                'first_name': employee.first_name,
                'last_name': employee.last_name,
                'email': employee.email,
                'department_name': employee.department.name if employee.department else 'N/A',
                'salary': float(employee.salary)
            }
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
def employee_detail(request, emp_id):
    """Get employee details for edit"""
    employee = get_object_or_404(Employee.objects.select_related('department'), id=emp_id)
    
    return JsonResponse({
        'id': employee.id,
        'first_name': employee.first_name,
        'last_name': employee.last_name,
        'email': employee.email,
        'department_id': employee.department_id,
        'department_name': employee.department.name if employee.department else None,
        'salary': float(employee.salary)
    })


@login_required
@csrf_exempt
def employee_update(request, emp_id):
    """AJAX endpoint to update employee"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Method not allowed'}, status=405)
    
    try:
        employee = get_object_or_404(Employee, id=emp_id)
        data = request.POST
        
        employee.first_name = data.get('first_name', '').strip()
        employee.last_name = data.get('last_name', '').strip()
        employee.email = data.get('email', '').strip()
        employee.department_id = int(data.get('department_id', 0))
        employee.salary = Decimal(data.get('salary', 0))
        employee.save()
        
        return JsonResponse({
            'success': True,
            'employee': {
                'id': employee.id,
                'first_name': employee.first_name,
                'last_name': employee.last_name,
                'email': employee.email,
                'department_name': employee.department.name if employee.department else 'N/A',
                'salary': float(employee.salary)
            }
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
def employee_delete(request, emp_id):
    """Delete employee"""
    employee = get_object_or_404(Employee, id=emp_id)
    employee.delete()
    return redirect('dashboard')


@login_required
@csrf_exempt
def save_fiche_paie(request):
    """Save fiche de paie to database"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Method not allowed'}, status=405)
    
    try:
        data = request.POST
        employee = get_object_or_404(Employee, id=int(data.get('emp_id', 0)))
        
        # Clean and convert decimal values
        brut_str = data.get('brut', '0').replace(',', '.').replace(' ', '')
        deductions_str = data.get('deductions', '0').replace(',', '.').replace(' ', '')
        net_str = data.get('net', '0').replace(',', '.').replace(' ', '')
        
        # Convert to Decimal
        from decimal import Decimal, InvalidOperation
        
        try:
            brut = Decimal(brut_str)
        except InvalidOperation:
            brut = Decimal('0')
            
        try:
            deductions = Decimal(deductions_str)
        except InvalidOperation:
            deductions = Decimal('0')
            
        try:
            net = Decimal(net_str)
        except InvalidOperation:
            net = Decimal('0')
        
        fiche = FichePaie.objects.create(
            employee=employee,
            mois=data.get('mois', ''),
            salaire_brut=brut,
            deductions=deductions,
            salaire_net=net
        )
        
        return JsonResponse({'success': True, 'fiche_id': fiche.id})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})
    
@login_required
def get_fiches(request):
    """API endpoint to get all fiches de paie"""
    try:
        fiches = FichePaie.objects.select_related('employee').all().order_by('-date_generation')[:20]
        
        data = []
        for f in fiches:
            data.append({
                'id': f.id,
                'employee_name': f"{f.employee.first_name} {f.employee.last_name}",
                'employee_initial': f.employee.first_name[0].upper() if f.employee.first_name else '?',
                'mois': f.mois,
                'salaire_brut': float(f.salaire_brut),
                'deductions': float(f.deductions),
                'salaire_net': float(f.salaire_net),
            })
        
        return JsonResponse({'success': True, 'fiches': data})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})