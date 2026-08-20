# -*- coding: utf-8 -*-
"""
把项目文件夹逛一遍，收集有哪些文件
一开始没想到要跳过 node_modules 这种文件夹，结果数出来的行数吓死人
"""
import os
from collections import defaultdict

# 这些目录一般不统计（网上学来的，照着写）
DEFAULT_IGNORE_DIRS = {
    '.git', '.svn', '.hg', '__pycache__', 'node_modules', 'venv', '.venv',
    'dist', 'build', '.idea', '.vscode', '.claude', '.mypy_cache',
    '.pytest_cache', 'target', '.next', 'out', 'vendor',
    'output', 'coverage', '.cache',  # 生成物和缓存目录，不算项目代码
}

# 这些文件也不统计（图片啊压缩包啊什么的）
DEFAULT_IGNORE_FILES = {
    '.DS_Store', 'Thumbs.db', '*.pyc', '*.pyo', '*.so', '*.dll', '*.exe',
    '*.class', '*.o', '*.obj', '*.png', '*.jpg', '*.jpeg', '*.gif', '*.ico',
    '*.pdf', '*.zip', '*.rar', '*.7z', '*.tar', '*.gz', '*.woff', '*.woff2',
    '*.ttf', '*.lock',
}

# 超过 1MB 的文件就不数行数了，太慢而且基本都是数据文件
MAX_FILE_SIZE = 1024 * 1024


def _ignored(name, is_dir, ignore_dirs, ignore_files):
    if is_dir:
        return name in ignore_dirs
    for pat in ignore_files:
        if pat.startswith('*'):
            if name.endswith(pat[1:]):
                return True
        elif name == pat:
            return True
    return False


def scan(root, ignore_dirs=None, ignore_files=None):
    """
    递归扫描项目目录。
    返回 (files, tree)：
      files: [{path, name, ext, size}...] 相对路径清单（仅文件）
      tree: 目录树字符串（含各目录文件数）
    """
    ignore_dirs = ignore_dirs or DEFAULT_IGNORE_DIRS
    ignore_files = ignore_files or DEFAULT_IGNORE_FILES
    root = os.path.abspath(root)
    if not os.path.isdir(root):
        raise NotADirectoryError(f"不是有效目录: {root}")

    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        # 过滤忽略目录（就地修改 dirnames 阻止下钻）
        dirnames[:] = [d for d in dirnames if not _ignored(d, True, ignore_dirs, ignore_files)]
        for fn in sorted(filenames):
            if _ignored(fn, False, ignore_dirs, ignore_files):
                continue
            full = os.path.join(dirpath, fn)
            try:
                size = os.path.getsize(full)
            except OSError:
                continue
            rel = os.path.relpath(full, root)
            ext = os.path.splitext(fn)[1].lstrip('.').lower()
            files.append({'path': rel, 'name': fn, 'ext': ext, 'size': size})

    files.sort(key=lambda f: f['path'])
    tree = build_tree(files)
    return files, tree


def build_tree(files, max_depth=3, max_children=15):
    """根据文件相对路径生成目录树字符串（每目录标注文件数）。
    简化渲染：每层最多显示 max_children 个条目，深度不超过 max_depth。
    内部统一使用 '/' 作为路径分隔符（与平台无关）。"""
    # 所有目录路径集合
    dirs = set()
    # 目录 → 直接文件列表
    files_in = defaultdict(list)
    for f in files:
        parts = f['path'].replace(os.sep, '/').split('/')
        for i in range(1, len(parts)):
            dirs.add('/'.join(parts[:i]))
        d = '/'.join(parts[:-1]) if len(parts) > 1 else '.'
        files_in[d].append(parts[-1])

    lines = []

    def render(d, prefix, depth):
        if depth > max_depth:
            return
        base = '' if d == '.' else d + '/'
        # 直接子目录 = 目录集合中前缀为 "d/" 的路径的第一段
        subs = sorted({p[len(base):].split('/')[0] for p in dirs
                       if p.startswith(base) and len(p) > len(base)})
        files_here = sorted(files_in.get(d, []))
        label = "根目录" if d == '.' else f"{d.split('/')[-1]}/"
        lines.append(f"{prefix}{label}  ({len(files_here)} 个文件)"
                     if files_here else f"{prefix}{label}")
        if depth >= max_depth:
            lines.append(f"{prefix}  └─ …")
            return
        for sub in subs[:max_children]:
            render(base + sub, prefix + '  ', depth + 1)
        for name in files_here[:10]:
            lines.append(f"{prefix}  ├─ {name}")
        if len(files_here) > 10 or len(subs) > max_children:
            lines.append(f"{prefix}  └─ … 共 {len(files_here) + len(subs)} 个子项")

    render('.', '', 0)
    return '\n'.join(lines)
