"""
URL configuration for reversibility API.
"""
from django.urls import path
from app.api import views

app_name = 'reversibility_api'

urlpatterns = [
    # Main calculation endpoints
    path('reversibility/calculate', views.ReversibilityCalculateView.as_view(), name='calculate'),
    path('reversibility/calculate-async', views.ReversibilityCalculateAsyncView.as_view(), name='calculate-async'),
    path('reversibility/tasks/<int:task_id>', views.ReversibilityTaskDetailView.as_view(), name='task-detail'),
    
    # Calculation history
    path('reversibility/calculations/<int:calculation_id>', views.ReversibilityCalculationDetailView.as_view(), name='calculation-detail'),
    path('reversibility/calculations', views.ReversibilityCalculationListView.as_view(), name='calculation-list'),
    
    # Parameters
    path('reversibility/parameters', views.ReversibilityParameterListView.as_view(), name='parameter-list'),
]
