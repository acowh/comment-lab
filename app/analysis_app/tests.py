from unittest.mock import patch
from django.test import TestCase
from django.urls import reverse
from .models import Analysis
from .services import PipelineError, clean, run, crawl
from .crawler import CompanyNotFoundError


class PipelineTests(TestCase):
    @patch('analysis_app.services.crawler.get_driver')
    @patch('analysis_app.services.crawler.open_main')
    @patch('analysis_app.services.crawler.search_company', side_effect=CompanyNotFoundError('검색 결과가 없습니다.'))
    def test_missing_company_preserves_message_and_closes_browser(self, search, open_main, get_driver):
        with self.assertRaisesMessage(PipelineError, '검색 결과가 없습니다.'):
            crawl('없는회사')
        get_driver.return_value.quit.assert_called_once()

    @patch('analysis_app.services.crawler.get_driver')
    @patch('analysis_app.services.crawler.open_main')
    @patch('analysis_app.services.crawler.search_company')
    @patch('analysis_app.services.crawler.get_stock_code', return_value='A999999')
    @patch('selenium.webdriver.support.ui.WebDriverWait.until', return_value='합성전자')
    @patch('analysis_app.services.crawler.open_community')
    @patch('analysis_app.services.crawler.collect_comments', return_value=[])
    def test_no_comments_has_specific_message(self, collect, community, wait, code, search, open_main, get_driver):
        with self.assertRaisesMessage(PipelineError, '커뮤니티 댓글을 찾지 못했습니다'):
            crawl('합성')
        get_driver.return_value.quit.assert_called_once()

    def test_clean_boundaries_and_original_mapping(self):
        rows, removed, stats = clean([None, 'ㅋㅋㅋ', '가' * 4, '가' * 5, '나' * 76, '다' * 77, '  실적이   좋아요!!!ㅋㅋ '])
        self.assertEqual([r['index'] for r in rows], [3, 4, 6])
        self.assertEqual(rows[-1]['cleaned'], '실적이 좋아요')
        self.assertEqual(len(removed), 4)
        self.assertIn('iqr', stats)

    @patch('analysis_app.views.run')
    def test_blank_input_never_crawls(self, mock_run):
        response = self.client.post('/', {'company': '   '})
        self.assertEqual(response.status_code, 200)
        mock_run.assert_not_called()
        self.assertFalse(Analysis.objects.exists())

    @patch('analysis_app.services.crawl', return_value=('합성전자', 'A999999', ['실적이 좋아요', '정말 나쁜 댓글', '앞으로 기대돼요']))
    @patch('analysis_app.services.ask', side_effect=[[1], ['실적이 좋은 모습을 보인다', '앞으로가 기대된다'], '기대 의견이 있습니다.'])
    def test_full_request_saves_all_stages(self, mock_ask, mock_crawl):
        response = self.client.post('/', {'company': '합성', 'summarize': 'on'})
        result = Analysis.objects.get()
        self.assertRedirects(response, reverse('detail', args=[result.pk]))
        self.assertEqual(result.company, '합성전자')
        self.assertEqual(len(result.original), 3)
        self.assertEqual(len(result.cleaned), 2)
        self.assertEqual(result.records[1]['index'], 2)
        self.assertEqual(result.removed[0]['reason'], 'AI 부적절 댓글 판정')
        self.assertEqual(len(result.augmented), 2)
        self.assertContains(self.client.get(response.url), 'AI 생성 · 증강 댓글')

    @patch('analysis_app.views.run', side_effect=PipelineError('회사를 찾지 못했습니다.'))
    def test_failure_does_not_save(self, mock_run):
        response = self.client.post('/', {'company': '없는회사'})
        self.assertContains(response, '회사를 찾지 못했습니다.')
        self.assertFalse(Analysis.objects.exists())

    @patch('analysis_app.services.crawl', return_value=('테스트', 'A000000', ['실적이 좋아요']))
    @patch('analysis_app.services.ask', side_effect=[[], []])
    def test_invalid_augmentation_is_rejected(self, mock_ask, mock_crawl):
        with self.assertRaises(PipelineError):
            run('테스트', summarize=False)

    @patch('analysis_app.services.crawl', return_value=('테스트', 'A000000', ['ㅋㅋㅋ', '짧다']))
    @patch('analysis_app.services.ask')
    def test_all_removed_skips_ai_without_summary(self, mock_ask, mock_crawl):
        result = run('테스트', summarize=False)
        self.assertEqual(result['records'], [])
        self.assertEqual(len(result['original']), 2)
        mock_ask.assert_not_called()

    def test_home_and_missing_result(self):
        self.assertContains(self.client.get('/'), '댓글 분석하기')
        self.assertEqual(self.client.get('/results/999/').status_code, 404)

    @patch('analysis_app.services.crawl', return_value=('테스트', 'A000000', ['실적이 좋아요']))
    @patch('analysis_app.services.ask', side_effect=[[True]])
    def test_boolean_filter_index_is_rejected(self, mock_ask, mock_crawl):
        with self.assertRaises(PipelineError):
            run('테스트', summarize=False)

    @patch('analysis_app.services.crawl', return_value=('테스트', 'A000000', ['실적이 좋아요']))
    @patch('analysis_app.services.ask', side_effect=[[], ['실적이 좋은 모습을 보인다'], PipelineError('요약 실패')])
    def test_optional_summary_failure_preserves_results(self, mock_ask, mock_crawl):
        result = run('테스트', summarize=True)
        self.assertEqual(len(result['records']), 1)
        self.assertEqual(result['summary'], '')
        self.assertIn('요약 생성에 실패', result['warning'])
