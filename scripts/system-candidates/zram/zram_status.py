#!/usr/bin/env python3
# Copyright (c) 2026 Shadow (ShadCorvino) | SPDX-License-Identifier: MIT
"""Read-only zram and OOM diagnostic. No root privileges or writes required."""
import argparse
import json
import re
import sys
from pathlib import Path
TARGET_BYTES = 384 * 1024 * 1024
TARGET_ALGORITHM = 'lzo-rle'
LIMIT = 65536

def read(root, relative):
    try:
        with (root / relative).open('rb') as f:
            data = f.read(LIMIT + 1)
        if len(data) > LIMIT:
            return None
        s = data.decode('utf-8', errors='replace').strip()
        # Do not emit terminal control characters in a diagnostic.
        return ''.join(c if c in '\n\t\0' or c.isprintable() else '?' for c in s)
    except (OSError, ValueError):
        return None

def integer(text):
    try:
        n = int(text)
        return n if n >= 0 else None
    except (TypeError, ValueError):
        return None

def fields(text, keys, unit=None):
    result = {k: None for k in keys}
    if text is None:
        return result
    for line in text.splitlines():
        parts = line.replace(':', ' ', 1).split()
        if len(parts) >= 2 and parts[0] in result:
            if unit is None or len(parts) >= 3 and parts[2] == unit:
                result[parts[0]] = integer(parts[1])
    return result

def swaps(text):
    if text is None:
        return None
    lines = text.splitlines()
    if not lines or not lines[0].startswith('Filename'):
        return None
    entries = []
    for line in lines[1:]:
        if not line.strip():
            continue
        p = line.split()
        if len(p) != 5 or integer(p[2]) is None or integer(p[3]) is None or int(p[3]) > int(p[2]):
            return None
        # Do not expose private paths of non-zram swap files.
        z = re.fullmatch(r'/dev/(zram\d+)', p[0])
        entries.append({'zram': z.group(1) if z else None,
                        'size_kib': integer(p[2]), 'used_kib': integer(p[3])})
    return entries

def devices(root, swap):
    try:
        names = sorted(p.name for p in (root / 'sys/block').iterdir()
                       if re.fullmatch(r'zram\d+', p.name))
    except OSError:
        return None
    if len(names) > 64:
        return None
    result = []
    for name in names:
        p = 'sys/block/' + name + '/'
        raw = read(root, p + 'comp_algorithm')
        algorithms = raw.split() if raw is not None else []
        active_algorithm = [a[1:-1] for a in algorithms if a.startswith('[') and a.endswith(']')]
        offered = [a.strip('[]') for a in algorithms if re.fullmatch(r'\[?[a-zA-Z0-9_-]+\]?',a)]
        mm = (read(root, p + 'mm_stat') or '').split()
        entry = next((x for x in swap or [] if x['zram'] == name), None)
        result.append({'name': name, 'disksize_bytes': integer(read(root, p + 'disksize')),
                       'algorithm': active_algorithm[0] if len(active_algorithm) == 1 else None,
                       'offered_algorithms': offered,
                       'active_swap': entry is not None if swap is not None else None,
                       'swap_used_kib': entry['used_kib'] if entry else None,
                       'original_data_bytes': integer(mm[0]) if len(mm) >= 3 else None,
                       'compressed_bytes': integer(mm[1]) if len(mm) >= 3 else None,
                       'ram_used_bytes': integer(mm[2]) if len(mm) >= 3 else None})
    return result

def snapshot(root):
    swap = swaps(read(root, 'proc/swaps'))
    model = read(root, 'proc/device-tree/model')
    compat = read(root, 'proc/device-tree/compatible')
    z = devices(root, swap)
    known = {x['name'] for x in z or []}
    unmatched = (sum(bool(x['zram']) and x['zram'] not in known for x in swap)
                 if swap is not None and z is not None else None)
    return {'mode': 'read-only', 'target_bytes': TARGET_BYTES, 'target_algorithm': TARGET_ALGORITHM,
            'kernel_release': read(root, 'proc/sys/kernel/osrelease'),
            'device_model': model.replace('\0', '').strip() if model else None,
            'device_compatible': [s for s in compat.split('\0') if s] if compat else None,
            'memory_kib': fields(read(root, 'proc/meminfo'),
                                 ('MemTotal','MemAvailable','SwapTotal','SwapFree'), 'kB'),
            'oom_kill_since_boot': fields(read(root, 'proc/vmstat'),('oom_kill',))['oom_kill'],
            'swap_table_known': swap is not None,
            'other_active_swap_count': sum(x['zram'] is None for x in swap) if swap is not None else None,
            'unmatched_zram_swap_count': unmatched, 'zram': z}

def plan(data):
    z = data['zram']
    if not data['swap_table_known'] or z is None or data['unmatched_zram_swap_count']:
        return 'unknown'
    if any(x['active_swap'] is True and x['disksize_bytes'] == TARGET_BYTES
           and x['algorithm'] == TARGET_ALGORITHM for x in z):
        return 'target_observed'
    if data['other_active_swap_count'] or any(x['active_swap'] or
                       x['disksize_bytes'] is None or x['disksize_bytes'] > 0 for x in z):
        return 'preserve_existing'
    if not z:
        return 'no_device'
    if not any(TARGET_ALGORITHM in x['offered_algorithms'] for x in z):
        return 'algorithm_unconfirmed'
    return 'review_required'

PT = {
    'unknown': 'Dados insuficientes. Nao alterar memoria ou swap.',
    'target_observed': 'Configuracao de referencia observada em zram ativa. Nao alterar.',
    'preserve_existing': 'Swap/zram existente ou estado incerto. Preservar tudo.',
    'no_device': 'Nenhum dispositivo zram visivel. Nao carregar drivers automaticamente.',
    'algorithm_unconfirmed': 'lzo-rle indisponivel ou nao confirmado. Nao alterar.',
    'review_required': 'Dispositivo ocioso e lzo-rle listado; revisao do modelo/kernel necessaria.',
}
EN = {
    'unknown': 'Insufficient data. Do not change swap or memory.',
    'target_observed': 'Reference configuration observed on active zram. Leave unchanged.',
    'preserve_existing': 'Existing swap/zram or uncertain state. Preserve everything.',
    'no_device': 'No zram device visible. Do not load a driver automatically.',
    'algorithm_unconfirmed': 'lzo-rle unavailable or unconfirmed. Leave unchanged.',
    'review_required': 'Idle device and lzo-rle listed; model/kernel review required.',
}

def human(data, language, show_plan, out):
    pt = language == 'pt'
    print('CORVINO ZRAM | ' + ('SOMENTE LEITURA' if pt else 'READ ONLY'), file=out)
    print(('Modelo: ' if pt else 'Model: ') + str(data['device_model'] or '?'), file=out)
    print('Kernel: ' + str(data['kernel_release'] or '?'), file=out)
    print(('RAM/swap (KiB): ' if pt else 'RAM/swap (KiB): ') +
          json.dumps(data['memory_kib'], ensure_ascii=True), file=out)
    print(('OOM kills desde boot: ' if pt else 'OOM kills since boot: ') +
          str(data['oom_kill_since_boot'] if data['oom_kill_since_boot'] is not None else '?'), file=out)
    z = data['zram']
    if z is None:
        print('ZRAM: ?', file=out)
    elif not z:
        print('ZRAM: ' + ('nenhum dispositivo' if pt else 'no devices'), file=out)
    for d in z or []:
        active = ('?' if d['active_swap'] is None else
                  ('ativa' if pt else 'active') if d['active_swap'] else ('inativa' if pt else 'inactive'))
        print('{}: {} | {} B | {} | RAM {} B'.format(
            d['name'], active, d['disksize_bytes'], d['algorithm'] or '?',
            d['ram_used_bytes']), file=out)
    print(('Outras swaps ativas: ' if pt else 'Other active swaps: ') +
          str(data['other_active_swap_count'] if data['other_active_swap_count'] is not None else '?'), file=out)
    if data['unmatched_zram_swap_count']:
        print('ZRAM swap sem dispositivo visivel: ' if pt else 'ZRAM swap without visible device: ',
              data['unmatched_zram_swap_count'], file=out)
    if show_plan:
        print(('Referencia experimental: ' if pt else 'Experimental reference: ') +
              '384 MiB lzo-rle', file=out)
        print((PT if pt else EN)[data['plan']], file=out)
        print(('Aplicacao bloqueada ate validacao exata do hardware/kernel.' if pt else
               'Apply blocked until exact hardware/kernel review.'), file=out)
    print('Nenhuma alteracao.' if pt else 'No changes made.', file=out)

def main(argv=None, root=Path('/'), out=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', nargs='?', default='status', choices=('status','plan','apply','undo'))
    parser.add_argument('--lang', choices=('pt','en'), default='pt')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    out = sys.stdout if out is None else out
    if args.command in ('apply','undo'):
        msg = ('Operacao bloqueada. Identidade exata do dispositivo/kernel nao validada; nenhuma alteracao.'
               if args.lang == 'pt' else 'Operation blocked. Exact device/kernel identity not reviewed; no changes.')
        print(json.dumps({'mode':'read-only','blocked':True,'message':msg}) if args.json else msg, file=out)
        return 2
    data = snapshot(root)
    data['plan'] = plan(data)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2), file=out)
    else:
        human(data, args.lang, args.command == 'plan', out)
    return 0

if __name__ == '__main__':
    sys.exit(main())
