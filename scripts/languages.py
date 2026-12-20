"""Estimate project effort from GitHub source diffs. Only aggregate counts are retained."""
import collections
import concurrent.futures
import datetime
import json
import math
import pathlib
import subprocess
import time
import argparse

Path = pathlib.Path
OWNER = 'TusanWave'
LANG = dict(kt='Kotlin', kts='Kotlin', java='Java', js='JavaScript', cjs='JavaScript',
            mjs='JavaScript', jsx='JavaScript', ts='TypeScript', tsx='TypeScript', py='Python',
            m='Objective-C', mm='Objective-C++', c='C', cpp='C++', cs='C#', swift='Swift',
            html='HTML', css='CSS', sh='Shell', bash='Shell', zsh='Shell', ps1='PowerShell',
            go='Go', rs='Rust', sql='SQL', rb='Ruby', dart='Dart', vue='Vue', lua='Lua',
            gradle='Groovy', xaml='XAML', scss='SCSS', agsl='AGSL', php='PHP', pl='Perl')
CACHE = Path('cache')
CACHE.mkdir(exist_ok=True)


def api(path):
    for attempt in range(3):
        try:
            return json.loads(subprocess.check_output(['gh', 'api', path], timeout=90))
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def pages(path):
    sep = '&' if '?' in path else '?'
    for page in range(1, 101):
        rows = api(f'{path}{sep}per_page=100&page={page}')
        yield from rows
        if len(rows) < 100:
            return
    raise RuntimeError('Unexpected pagination limit')


def work_for_commit(item):
    repo, sha = item
    cache = CACHE / ('v2-' + sha)
    if cache.exists():
        return json.loads(cache.read_text())
    weights = collections.Counter()
    for page in range(1, 31):
        result = api(f'repos/{repo}/commits/{sha}?per_page=100&page={page}')
        files = result['files']
        for f in files:
            path = Path(f['filename'])
            if set(path.parts) & {'vendor', 'node_modules', 'generated', 'dist', 'build', 'third_party'}:
                continue
            if '.min.' in path.name or f['status'] == 'renamed':
                continue
            language = LANG.get(path.suffix[1:].lower())
            if path.suffix == '.inc' and path.parts[:1] == ('desktop',):
                language = 'Objective-C' if 'macos' in path.parts else ('C#' if 'installer' in path.parts else 'C')
            if language and f['changes']:
                weights[language] += f['additions'] + f['deletions'] * .5
        if len(files) < 100:
            break
    # A sublinear model limits the effect of bulk imports and formatting.
    size = sum(weights.values())
    minutes = min(240, 5 + 3 * math.sqrt(size)) if size else 0
    scale = sum(math.sqrt(v) for v in weights.values())
    values = {k: minutes * math.sqrt(v) / scale for k, v in weights.items()}
    cache.write_text(json.dumps(values))
    return values


def estimate(repos):
    unique = {}
    for repo in repos:
        name = repo['full_name']
        heads = {b['commit']['sha'] for b in pages(f'repos/{name}/branches')}
        def branch(head):
            file = CACHE / ('head-' + head)
            if file.exists():
                return json.loads(file.read_text())
            selected = []
            query = f'repos/{name}/commits?sha={head}&since=2026-12-01T00:00:00Z'
            for c in pages(query):
                author = c.get('author') or {}
                if len(c['parents']) > 1 or author.get('type') == 'Bot':
                    continue
                if author.get('login') != OWNER and not (
                    name == OWNER + '/GitHub-Brief-Kit' and
                    c['commit']['author']['name'] == 'GitHub Brief Kit contributors'
                ):
                    continue
                selected.append(c['sha'])
            file.write_text(json.dumps(selected))
            return selected

        for head in sorted(heads):
            for sha in branch(head):
                unique[sha] = name
    print(len(unique), 'unique non-merge commits', flush=True)
    total = collections.Counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for row in pool.map(work_for_commit, [(r, s) for s, r in unique.items()]):
            total.update(row)
    return {k: round(v) for k,v in total.items() if v >= .5}


if __name__ == '__main__':
    from card import render
    parser = argparse.ArgumentParser()
    parser.add_argument('--refresh-private', action='store_true',
                        help='Locally replace the private language totals using the owner account')
    args = parser.parse_args()
    if args.refresh_private:
        if api('user')['login'] != OWNER:
            raise RuntimeError('Run with the owner account')
        owned = pages('user/repos?affiliation=owner')
        private = [r for r in owned if r['private'] and r['owner']['login'] == OWNER]
        if not private:
            raise RuntimeError('No private projects visible, keeping baseline')
        baseline = estimate(private)
        Path('scripts/baseline.json').write_text(json.dumps(baseline, sort_keys=True) + '\n')
    repos = list(pages(f'users/{OWNER}/repos?type=owner'))
    public = [r for r in repos if not r['private']]
    assert public and all(r['owner']['login'] == OWNER for r in public)
    totals = collections.Counter(estimate(public))
    totals.update(json.loads(Path('scripts/baseline.json').read_text()))
    target = Path('assets/languages.svg')
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%d %b %Y · UTC')
    svg = render(totals, now)
    if not target.exists() or target.read_text().split('</desc>')[0] != svg.split('</desc>')[0]:
        target.write_text(svg)
    print('Estimated minutes:', dict(totals))
