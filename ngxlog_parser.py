import re
import gzip
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Generator, Dict, Any


class NginxLogParser:
    TIME_FORMAT = "%d/%b/%Y:%H:%M:%S %z"
    INPUT_DATE_FORMATS = [
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
    ]
    
    def __init__(self, errors_to_stderr=True):
        self.errors_to_stderr = errors_to_stderr
        self.error_count = 0
    
    @staticmethod
    def parse_input_time(time_str: str) -> Optional[datetime]:
        if not time_str:
            return None
        
        time_str = time_str.strip()
        
        for fmt in NginxLogParser.INPUT_DATE_FORMATS:
            try:
                dt = datetime.strptime(time_str, fmt)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt
            except ValueError:
                continue
        
        return None
    
    def parse_line(self, line):
        line = line.strip()
        if not line:
            return None
        
        try:
            parts = self._split_nginx_log(line)
            if not parts:
                self._log_error(f"Invalid log format: {line[:100]}...")
                self.error_count += 1
                return None
            
            ip = parts['ip']
            user = parts['user']
            time_str = parts['time']
            request = parts['request']
            status = parts['status']
            size = parts['size']
            referer = parts['referer']
            ua = parts['ua']
            
            method, url, protocol = self._parse_request_line(request)
            
            data = {
                'ip': ip,
                'user': user,
                'time': datetime.strptime(time_str, self.TIME_FORMAT),
                'method': method,
                'url': url,
                'protocol': protocol,
                'status': int(status),
                'size': int(size) if size != '-' else 0,
                'referer': referer,
                'ua': ua
            }
            
            data['hour'] = data['time'].replace(minute=0, second=0, microsecond=0)
            
            return data
            
        except Exception as e:
            self._log_error(f"Error parsing log line: {e}. Line: {line[:100]}...")
            self.error_count += 1
            return None
    
    def _split_nginx_log(self, line):
        try:
            idx = 0
            
            ip_end = line.find(' ')
            if ip_end == -1:
                return None
            ip = line[:ip_end]
            idx = ip_end + 1
            
            if not line.startswith('- ', idx):
                return None
            idx += 2
            
            user_end = line.find(' ', idx)
            if user_end == -1:
                return None
            user = line[idx:user_end]
            idx = user_end + 1
            
            if line[idx] != '[':
                return None
            idx += 1
            
            time_end = line.find(']', idx)
            if time_end == -1:
                return None
            time_str = line[idx:time_end]
            idx = time_end + 2
            
            if line[idx] != '"':
                return None
            idx += 1
            
            request_end = line.find('"', idx)
            if request_end == -1:
                return None
            request = line[idx:request_end]
            idx = request_end + 2
            
            status_end = line.find(' ', idx)
            if status_end == -1:
                return None
            status = line[idx:status_end]
            idx = status_end + 1
            
            size_end = line.find(' ', idx)
            if size_end == -1:
                return None
            size = line[idx:size_end]
            idx = size_end + 2
            
            referer_end = line.find('"', idx)
            if referer_end == -1:
                return None
            referer = line[idx:referer_end]
            idx = referer_end + 3
            
            if line[idx-1] != '"':
                return None
            
            ua_end = line.find('"', idx)
            if ua_end == -1:
                ua = line[idx:]
            else:
                ua = line[idx:ua_end]
            
            return {
                'ip': ip,
                'user': user,
                'time': time_str,
                'request': request,
                'status': status,
                'size': size,
                'referer': referer,
                'ua': ua
            }
            
        except Exception:
            return None
    
    def _parse_request_line(self, request):
        parts = request.split(' ', 2)
        if len(parts) == 3:
            return parts[0], parts[1], parts[2]
        elif len(parts) == 2:
            return parts[0], parts[1], '-'
        elif len(parts) == 1:
            return '-', parts[0], '-'
        else:
            return '-', '-', '-'
    
    def _log_error(self, message):
        if self.errors_to_stderr:
            print(f"ERROR: {message}", file=sys.stderr)
    
    def parse_file(self, file_path):
        file_path = Path(file_path)
        open_func = gzip.open if file_path.suffix == '.gz' else open
        mode = 'rt' if file_path.suffix == '.gz' else 'r'
        
        with open_func(file_path, mode, encoding='utf-8', errors='replace') as f:
            for line in f:
                parsed = self.parse_line(line)
                if parsed:
                    yield parsed
    
    def parse_directory(self, dir_path):
        dir_path = Path(dir_path)
        
        log_files = []
        log_files.extend(dir_path.glob("*.log"))
        log_files.extend(dir_path.glob("*.log.gz"))
        
        log_files.sort()
        
        for log_file in log_files:
            for parsed in self.parse_file(log_file):
                yield parsed
    
    def filter_by_time(self, entries: Generator[Dict[str, Any], None, None], 
                       since: Optional[datetime] = None, 
                       until: Optional[datetime] = None) -> Generator[Dict[str, Any], None, None]:
        for entry in entries:
            entry_time = entry['time']
            
            if since is not None:
                if entry_time < since:
                    continue
            
            if until is not None:
                if entry_time >= until:
                    continue
            
            yield entry
    
    def parse_source(self, source, since: Optional[datetime] = None, until: Optional[datetime] = None):
        source_path = Path(source)
        
        entries = None
        if source_path.is_file():
            entries = self.parse_file(source_path)
        elif source_path.is_dir():
            entries = self.parse_directory(source_path)
        else:
            raise ValueError(f"Source '{source}' is not a valid file or directory")
        
        if since is not None or until is not None:
            entries = self.filter_by_time(entries, since, until)
        
        yield from entries
