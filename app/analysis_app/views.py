import logging
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods
from .forms import CompanyForm
from .models import Analysis
from .services import PipelineError, run

logger = logging.getLogger(__name__)


@require_http_methods(['GET', 'POST'])
def index(request):
    form = CompanyForm(request.POST if request.method == 'POST' else None)
    error = ''
    if request.method == 'POST' and form.is_valid():
        company = form.cleaned_data['company']
        print(f'[회사명 입력] {company}')
        try:
            result = run(company, form.cleaned_data['summarize'])
            analysis = Analysis.objects.create(query=company, **result)
            return redirect('detail', pk=analysis.pk)
        except PipelineError as exc:
            error = str(exc)
        except Exception:
            logger.exception('분석 처리 실패')
            error = '처리 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요.'
    return render(request, 'analysis_app/index.html', {'form': form, 'error': error, 'history': Analysis.objects.all()[:8]})


@require_GET
def detail(request, pk):
    return render(request, 'analysis_app/detail.html', {'result': get_object_or_404(Analysis, pk=pk)})
