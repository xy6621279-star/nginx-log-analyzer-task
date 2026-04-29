import gzip
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pytest

from ngxlog_parser import NginxLogParser


class TestNginxLogParser:
    """测试 Nginx 日志解析器"""
    
    def setup_method(self):
        self.parser = NginxLogParser(errors_to_stderr=False)
    
    def test_parse_valid_combined_log(self):
        """测试解析有效的 combined 格式日志"""
        line = '192.168.1.100 - - [29/Apr/2026:10:30:25 +0800] "GET /api/users HTTP/1.1" 200 1234 "http://example.com" "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"'
        
        result = self.parser.parse_line(line)
        
        assert result is not None
        assert result['ip'] == '192.168.1.100'
        assert result['method'] == 'GET'
        assert result['url'] == '/api/users'
        assert result['protocol'] == 'HTTP/1.1'
        assert result['status'] == 200
        assert result['size'] == 1234
        assert result['referer'] == 'http://example.com'
        assert result['ua'] == 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
    
    def test_parse_ua_with_special_chars(self):
        """测试解析包含特殊字符的 UA"""
        line = '10.0.0.1 - - [29/Apr/2026:10:30:25 +0800] "GET / HTTP/1.1" 200 100 "-" "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0"'
        
        result = self.parser.parse_line(line)
        
        assert result is not None
        assert result['ua'] == 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0'
        assert result['referer'] == '-'
    
    def test_parse_referer_with_query(self):
        """测试解析包含 query string 的 referer"""
        line = '192.168.1.1 - - [29/Apr/2026:10:30:25 +0800] "GET /page HTTP/1.1" 200 500 "http://example.com/search?q=test&page=1" "Chrome"'
        
        result = self.parser.parse_line(line)
        
        assert result is not None
        assert result['referer'] == 'http://example.com/search?q=test&page=1'
    
    def test_parse_empty_line(self):
        """测试解析空行"""
        result = self.parser.parse_line('')
        assert result is None
        
        result = self.parser.parse_line('   ')
        assert result is None
    
    def test_parse_invalid_line(self):
        """测试解析格式不正确的行"""
        invalid_lines = [
            'invalid log line',
            '192.168.1.1 - - [invalid time] "GET / HTTP/1.1" 200 100 "-" "Chrome"',
            '192.168.1.1 - - [29/Apr/2026:10:30:25 +0800] "invalid request" 200 100',
        ]
        
        for line in invalid_lines:
            result = self.parser.parse_line(line)
            assert result is None or self.parser.error_count > 0
    
    def test_parse_post_request(self):
        """测试解析 POST 请求"""
        line = '192.168.1.1 - - [29/Apr/2026:10:30:25 +0800] "POST /api/login HTTP/2.0" 200 256 "http://example.com/login" "Chrome"'
        
        result = self.parser.parse_line(line)
        
        assert result is not None
        assert result['method'] == 'POST'
        assert result['url'] == '/api/login'
        assert result['protocol'] == 'HTTP/2.0'
    
    def test_parse_url_with_query_string(self):
        """测试解析带 query string 的 URL"""
        line = '192.168.1.1 - - [29/Apr/2026:10:30:25 +0800] "GET /api/users?id=1&page=2 HTTP/1.1" 200 100 "-" "Chrome"'
        
        result = self.parser.parse_line(line)
        
        assert result is not None
        assert result['url'] == '/api/users?id=1&page=2'
    
    def test_parse_dash_size(self):
        """测试解析 body_bytes_sent 为 '-' 的情况"""
        line = '192.168.1.1 - - [29/Apr/2026:10:30:25 +0800] "GET / HTTP/1.1" 304 - "-" "Chrome"'
        
        result = self.parser.parse_line(line)
        
        assert result is not None
        assert result['size'] == 0
        assert result['status'] == 304
    
    def test_parse_time(self):
        """测试时间解析"""
        line = '192.168.1.1 - - [29/Apr/2026:10:30:25 +0800] "GET / HTTP/1.1" 200 100 "-" "Chrome"'
        
        result = self.parser.parse_line(line)
        
        assert result is not None
        assert result['time'].year == 2026
        assert result['time'].month == 4
        assert result['time'].day == 29
        assert result['time'].hour == 10
        assert result['time'].minute == 30
        assert result['time'].second == 25
        
        assert result['hour'].hour == 10
        assert result['hour'].minute == 0
        assert result['hour'].second == 0
    
    def test_parse_input_time(self):
        """测试解析用户输入的时间字符串"""
        test_cases = [
            ('2026-04-29', 2026, 4, 29),
            ('2026-04-29 10:30', 2026, 4, 29),
            ('2026-04-29 10:30:25', 2026, 4, 29),
        ]
        
        for time_str, expected_year, expected_month, expected_day in test_cases:
            dt = NginxLogParser.parse_input_time(time_str)
            assert dt is not None
            assert dt.year == expected_year
            assert dt.month == expected_month
            assert dt.day == expected_day
    
    def test_parse_input_time_invalid(self):
        """测试解析无效的时间字符串"""
        invalid_times = [
            'invalid',
            '2026/04/29',
            '04-29-2026',
        ]
        
        for time_str in invalid_times:
            dt = NginxLogParser.parse_input_time(time_str)
            assert dt is None


class TestParserFileOperations:
    """测试解析器的文件操作"""
    
    def setup_method(self):
        self.parser = NginxLogParser(errors_to_stderr=False)
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
    
    def test_parse_empty_file(self):
        """测试解析空文件"""
        empty_file = self.temp_path / 'empty.log'
        empty_file.write_text('')
        
        results = list(self.parser.parse_file(empty_file))
        assert len(results) == 0
    
    def test_parse_file_with_valid_lines(self):
        """测试解析包含有效日志行的文件"""
        log_file = self.temp_path / 'access.log'
        log_file.write_text('''192.168.1.1 - - [29/Apr/2026:10:30:25 +0800] "GET / HTTP/1.1" 200 100 "-" "Chrome"
192.168.1.2 - - [29/Apr/2026:10:31:25 +0800] "GET /api HTTP/1.1" 200 200 "-" "Firefox"
''')
        
        results = list(self.parser.parse_file(log_file))
        assert len(results) == 2
        assert results[0]['ip'] == '192.168.1.1'
        assert results[1]['ip'] == '192.168.1.2'
    
    def test_parse_file_with_mixed_lines(self):
        """测试解析包含有效和无效行的文件"""
        log_file = self.temp_path / 'mixed.log'
        log_file.write_text('''192.168.1.1 - - [29/Apr/2026:10:30:25 +0800] "GET / HTTP/1.1" 200 100 "-" "Chrome"
invalid line
192.168.1.2 - - [29/Apr/2026:10:31:25 +0800] "GET /api HTTP/1.1" 200 200 "-" "Firefox"
''')
        
        results = list(self.parser.parse_file(log_file))
        assert len(results) == 2
    
    def test_parse_gzip_file(self):
        """测试解析 gzip 压缩的日志文件"""
        gz_file = self.temp_path / 'access.log.gz'
        
        content = '''192.168.1.1 - - [29/Apr/2026:10:30:25 +0800] "GET / HTTP/1.1" 200 100 "-" "Chrome"
192.168.1.2 - - [29/Apr/2026:10:31:25 +0800] "GET /api HTTP/1.1" 200 200 "-" "Firefox"
'''
        
        with gzip.open(gz_file, 'wt', encoding='utf-8') as f:
            f.write(content)
        
        results = list(self.parser.parse_file(gz_file))
        assert len(results) == 2
        assert results[0]['ua'] == 'Chrome'
        assert results[1]['ua'] == 'Firefox'


class TestParserTimeFilter:
    """测试时间过滤功能"""
    
    def setup_method(self):
        self.parser = NginxLogParser(errors_to_stderr=False)
    
    def test_filter_by_since(self):
        """测试按 since 过滤"""
        entries = [
            {'time': datetime(2026, 4, 29, 8, 0, 0, tzinfo=timezone.utc)},
            {'time': datetime(2026, 4, 29, 10, 0, 0, tzinfo=timezone.utc)},
            {'time': datetime(2026, 4, 29, 12, 0, 0, tzinfo=timezone.utc)},
        ]
        
        since = datetime(2026, 4, 29, 10, 0, 0, tzinfo=timezone.utc)
        filtered = list(self.parser.filter_by_time(iter(entries), since=since))
        
        assert len(filtered) == 2
        assert filtered[0]['time'].hour == 10
        assert filtered[1]['time'].hour == 12
    
    def test_filter_by_until(self):
        """测试按 until 过滤"""
        entries = [
            {'time': datetime(2026, 4, 29, 8, 0, 0, tzinfo=timezone.utc)},
            {'time': datetime(2026, 4, 29, 10, 0, 0, tzinfo=timezone.utc)},
            {'time': datetime(2026, 4, 29, 12, 0, 0, tzinfo=timezone.utc)},
        ]
        
        until = datetime(2026, 4, 29, 12, 0, 0, tzinfo=timezone.utc)
        filtered = list(self.parser.filter_by_time(iter(entries), until=until))
        
        assert len(filtered) == 2
        assert filtered[0]['time'].hour == 8
        assert filtered[1]['time'].hour == 10
    
    def test_filter_by_since_and_until(self):
        """测试同时按 since 和 until 过滤"""
        entries = [
            {'time': datetime(2026, 4, 29, 8, 0, 0, tzinfo=timezone.utc)},
            {'time': datetime(2026, 4, 29, 10, 0, 0, tzinfo=timezone.utc)},
            {'time': datetime(2026, 4, 29, 12, 0, 0, tzinfo=timezone.utc)},
            {'time': datetime(2026, 4, 29, 14, 0, 0, tzinfo=timezone.utc)},
        ]
        
        since = datetime(2026, 4, 29, 9, 0, 0, tzinfo=timezone.utc)
        until = datetime(2026, 4, 29, 13, 0, 0, tzinfo=timezone.utc)
        filtered = list(self.parser.filter_by_time(iter(entries), since=since, until=until))
        
        assert len(filtered) == 2
        assert filtered[0]['time'].hour == 10
        assert filtered[1]['time'].hour == 12
