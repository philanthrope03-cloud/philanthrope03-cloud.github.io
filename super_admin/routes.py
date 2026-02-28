from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required


@login_required
def dashboard(request):
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'ADMIN':
        return redirect('dashboard')

    return render(request, 'accounts/dashboard.html', {'role': 'Super Admin'})
