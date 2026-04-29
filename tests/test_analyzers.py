from datetime import datetime, timezone

import pytest

from analyzers import (
    analyze_status_codes,
    analyze_top_ips,
    analyze_top_urls,
    analyze_hourly_distribution,
    analyze_errors,
    analyze_summary
)


def create_log_entry(**kwargs):
    """创建测试用的日志条目"""
    default_entry = {
        'ip': '192.168.1.1',
        'time': datetime(2026, 4, 29, 10, 30, 0, tzinfo=timezone.utc),
        'hour': datetime(2026, 4, 29, 10, 0, 0, tzinfo=timezone.utc),
        'method': 'GET',
        'url': '/',
        'status': 200,
        'size': 100,
        'referer': '-',
        'ua': 'Chrome',
    }
    default_entry.update(kwargs)
    return default_entry


class TestAnalyzeStatusCodes:
    """测试状态码分析"""
    
    def test_basic_status_count(self):
        entries = [
            create_log_entry(status=200),
            create_log_entry(status=200),
            create_log_entry(status=404),
            create_log_entry(status=500),
            create_log_entry(status=304),
        ]
        
        result = analyze_status_codes(entries)
        
        assert result['total_requests'] == 5
        assert result['summary']['2xx']['count'] == 2
        assert result['summary']['4xx']['count'] == 1
        assert result['summary']['5xx']['count'] == 1
        assert result['summary']['3xx']['count'] == 1
    
    def test_percentage_calculation(self):
        entries = [
            create_log_entry(status=200),
            create_log_entry(status=200),
            create_log_entry(status=404),
        ]
        
        result = analyze_status_codes(entries)
        
        assert result['summary']['2xx']['percentage'] == pytest.approx(66.67, 0.01)
        assert result['summary']['4xx']['percentage'] == pytest.approx(33.33, 0.01)
    
    def test_empty_entries(self):
        result = analyze_status_codes([])
        
        assert result['total_requests'] == 0
        for category in result['summary']:
            assert result['summary'][category]['count'] == 0
            assert result['summary'][category]['percentage'] == 0


class TestAnalyzeTopIps:
    """测试 TOP IP 分析"""
    
    def test_top_ips_counting(self):
        entries = [
            create_log_entry(ip='10.0.0.1'),
            create_log_entry(ip='10.0.0.1'),
            create_log_entry(ip='10.0.0.2'),
            create_log_entry(ip='10.0.0.1'),
            create_log_entry(ip='10.0.0.3'),
        ]
        
        result = analyze_top_ips(entries, top_n=10)
        
        assert result['total_requests'] == 5
        assert result['top_ips'][0]['ip'] == '10.0.0.1'
        assert result['top_ips'][0]['count'] == 3
    
    def test_top_n_limit(self):
        entries = [
            create_log_entry(ip=f'10.0.0.{i}')
            for i in range(20)
        ]
        
        result = analyze_top_ips(entries, top_n=5)
        
        assert len(result['top_ips']) == 5


class TestAnalyzeTopUrls:
    """测试 TOP URL 分析"""
    
    def test_top_urls_counting(self):
        entries = [
            create_log_entry(url='/api/users'),
            create_log_entry(url='/api/users'),
            create_log_entry(url='/api/posts'),
            create_log_entry(url='/api/users'),
            create_log_entry(url='/'),
        ]
        
        result = analyze_top_urls(entries, top_n=10)
        
        assert result['total_requests'] == 5
        assert result['top_urls'][0]['url'] == '/api/users'
        assert result['top_urls'][0]['count'] == 3
    
    def test_strip_query_enabled(self):
        entries = [
            create_log_entry(url='/api/users?id=1'),
            create_log_entry(url='/api/users?id=2'),
            create_log_entry(url='/api/posts?id=1'),
        ]
        
        result = analyze_top_urls(entries, top_n=10, strip_query=True)
        
        assert result['strip_query'] == True
        assert result['top_urls'][0]['url'] == '/api/users'
        assert result['top_urls'][0]['count'] == 2
    
    def test_strip_query_disabled(self):
        entries = [
            create_log_entry(url='/api/users?id=1'),
            create_log_entry(url='/api/users?id=2'),
        ]
        
        result = analyze_top_urls(entries, top_n=10, strip_query=False)
        
        assert result['strip_query'] == False
        assert len(result['top_urls']) == 2


class TestAnalyzeHourlyDistribution:
    """测试按小时分布分析"""
    
    def test_hourly_distribution(self):
        entries = [
            create_log_entry(
                time=datetime(2026, 4, 29, 8, 30, 0, tzinfo=timezone.utc),
                hour=datetime(2026, 4, 29, 8, 0, 0, tzinfo=timezone.utc)
            ),
            create_log_entry(
                time=datetime(2026, 4, 29, 8, 45, 0, tzinfo=timezone.utc),
                hour=datetime(2026, 4, 29, 8, 0, 0, tzinfo=timezone.utc)
            ),
            create_log_entry(
                time=datetime(2026, 4, 29, 10, 15, 0, tzinfo=timezone.utc),
                hour=datetime(2026, 4, 29, 10, 0, 0, tzinfo=timezone.utc)
            ),
        ]
        
        result = analyze_hourly_distribution(entries)
        
        assert result['total_requests'] == 3
        assert len(result['hourly_distribution']) == 2
        
        hours = {h['hour']: h['count'] for h in result['hourly_distribution']}
        assert hours['2026-04-29 08:00'] == 2
        assert hours['2026-04-29 10:00'] == 1


class TestAnalyzeErrors:
    """测试错误分析"""
    
    def test_error_classification(self):
        entries = [
            create_log_entry(status=200),
            create_log_entry(status=404),
            create_log_entry(status=403),
            create_log_entry(status=500),
            create_log_entry(status=502),
        ]
        
        result = analyze_errors(entries)
        
        assert result['4xx_errors']['count'] == 2
        assert result['5xx_errors']['count'] == 2
        assert result['show_all'] == False
    
    def test_error_aggregation(self):
        entries = [
            create_log_entry(status=404, url='/not-found-1'),
            create_log_entry(status=404, url='/not-found-1'),
            create_log_entry(status=404, url='/not-found-2'),
            create_log_entry(status=500, url='/api/error'),
            create_log_entry(status=500, url='/api/error'),
        ]
        
        result = analyze_errors(entries, top_n=10)
        
        assert len(result['4xx_errors']['top_errors']) == 2
        assert len(result['5xx_errors']['top_errors']) == 1
        
        top_4xx = result['4xx_errors']['top_errors'][0]
        assert top_4xx['status'] == 404
        assert top_4xx['url'] == '/not-found-1'
        assert top_4xx['count'] == 2
    
    def test_show_all_details(self):
        entries = [
            create_log_entry(status=404, url='/not-found'),
            create_log_entry(status=500, url='/api/error'),
        ]
        
        result = analyze_errors(entries, show_all=True)
        
        assert result['show_all'] == True
        assert len(result['4xx_errors']['details']) == 1
        assert len(result['5xx_errors']['details']) == 1
    
    def test_hide_details_by_default(self):
        entries = [
            create_log_entry(status=404, url='/not-found'),
        ]
        
        result = analyze_errors(entries, show_all=False)
        
        assert len(result['4xx_errors']['details']) == 0


class TestAnalyzeSummary:
    """测试摘要分析"""
    
    def test_basic_summary(self):
        entries = [
            create_log_entry(
                ip='10.0.0.1',
                status=200,
                time=datetime(2026, 4, 29, 8, 0, 0, tzinfo=timezone.utc),
                hour=datetime(2026, 4, 29, 8, 0, 0, tzinfo=timezone.utc)
            ),
            create_log_entry(
                ip='10.0.0.2',
                status=404,
                time=datetime(2026, 4, 29, 9, 0, 0, tzinfo=timezone.utc),
                hour=datetime(2026, 4, 29, 9, 0, 0, tzinfo=timezone.utc)
            ),
            create_log_entry(
                ip='10.0.0.1',
                status=500,
                time=datetime(2026, 4, 29, 10, 0, 0, tzinfo=timezone.utc),
                hour=datetime(2026, 4, 29, 10, 0, 0, tzinfo=timezone.utc)
            ),
        ]
        
        result = analyze_summary(entries)
        
        assert result['total_requests'] == 3
        assert result['unique_ips'] == 2
        assert result['hours_covered'] == 3
        
        assert result['error_rates']['4xx']['count'] == 1
        assert result['error_rates']['5xx']['count'] == 1
        assert result['error_rates']['total']['count'] == 2
        
        assert result['status_summary']['2xx']['count'] == 1
        assert result['status_summary']['4xx']['count'] == 1
        assert result['status_summary']['5xx']['count'] == 1
    
    def test_time_range(self):
        entries = [
            create_log_entry(
                time=datetime(2026, 4, 29, 8, 0, 0, tzinfo=timezone.utc),
                hour=datetime(2026, 4, 29, 8, 0, 0, tzinfo=timezone.utc)
            ),
            create_log_entry(
                time=datetime(2026, 4, 29, 12, 0, 0, tzinfo=timezone.utc),
                hour=datetime(2026, 4, 29, 12, 0, 0, tzinfo=timezone.utc)
            ),
        ]
        
        result = analyze_summary(entries)
        
        assert result['time_range'] is not None
        assert result['time_range']['duration_hours'] == 4.0
    
    def test_empty_entries(self):
        result = analyze_summary([])
        
        assert result['total_requests'] == 0
        assert result['unique_ips'] == 0
        assert result['hours_covered'] == 0
        assert result['time_range'] is None
