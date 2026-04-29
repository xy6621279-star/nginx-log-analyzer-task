#!/usr/bin/env python3
"""Nginx 访问日志分析工具 - 命令行接口"""

import click
from pathlib import Path
from typing import Optional

from ngxlog_parser import NginxLogParser
from analyzers import (
    analyze_status_codes,
    analyze_top_ips,
    analyze_top_urls,
    analyze_hourly_distribution,
    analyze_errors,
    analyze_summary
)
from formatters import output_result


def _parse_time_option(time_str: Optional[str]) -> Optional[object]:
    if not time_str:
        return None
    return NginxLogParser.parse_input_time(time_str)


def _analyze_logs(source, analyze_func, since=None, until=None, *args, **kwargs):
    parser = NginxLogParser()
    
    since_dt = _parse_time_option(since)
    until_dt = _parse_time_option(until)
    
    log_entries = parser.parse_source(source, since=since_dt, until=until_dt)
    return analyze_func(log_entries, *args, **kwargs)


_since_option = click.option(
    '--since',
    type=str,
    default=None,
    help='只统计指定时间之后的日志，格式：2026-04-25 或 2026-04-25 10:00'
)

_until_option = click.option(
    '--until',
    type=str,
    default=None,
    help='只统计指定时间之前的日志，格式：2026-04-25 或 2026-04-25 10:00'
)


@click.group()
@click.version_option(version='1.1.0', prog_name='ngxlog')
def cli():
    """Nginx 访问日志分析工具
    
    支持分析单个日志文件或整个目录中的 .log 和 .log.gz 文件。
    """
    pass


@cli.command('summary')
@click.argument('source', type=click.Path(exists=True))
@_since_option
@_until_option
@click.option('--json', '-j', 'output_json', is_flag=True, help='输出 JSON 格式')
@click.option('--output', '-o', type=click.Path(), help='输出到指定文件')
@click.option('--pretty/--no-pretty', default=True, help='JSON 输出是否格式化（默认开启）')
def summary(source, since, until, output_json, output, pretty):
    """查看日志整体概况
    
    包含总请求数、独立 IP 数、时间范围、状态码分布、错误率等信息。
    
    SOURCE: 日志文件路径或目录路径
    """
    result = _analyze_logs(source, analyze_summary, since=since, until=until)
    
    output_format = 'json' if output_json else 'table'
    output_result(result, 'summary', output_format, output, pretty)


@cli.command('status')
@click.argument('source', type=click.Path(exists=True))
@_since_option
@_until_option
@click.option('--json', '-j', 'output_json', is_flag=True, help='输出 JSON 格式')
@click.option('--output', '-o', type=click.Path(), help='输出到指定文件')
@click.option('--pretty/--no-pretty', default=True, help='JSON 输出是否格式化（默认开启）')
def status(source, since, until, output_json, output, pretty):
    """按状态码统计请求数
    
    SOURCE: 日志文件路径或目录路径
    """
    result = _analyze_logs(source, analyze_status_codes, since=since, until=until)
    
    output_format = 'json' if output_json else 'table'
    output_result(result, 'status', output_format, output, pretty)


@cli.command('top-ip')
@click.argument('source', type=click.Path(exists=True))
@_since_option
@_until_option
@click.option('--top', '-n', type=int, default=10, help='显示前 N 个 IP（默认 10）')
@click.option('--json', '-j', 'output_json', is_flag=True, help='输出 JSON 格式')
@click.option('--output', '-o', type=click.Path(), help='输出到指定文件')
@click.option('--pretty/--no-pretty', default=True, help='JSON 输出是否格式化（默认开启）')
def top_ip(source, since, until, top, output_json, output, pretty):
    """统计访问量最高的 TOP N IP
    
    SOURCE: 日志文件路径或目录路径
    """
    result = _analyze_logs(source, analyze_top_ips, since=since, until=until, top_n=top)
    
    output_format = 'json' if output_json else 'table'
    output_result(result, 'top-ip', output_format, output, pretty)


@cli.command('top-url')
@click.argument('source', type=click.Path(exists=True))
@_since_option
@_until_option
@click.option('--top', '-n', type=int, default=10, help='显示前 N 个 URL（默认 10）')
@click.option('--strip-query', '-s', is_flag=True, help='去掉 URL 的 query string（? 后面的部分），按接口维度统计')
@click.option('--json', '-j', 'output_json', is_flag=True, help='输出 JSON 格式')
@click.option('--output', '-o', type=click.Path(), help='输出到指定文件')
@click.option('--pretty/--no-pretty', default=True, help='JSON 输出是否格式化（默认开启）')
def top_url(source, since, until, top, strip_query, output_json, output, pretty):
    """统计访问量最高的 TOP N URL
    
    SOURCE: 日志文件路径或目录路径
    """
    result = _analyze_logs(source, analyze_top_urls, since=since, until=until, top_n=top, strip_query=strip_query)
    
    output_format = 'json' if output_json else 'table'
    output_result(result, 'top-url', output_format, output, pretty)


@cli.command('hourly')
@click.argument('source', type=click.Path(exists=True))
@_since_option
@_until_option
@click.option('--json', '-j', 'output_json', is_flag=True, help='输出 JSON 格式')
@click.option('--output', '-o', type=click.Path(), help='输出到指定文件')
@click.option('--pretty/--no-pretty', default=True, help='JSON 输出是否格式化（默认开启）')
def hourly(source, since, until, output_json, output, pretty):
    """按小时统计请求量分布
    
    SOURCE: 日志文件路径或目录路径
    """
    result = _analyze_logs(source, analyze_hourly_distribution, since=since, until=until)
    
    output_format = 'json' if output_json else 'table'
    output_result(result, 'hourly', output_format, output, pretty)


@cli.command('errors')
@click.argument('source', type=click.Path(exists=True))
@_since_option
@_until_option
@click.option('--top', '-n', type=int, default=20, help='显示前 N 个最频繁的错误（默认 20）')
@click.option('--all', '-a', 'show_all', is_flag=True, help='输出全量错误明细（默认只显示聚合统计）')
@click.option('--json', '-j', 'output_json', is_flag=True, help='输出 JSON 格式')
@click.option('--output', '-o', type=click.Path(), help='输出到指定文件')
@click.option('--pretty/--no-pretty', default=True, help='JSON 输出是否格式化（默认开启）')
def errors(source, since, until, top, show_all, output_json, output, pretty):
    """查看 4xx 和 5xx 错误请求
    
    默认按 URL+状态码聚合显示 TOP N 最频繁的错误。
    使用 --all 选项查看全量明细。
    
    SOURCE: 日志文件路径或目录路径
    """
    result = _analyze_logs(source, analyze_errors, since=since, until=until, top_n=top, show_all=show_all)
    
    output_format = 'json' if output_json else 'table'
    output_result(result, 'errors', output_format, output, pretty)


if __name__ == '__main__':
    cli()
