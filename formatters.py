import json
import sys
from pathlib import Path
from tabulate import tabulate
from colorama import init, Fore, Style

init(autoreset=True)


def format_status_codes_table(data):
    print(f"\n{Fore.CYAN}╔════════════════════════════════════════════════════════════╗")
    print(f"║                    {Fore.WHITE}状态码统计{Fore.CYAN}                            ║")
    print(f"╚════════════════════════════════════════════════════════════╝{Style.RESET_ALL}")
    
    print(f"\n{Fore.YELLOW}总请求数: {data['total_requests']}{Style.RESET_ALL}\n")
    
    summary_table = []
    for category, info in data['summary'].items():
        color = _get_status_color(category)
        summary_table.append([
            f"{color}{category}{Style.RESET_ALL}",
            info['count'],
            f"{info['percentage']}%"
        ])
    
    print(f"{Fore.MAGENTA}状态码分类汇总:{Style.RESET_ALL}")
    print(tabulate(summary_table, headers=['分类', '请求数', '百分比'], tablefmt='grid'))
    
    print(f"\n{Fore.MAGENTA}详细状态码统计:{Style.RESET_ALL}")
    detailed_table = []
    for item in data['status_codes']:
        status = item['status']
        color = _get_status_code_color(status)
        detailed_table.append([
            f"{color}{status}{Style.RESET_ALL}",
            item['count'],
            f"{item['percentage']}%"
        ])
    
    print(tabulate(detailed_table, headers=['状态码', '请求数', '百分比'], tablefmt='grid'))


def format_top_ips_table(data):
    print(f"\n{Fore.CYAN}╔════════════════════════════════════════════════════════════╗")
    print(f"║                    {Fore.WHITE}TOP IP 统计{Fore.CYAN}                            ║")
    print(f"╚════════════════════════════════════════════════════════════╝{Style.RESET_ALL}")
    
    print(f"\n{Fore.YELLOW}总请求数: {data['total_requests']}{Style.RESET_ALL}\n")
    
    table_data = []
    for idx, item in enumerate(data['top_ips'], 1):
        table_data.append([
            idx,
            item['ip'],
            item['count'],
            f"{item['percentage']}%"
        ])
    
    print(tabulate(table_data, headers=['排名', 'IP 地址', '请求数', '百分比'], tablefmt='grid'))


def format_top_urls_table(data):
    print(f"\n{Fore.CYAN}╔════════════════════════════════════════════════════════════╗")
    print(f"║                    {Fore.WHITE}TOP URL 统计{Fore.CYAN}                           ║")
    print(f"╚════════════════════════════════════════════════════════════╝{Style.RESET_ALL}")
    
    print(f"\n{Fore.YELLOW}总请求数: {data['total_requests']}{Style.RESET_ALL}\n")
    
    table_data = []
    for idx, item in enumerate(data['top_urls'], 1):
        table_data.append([
            idx,
            _truncate_url(item['url'], 60),
            item['count'],
            f"{item['percentage']}%"
        ])
    
    print(tabulate(table_data, headers=['排名', 'URL', '请求数', '百分比'], tablefmt='grid'))


def format_hourly_distribution_table(data):
    print(f"\n{Fore.CYAN}╔════════════════════════════════════════════════════════════╗")
    print(f"║                  {Fore.WHITE}按小时请求量分布{Fore.CYAN}                         ║")
    print(f"╚════════════════════════════════════════════════════════════╝{Style.RESET_ALL}")
    
    print(f"\n{Fore.YELLOW}总请求数: {data['total_requests']}{Style.RESET_ALL}\n")
    
    table_data = []
    for item in data['hourly_distribution']:
        bar = _generate_bar(item['percentage'])
        table_data.append([
            item['hour'],
            item['count'],
            f"{item['percentage']}%",
            bar
        ])
    
    print(tabulate(table_data, headers=['时间', '请求数', '百分比', '分布'], tablefmt='grid'))


def format_summary_table(data):
    print(f"\n{Fore.CYAN}╔════════════════════════════════════════════════════════════╗")
    print(f"║                    {Fore.WHITE}日志整体概况{Fore.CYAN}                            ║")
    print(f"╚════════════════════════════════════════════════════════════╝{Style.RESET_ALL}")
    
    print(f"\n{Fore.MAGENTA}=== 基本统计 ==={Style.RESET_ALL}")
    basic_table = [
        ['总请求数', data['total_requests']],
        ['独立 IP 数', data['unique_ips']],
        ['覆盖小时数', data['hours_covered']],
        ['平均每小时请求数', data['avg_requests_per_hour']],
    ]
    print(tabulate(basic_table, tablefmt='grid'))
    
    if data['time_range']:
        print(f"\n{Fore.MAGENTA}=== 时间范围 ==={Style.RESET_ALL}")
        time_table = [
            ['开始时间', data['time_range']['start']],
            ['结束时间', data['time_range']['end']],
            ['持续时长(小时)', data['time_range']['duration_hours']],
        ]
        print(tabulate(time_table, tablefmt='grid'))
    
    print(f"\n{Fore.MAGENTA}=== 状态码分布 ==={Style.RESET_ALL}")
    status_table = []
    for category, info in data['status_summary'].items():
        color = _get_status_color(category)
        status_table.append([
            f"{color}{category}{Style.RESET_ALL}",
            info['count'],
            f"{info['percentage']}%"
        ])
    print(tabulate(status_table, headers=['分类', '请求数', '百分比'], tablefmt='grid'))
    
    print(f"\n{Fore.MAGENTA}=== 错误率统计 ==={Style.RESET_ALL}")
    error_table = [
        ['4xx 错误', data['error_rates']['4xx']['count'], f"{data['error_rates']['4xx']['percentage']}%"],
        ['5xx 错误', data['error_rates']['5xx']['count'], f"{data['error_rates']['5xx']['percentage']}%"],
        [f"{Fore.RED}总错误{Style.RESET_ALL}", data['error_rates']['total']['count'], f"{data['error_rates']['total']['percentage']}%"],
    ]
    print(tabulate(error_table, headers=['类型', '数量', '占比'], tablefmt='grid'))
    
    print(f"\n{Fore.MAGENTA}=== TOP 状态码 ==={Style.RESET_ALL}")
    top_status_table = []
    for item in data['status_distribution'][:10]:
        color = _get_status_code_color(item['status'])
        top_status_table.append([
            f"{color}{item['status']}{Style.RESET_ALL}",
            item['count'],
            f"{item['percentage']}%"
        ])
    print(tabulate(top_status_table, headers=['状态码', '请求数', '百分比'], tablefmt='grid'))


def format_errors_table(data):
    print(f"\n{Fore.CYAN}╔════════════════════════════════════════════════════════════╗")
    print(f"║                    {Fore.WHITE}错误请求统计{Fore.CYAN}                            ║")
    print(f"╚════════════════════════════════════════════════════════════╝{Style.RESET_ALL}")
    
    print(f"\n{Fore.YELLOW}总请求数: {data['total_requests']}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}4xx 错误: {data['4xx_errors']['count']} ({data['4xx_errors']['percentage']}%){Style.RESET_ALL}")
    print(f"{Fore.YELLOW}5xx 错误: {data['5xx_errors']['count']} ({data['5xx_errors']['percentage']}%){Style.RESET_ALL}")
    
    if not data['show_all']:
        print(f"{Fore.CYAN}显示 TOP {data['top_n']} 最频繁的错误聚合（使用 --all 查看全量明细）{Style.RESET_ALL}\n")
    
    if data['4xx_errors']['top_errors']:
        print(f"{Fore.YELLOW}╔════════════════════════════════════════════════════════════╗")
        print(f"║                  {Fore.WHITE}TOP 4xx 错误聚合{Fore.YELLOW}                          ║")
        print(f"╚════════════════════════════════════════════════════════════╝{Style.RESET_ALL}")
        
        top_table = []
        for idx, error in enumerate(data['4xx_errors']['top_errors'], 1):
            top_table.append([
                idx,
                error['status'],
                _truncate_url(error['url'], 50),
                error['count'],
                f"{error['percentage']}%"
            ])
        print(tabulate(top_table, headers=['排名', '状态码', 'URL', '次数', '占比'], tablefmt='grid'))
    
    if data['5xx_errors']['top_errors']:
        print(f"\n{Fore.RED}╔════════════════════════════════════════════════════════════╗")
        print(f"║                  {Fore.WHITE}TOP 5xx 错误聚合{Fore.RED}                          ║")
        print(f"╚════════════════════════════════════════════════════════════╝{Style.RESET_ALL}")
        
        top_table = []
        for idx, error in enumerate(data['5xx_errors']['top_errors'], 1):
            top_table.append([
                idx,
                error['status'],
                _truncate_url(error['url'], 50),
                error['count'],
                f"{error['percentage']}%"
            ])
        print(tabulate(top_table, headers=['排名', '状态码', 'URL', '次数', '占比'], tablefmt='grid'))
    
    if data['show_all']:
        if data['4xx_errors']['details']:
            print(f"\n{Fore.YELLOW}╔════════════════════════════════════════════════════════════╗")
            print(f"║                    {Fore.WHITE}4xx 错误明细{Fore.YELLOW}                             ║")
            print(f"╚════════════════════════════════════════════════════════════╝{Style.RESET_ALL}")
            
            _format_error_details(data['4xx_errors']['details'])
        
        if data['5xx_errors']['details']:
            print(f"\n{Fore.RED}╔════════════════════════════════════════════════════════════╗")
            print(f"║                    {Fore.WHITE}5xx 错误明细{Fore.RED}                             ║")
            print(f"╚════════════════════════════════════════════════════════════╝{Style.RESET_ALL}")
            
            _format_error_details(data['5xx_errors']['details'])


def _format_error_details(details):
    for idx, error in enumerate(details, 1):
        print(f"\n{Fore.WHITE}--- 错误 #{idx} ---{Style.RESET_ALL}")
        print(f"  {Fore.CYAN}时间:{Style.RESET_ALL} {error['time']}")
        print(f"  {Fore.CYAN}状态码:{Style.RESET_ALL} {error['status']}")
        print(f"  {Fore.CYAN}IP:{Style.RESET_ALL} {error['ip']}")
        print(f"  {Fore.CYAN}方法:{Style.RESET_ALL} {error['method']}")
        print(f"  {Fore.CYAN}URL:{Style.RESET_ALL} {error['url']}")
        if error['referer'] and error['referer'] != '-':
            print(f"  {Fore.CYAN}Referer:{Style.RESET_ALL} {error['referer']}")
        if error['ua'] and error['ua'] != '-':
            print(f"  {Fore.CYAN}User-Agent:{Style.RESET_ALL} {_truncate_ua(error['ua'], 80)}")


def _get_status_color(category):
    colors = {
        '2xx': Fore.GREEN,
        '3xx': Fore.CYAN,
        '4xx': Fore.YELLOW,
        '5xx': Fore.RED,
        'other': Fore.MAGENTA
    }
    return colors.get(category, Fore.WHITE)


def _get_status_code_color(status):
    if 200 <= status < 300:
        return Fore.GREEN
    elif 300 <= status < 400:
        return Fore.CYAN
    elif 400 <= status < 500:
        return Fore.YELLOW
    elif 500 <= status < 600:
        return Fore.RED
    return Fore.WHITE


def _truncate_url(url, max_length):
    if len(url) <= max_length:
        return url
    return url[:max_length-3] + "..."


def _truncate_ua(ua, max_length):
    if len(ua) <= max_length:
        return ua
    return ua[:max_length-3] + "..."


def _generate_bar(percentage, max_width=30):
    bar_length = int(percentage / 100 * max_width)
    bar = "█" * bar_length + "░" * (max_width - bar_length)
    return bar


def format_json(data, pretty=True):
    if pretty:
        return json.dumps(data, indent=2, ensure_ascii=False, default=str)
    return json.dumps(data, ensure_ascii=False, default=str)


def output_result(data, analysis_type, output_format='table', output_file=None, pretty_json=True):
    output_content = None
    
    if output_format == 'json':
        output_content = format_json(data, pretty_json)
    else:
        if analysis_type == 'status':
            format_status_codes_table(data)
        elif analysis_type == 'top-ip':
            format_top_ips_table(data)
        elif analysis_type == 'top-url':
            format_top_urls_table(data)
        elif analysis_type == 'hourly':
            format_hourly_distribution_table(data)
        elif analysis_type == 'errors':
            format_errors_table(data)
        elif analysis_type == 'summary':
            format_summary_table(data)
    
    if output_file:
        output_file = Path(output_file)
        with open(output_file, 'w', encoding='utf-8') as f:
            if output_format == 'json':
                f.write(output_content)
                print(f"\n{Fore.GREEN}JSON 结果已写入: {output_file}{Style.RESET_ALL}")
            else:
                with open(output_file, 'w', encoding='utf-8') as f:
                    original_stdout = sys.stdout
                    sys.stdout = f
                    
                    if analysis_type == 'status':
                        format_status_codes_table(data)
                    elif analysis_type == 'top-ip':
                        format_top_ips_table(data)
                    elif analysis_type == 'top-url':
                        format_top_urls_table(data)
                    elif analysis_type == 'hourly':
                        format_hourly_distribution_table(data)
                    elif analysis_type == 'errors':
                        format_errors_table(data)
                    elif analysis_type == 'summary':
                        format_summary_table(data)
                    
                    sys.stdout = original_stdout
                print(f"\n{Fore.GREEN}表格结果已写入: {output_file}{Style.RESET_ALL}")
    
    elif output_format == 'json':
        print(output_content)
