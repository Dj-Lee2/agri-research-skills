#!/usr/bin/env python3
"""가상 포장 비교 자료를 읽기 전용으로 점검한다."""
import argparse
import csv
import json
import math
import statistics as stats
import sys
from collections import Counter
from pathlib import Path


COLUMNS = ('crate_id', 'pack', 'damage_pct')


def read_records(source):
    reader = csv.reader(source, strict=True)
    header = [name.strip() for name in next(reader, [])]
    if sorted(header) != sorted(COLUMNS):
        raise ValueError('열 이름을 확인하세요: ' + ', '.join(COLUMNS))
    rows = []
    for number, row in enumerate(reader, 2):
        if len(row) != len(header):
            raise ValueError(f'레코드 {number}: 열 수가 맞지 않습니다.')
        data = dict(zip(header, (cell.strip() for cell in row)))
        rows.append(tuple(data[c] for c in COLUMNS))
    if not rows:
        raise ValueError('데이터 행이 없습니다.')
    return rows


def measure(raw):
    if raw.upper() in ('', 'NA', 'N/A'):
        return None, '결측'
    try:
        value = float(raw)
    except ValueError:
        return None, '숫자 아님'
    if not math.isfinite(value):
        return None, '유한수 아님'
    if not 0 <= value <= 100:
        return None, '범위 밖'
    return value, None


def describe(values, total):
    return {
        'total': total, 'n': len(values), 'held': total - len(values),
        'mean': stats.mean(values) if values else None,
        'median': stats.median(values) if values else None,
        'sd': stats.stdev(values) if len(values) > 1 else None,
    }


def inspect(source):
    rows = read_records(source)
    ids = Counter(crate for crate, _, _ in rows)
    totals = Counter(group for _, group, _ in rows if group)
    valid = {group: [] for group in totals}
    issues = []
    for number, (crate, group, raw) in enumerate(rows, 2):
        reasons = []
        if not crate:
            reasons.append('상자 ID 누락')
        elif ids[crate] > 1:
            # 나중에 등장한 값만 버리면 행 순서에 따라 평균이 달라진다.
            reasons.append('상자 ID 중복')
        if not group:
            reasons.append('포장 누락')
        value, fault = measure(raw)
        if fault:
            reasons.append(fault)
        if reasons:
            issues.append(dict(record=number, crate_id=crate, pack=group,
                               damage_pct=raw, reasons=reasons))
        else:
            valid[group].append(value)
    return {
        'total': len(rows), 'used': len(rows) - len(issues), 'held': len(issues),
        'unassigned': len(rows) - sum(totals.values()),
        'groups': {g: describe(v, totals[g]) for g, v in valid.items()},
        'issues': issues,
    }


def text(report):
    def display(value):
        return '—' if value is None else f'{value:.2f}'

    yield ('전체 {total} | 사용 {used} | 보류 {held} (포장 미상 {unassigned})'
           .format(**report))
    yield '포장별 상자 손상률 (%) · 동일 가중치'
    for name, group in report['groups'].items():
        yield (f"{name!r}: n={group['n']}/{group['total']}  "
               f"평균 {display(group['mean'])}  중앙값 {display(group['median'])}  "
               f"표본 SD {display(group['sd'])}")
    for item in report['issues']:
        yield (f"#{item['record']} {item['crate_id']!r} {item['pack']!r} "
               f"{item['damage_pct']!r}: " + ', '.join(item['reasons']))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('csv_file', type=Path, help='UTF-8 CSV')
    cli.add_argument('--json', action='store_true', help='JSON으로 출력')
    cli.add_argument('--strict', action='store_true', help='보류 행이 있으면 종료 코드 1')
    args = cli.parse_args()
    try:
        with args.csv_file.open(encoding='utf-8-sig', newline='') as source:
            report = inspect(source)
    except (OSError, ValueError, csv.Error) as error:
        print('입력 오류:', error, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2))
    else:
        print('\n'.join(text(report)))
    return 1 if args.strict and report['held'] else 0


if __name__ == '__main__':
    sys.exit(main())
