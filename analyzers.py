from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import Optional


def analyze_status_codes(log_entries):
    status_counter = Counter()
    total = 0
    
    for entry in log_entries:
        status_counter[entry['status']] += 1
        total += 1
    
    sorted_statuses = sorted(status_counter.items(), key=lambda x: x[1], reverse=True)
    
    results = {
        'total_requests': total,
        'status_codes': [],
        'summary': {
            '2xx': 0,
            '3xx': 0,
            '4xx': 0,
            '5xx': 0,
            'other': 0
        }
    }
    
    for status, count in sorted_statuses:
        results['status_codes'].append({
            'status': status,
            'count': count,
            'percentage': round(count / total * 100, 2) if total > 0 else 0
        })
        
        if 200 <= status < 300:
            results['summary']['2xx'] += count
        elif 300 <= status < 400:
            results['summary']['3xx'] += count
        elif 400 <= status < 500:
            results['summary']['4xx'] += count
        elif 500 <= status < 600:
            results['summary']['5xx'] += count
        else:
            results['summary']['other'] += count
    
    for category in results['summary']:
        results['summary'][category] = {
            'count': results['summary'][category],
            'percentage': round(results['summary'][category] / total * 100, 2) if total > 0 else 0
        }
    
    return results


def analyze_top_ips(log_entries, top_n=10):
    ip_counter = Counter()
    total = 0
    
    for entry in log_entries:
        ip_counter[entry['ip']] += 1
        total += 1
    
    top_ips = ip_counter.most_common(top_n)
    
    results = {
        'total_requests': total,
        'top_ips': [
            {
                'ip': ip,
                'count': count,
                'percentage': round(count / total * 100, 2) if total > 0 else 0
            }
            for ip, count in top_ips
        ]
    }
    
    return results


def analyze_top_urls(log_entries, top_n=10, strip_query=False):
    url_counter = Counter()
    total = 0
    
    for entry in log_entries:
        url = entry['url']
        if strip_query:
            url = url.split('?')[0]
        url_counter[url] += 1
        total += 1
    
    top_urls = url_counter.most_common(top_n)
    
    results = {
        'total_requests': total,
        'strip_query': strip_query,
        'top_urls': [
            {
                'url': url,
                'count': count,
                'percentage': round(count / total * 100, 2) if total > 0 else 0
            }
            for url, count in top_urls
        ]
    }
    
    return results


def analyze_hourly_distribution(log_entries):
    hourly_counter = defaultdict(int)
    total = 0
    
    for entry in log_entries:
        hour_str = entry['hour'].strftime('%Y-%m-%d %H:00')
        hourly_counter[hour_str] += 1
        total += 1
    
    sorted_hours = sorted(hourly_counter.items())
    
    results = {
        'total_requests': total,
        'hourly_distribution': [
            {
                'hour': hour,
                'count': count,
                'percentage': round(count / total * 100, 2) if total > 0 else 0
            }
            for hour, count in sorted_hours
        ]
    }
    
    return results


def analyze_errors(log_entries, top_n: int = 20, show_all: bool = False):
    errors_4xx = []
    errors_5xx = []
    error_agg_4xx = Counter()
    error_agg_5xx = Counter()
    total = 0
    
    for entry in log_entries:
        total += 1
        error_detail = {
            'time': entry['time'].isoformat(),
            'ip': entry['ip'],
            'method': entry['method'],
            'url': entry['url'],
            'status': entry['status'],
            'referer': entry['referer'],
            'ua': entry['ua']
        }
        
        agg_key = f"{entry['status']}:{entry['url']}"
        
        if 400 <= entry['status'] < 500:
            errors_4xx.append(error_detail)
            error_agg_4xx[agg_key] += 1
        elif 500 <= entry['status'] < 600:
            errors_5xx.append(error_detail)
            error_agg_5xx[agg_key] += 1
    
    top_errors_4xx = error_agg_4xx.most_common(top_n)
    top_errors_5xx = error_agg_5xx.most_common(top_n)
    
    def _parse_agg_key(key):
        parts = key.split(':', 1)
        return int(parts[0]), parts[1]
    
    results = {
        'total_requests': total,
        'show_all': show_all,
        'top_n': top_n,
        '4xx_errors': {
            'count': len(errors_4xx),
            'percentage': round(len(errors_4xx) / total * 100, 2) if total > 0 else 0,
            'top_errors': [
                {
                    'status': _parse_agg_key(k)[0],
                    'url': _parse_agg_key(k)[1],
                    'count': c,
                    'percentage': round(c / len(errors_4xx) * 100, 2) if errors_4xx else 0
                }
                for k, c in top_errors_4xx
            ],
            'details': errors_4xx if show_all else []
        },
        '5xx_errors': {
            'count': len(errors_5xx),
            'percentage': round(len(errors_5xx) / total * 100, 2) if total > 0 else 0,
            'top_errors': [
                {
                    'status': _parse_agg_key(k)[0],
                    'url': _parse_agg_key(k)[1],
                    'count': c,
                    'percentage': round(c / len(errors_5xx) * 100, 2) if errors_5xx else 0
                }
                for k, c in top_errors_5xx
            ],
            'details': errors_5xx if show_all else []
        }
    }
    
    return results


def analyze_summary(log_entries):
    total = 0
    unique_ips = set()
    earliest_time = None
    latest_time = None
    status_counter = Counter()
    count_4xx = 0
    count_5xx = 0
    hours_set = set()
    
    for entry in log_entries:
        total += 1
        unique_ips.add(entry['ip'])
        status_counter[entry['status']] += 1
        
        if earliest_time is None or entry['time'] < earliest_time:
            earliest_time = entry['time']
        if latest_time is None or entry['time'] > latest_time:
            latest_time = entry['time']
        
        if 400 <= entry['status'] < 500:
            count_4xx += 1
        elif 500 <= entry['status'] < 600:
            count_5xx += 1
        
        hours_set.add(entry['hour'])
    
    num_hours = len(hours_set)
    avg_requests_per_hour = round(total / num_hours, 2) if num_hours > 0 else 0
    
    time_range = None
    if earliest_time and latest_time:
        time_range = {
            'start': earliest_time.isoformat(),
            'end': latest_time.isoformat(),
            'duration_hours': round((latest_time - earliest_time).total_seconds() / 3600, 2)
        }
    
    sorted_statuses = sorted(status_counter.items(), key=lambda x: x[1], reverse=True)
    status_distribution = []
    for status, count in sorted_statuses:
        status_distribution.append({
            'status': status,
            'count': count,
            'percentage': round(count / total * 100, 2) if total > 0 else 0
        })
    
    summary = {
        '2xx': {'count': 0, 'percentage': 0},
        '3xx': {'count': 0, 'percentage': 0},
        '4xx': {'count': 0, 'percentage': 0},
        '5xx': {'count': 0, 'percentage': 0},
        'other': {'count': 0, 'percentage': 0}
    }
    
    for status, count in status_counter.items():
        if 200 <= status < 300:
            summary['2xx']['count'] += count
        elif 300 <= status < 400:
            summary['3xx']['count'] += count
        elif 400 <= status < 500:
            summary['4xx']['count'] += count
        elif 500 <= status < 600:
            summary['5xx']['count'] += count
        else:
            summary['other']['count'] += count
    
    for category in summary:
        summary[category]['percentage'] = round(
            summary[category]['count'] / total * 100, 2
        ) if total > 0 else 0
    
    results = {
        'total_requests': total,
        'unique_ips': len(unique_ips),
        'time_range': time_range,
        'hours_covered': num_hours,
        'avg_requests_per_hour': avg_requests_per_hour,
        'error_rates': {
            '4xx': {
                'count': count_4xx,
                'percentage': round(count_4xx / total * 100, 2) if total > 0 else 0
            },
            '5xx': {
                'count': count_5xx,
                'percentage': round(count_5xx / total * 100, 2) if total > 0 else 0
            },
            'total': {
                'count': count_4xx + count_5xx,
                'percentage': round((count_4xx + count_5xx) / total * 100, 2) if total > 0 else 0
            }
        },
        'status_summary': summary,
        'status_distribution': status_distribution
    }
    
    return results
