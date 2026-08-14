# -*- coding: utf-8 -*-
"""
统计的活都在这：数代码行、认语言、找依赖文件、数 TODO
正则表达式写了好久，还是会有数不准的情况，先这样吧
"""
import os
import re
import json

# 扩展名 → 语言名（不认识的扩展名都算"其他"）
LANG_MAP = {
    'py': 'Python', 'js': 'JavaScript', 'mjs': 'JavaScript', 'cjs': 'JavaScript',
    'ts': 'TypeScript', 'tsx': 'TypeScript', 'jsx': 'JavaScript',
    'java': 'Java', 'c': 'C', 'h': 'C/C++ 头文件', 'cpp': 'C++', 'cc': 'C++',
    'cs': 'C#', 'go': 'Go', 'rs': 'Rust', 'rb': 'Ruby', 'php': 'PHP',
    'swift': 'Swift', 'kt': 'Kotlin', 'scala': 'Scala', 'lua': 'Lua',
    'sh': 'Shell', 'bash': 'Shell', 'bat': 'Batch', 'ps1': 'PowerShell',
    'html': 'HTML', 'htm': 'HTML', 'css': 'CSS', 'scss': 'SCSS', 'less': 'Less',
    'xml': 'XML', 'json': 'JSON', 'yaml': 'YAML', 'yml': 'YAML',
    'toml': 'TOML', 'ini': 'INI', 'cfg': 'INI', 'conf': 'INI',
    'md': 'Markdown', 'rst': 'reStructuredText', 'txt': '文本',
    'sql': 'SQL', 'vue': 'Vue', 'svelte': 'Svelte',
}

# 按语言的行分类规则
_COMMENT_LINE = {
    'Python': re.compile(r'^\s*#'),
    'JavaScript': re.compile(r'^\s*(//|/\*|\*)'),
    'TypeScript': re.compile(r'^\s*(//|/\*|\*)'),
    'Java': re.compile(r'^\s*(//|/\*|\*)'),
    'C': re.compile(r'^\s*(//|/\*|\*)'),
    'C++': re.compile(r'^\s*(//|/\*|\*)'),
    'C#': re.compile(r'^\s*(//|/\*|\*)'),
    'Go': re.compile(r'^\s*(//|/\*|\*)'),
    'Rust': re.compile(r'^\s*(//|/\*|\*)'),
    'PHP': re.compile(r'^\s*(//|/\*|\*|#)'),
    'Shell': re.compile(r'^\s*#'),
    'Batch': re.compile(r'^\s*(::|rem\s)'),
    'PowerShell': re.compile(r'^\s*#'),
    'Ruby': re.compile(r'^\s*#'),
    'Lua': re.compile(r'^\s*--'),
    'Swift': re.compile(r'^\s*(//|/\*|\*)'),
    'Kotlin': re.compile(r'^\s*(//|/\*|\*)'),
    'HTML': re.compile(r'^\s*<!--'),
    'XML': re.compile(r'^\s*<!--'),
    'CSS': re.compile(r'^\s*/\*|\*\s*$'),
    'SCSS': re.compile(r'^\s*(//|/\*|\*)'),
    'SQL': re.compile(r'^\s*--'),
    'INI': re.compile(r'^\s*[#;]'),
    'TOML': re.compile(r'^\s*#'),
}

# 函数/类定义粗估（按语言）
_FUNC_RE = {
    'Python': re.compile(r'^\s*(async\s+)?def\s+\w+'),
    'JavaScript': re.compile(r'^\s*(function\s+\w+|const\s+\w+\s*=\s*(async\s*)?\(|export\s+(default\s+)?(async\s+)?function)'),
    'TypeScript': re.compile(r'^\s*(function\s+\w+|const\s+\w+\s*=\s*(async\s*)?\(|export\s+(default\s+)?(async\s+)?function)'),
    'Go': re.compile(r'^\s*func\s+\w*'),
    'Rust': re.compile(r'^\s*(pub\s+)?fn\s+\w+'),
    'Java': re.compile(r'^\s*(public|private|protected|static)?\s*[\w<>\[\],\s]+\s\w+\s*\([^)]*\)\s*\{?$'),
    'C': re.compile(r'^\s*[\w\*]+\s+\w+\s*\([^)]*\)\s*\{?$'),
    'C++': re.compile(r'^\s*[\w\*]+\s+\w+\s*\([^)]*\)\s*\{?$'),
    'C#': re.compile(r'^\s*(public|private|protected|internal)?\s*(static\s+)?[\w<>\[\],\s]+\s+\w+\s*\([^)]*\)\s*\{?$'),
}
_CLASS_RE = {
    'Python': re.compile(r'^\s*class\s+\w+'),
    'JavaScript': re.compile(r'^\s*class\s+\w+'),
    'TypeScript': re.compile(r'^\s*class\s+\w+'),
    'Java': re.compile(r'^\s*(public\s+)?(abstract\s+)?class\s+\w+'),
    'C++': re.compile(r'^\s*class\s+\w+'),
    'C#': re.compile(r'^\s*(public|internal)\s+class\s+\w+'),
    'Go': re.compile(r'^\s*type\s+\w+\s+struct'),
    'Rust': re.compile(r'^\s*(pub\s+)?struct\s+\w+'),
}

# 依赖清单文件解析
_DEP_PARSERS = [
    ('requirements.txt', 'requirements', lambda path: _parse_req(path)),
    ('pyproject.toml', 'pyproject.toml', lambda path: _parse_pyproject(path)),
    ('package.json', 'package.json', lambda path: _parse_package_json(path)),
    ('go.mod', 'go.mod', lambda path: _parse_go_mod(path)),
    ('Cargo.toml', 'Cargo.toml', lambda path: _parse_cargo(path)),
]

_TODO_RE = re.compile(r'\b(TODO|FIXME|XXX|HACK)\b')


# ---------- 行统计 ----------

def classify_line(line, lang):
    """返回 (类别): 'code' | 'comment' | 'blank'"""
    if not line.strip():
        return 'blank'
    rx = _COMMENT_LINE.get(lang)
    if rx and rx.match(line):
        return 'comment'
    return 'code'


def count_lines(path, lang):
    """统计单个文件: {total, code, comment, blank, funcs, classes, todos}"""
    stat = {'total': 0, 'code': 0, 'comment': 0, 'blank': 0,
            'funcs': 0, 'classes': 0, 'todos': 0}
    func_re = _FUNC_RE.get(lang)
    class_re = _CLASS_RE.get(lang)
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                stat['total'] += 1
                kind = classify_line(line, lang)
                stat[kind] += 1
                if func_re and func_re.match(line):
                    stat['funcs'] += 1
                if class_re and class_re.match(line):
                    stat['classes'] += 1
                if _TODO_RE.search(line):
                    stat['todos'] += 1
    except OSError:
        pass
    return stat


# ---------- 依赖解析 ----------

def _parse_req(path):
    items = []
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith(('#', '-r', '--')):
                items.append(line.split('==', 1)[0].split('>=', 1)[0].split('~=', 1)[0].split('<', 1)[0].strip())
    return items


def _parse_pyproject(path):
    items, in_deps = [], False
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            s = line.strip()
            if s.startswith('dependencies'):
                in_deps = True
                continue
            if in_deps:
                if s.startswith('['):
                    break
                if s and not s.startswith('#'):
                    items.append(s.rstrip(',').strip())
    return items


def _parse_package_json(path):
    items = []
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            data = json.load(f)
        for key in ('dependencies', 'devDependencies'):
            items.extend(f"{k} {v}" for k, v in data.get(key, {}).items())
    except (json.JSONDecodeError, OSError):
        pass
    return items


def _parse_go_mod(path):
    items = []
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            s = line.strip()
            if s.startswith(('require', '\t')):
                parts = s.split()
                if len(parts) >= 2:
                    items.append(parts[-2 if parts[0] == 'require' else -2])
    return [i for i in items if i][:50]


def _parse_cargo(path):
    items, in_deps = [], False
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            s = line.strip()
            if s.startswith('[dependencies'):
                in_deps = True
                continue
            if in_deps:
                if s.startswith('['):
                    break
                if s and '=' in s and not s.startswith('#'):
                    items.append(s.split('=')[0].strip().strip('"'))
    return items


def parse_dependencies(root):
    """在项目根目录查找常见依赖清单文件，返回 [{file, items}]"""
    results = []
    for fname, label, parser in _DEP_PARSERS:
        path = os.path.join(root, fname)
        if os.path.isfile(path):
            items = parser(path)
            if items:
                results.append({'file': label, 'items': items})
    return results


# ---------- 聚合 ----------

def compute_stats(root, files):
    """对扫描结果做全项目统计"""
    # 每文件统计
    per_file = []
    lang_files = {}
    lang_lines = {}
    lang_code = {}
    total = {'total': 0, 'code': 0, 'comment': 0, 'blank': 0,
             'funcs': 0, 'classes': 0, 'todos': 0}
    size_total = 0

    skipped_large = 0
    for f in files:
        lang = LANG_MAP.get(f['ext'], '其他')
        size_total += f['size']
        if f['size'] > 1024 * 1024:  # 超过 1MB 不逐行统计（二进制/大文件）
            skipped_large += 1
            st = {'total': 0, 'code': 0, 'comment': 0, 'blank': 0,
                  'funcs': 0, 'classes': 0, 'todos': 0}
        else:
            st = count_lines(os.path.join(root, f['path']), lang)
        f['lang'] = lang
        f['lines'] = st['total']
        f['code_lines'] = st['code']
        per_file.append({**f, 'stat': st})

        lang_files[lang] = lang_files.get(lang, 0) + 1
        lang_lines[lang] = lang_lines.get(lang, 0) + st['total']
        lang_code[lang] = lang_code.get(lang, 0) + st['code']
        for k in total:
            total[k] += st[k]

    # 语言分布（按代码行降序）
    languages = sorted(
        ({'name': k, 'files': lang_files[k], 'lines': lang_lines[k],
          'code': lang_code[k],
          'pct': lang_lines[k] / total['total'] * 100 if total['total'] else 0}
         for k in lang_files),
        key=lambda x: -x['lines'])

    # 最大文件 TOP15（按行数，路径统一 '/' 分隔符）
    top_files = sorted(
        ({'path': f['path'].replace(os.sep, '/'), 'lines': f['lines'],
          'code': f['code_lines'], 'lang': f['lang'], 'size': f['size']} for f in per_file),
        key=lambda x: -x['lines'])[:15]

    # 目录统计（按行数降序 TOP10，统一 '/' 分隔符）
    dir_agg = {}
    for f in per_file:
        d = os.path.dirname(f['path']).replace(os.sep, '/') or '.'
        a = dir_agg.setdefault(d, {'files': 0, 'lines': 0})
        a['files'] += 1
        a['lines'] += f['lines']
    top_dirs = sorted(({'dir': k, **v} for k, v in dir_agg.items()),
                      key=lambda x: -x['lines'])[:10]

    return {
        'files': len(files),
        'skipped_large': skipped_large,
        'size_mb': size_total / 1024 / 1024,
        'total_lines': total['total'],
        'code_lines': total['code'],
        'comment_lines': total['comment'],
        'blank_lines': total['blank'],
        'comment_rate': total['comment'] / total['total'] * 100 if total['total'] else 0,
        'funcs': total['funcs'],
        'classes': total['classes'],
        'todos': total['todos'],
        'languages': languages,
        'top_files': top_files,
        'top_dirs': top_dirs,
        'deps': parse_dependencies(root),
    }
