#!/usr/bin/env python3
"""Push the built site to GitHub via the Trees API (stable for large payloads)."""
import base64
import json
import os
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
TOKEN = os.environ['GH_TOKEN']
REPO = 'chenjiyong-2026/hualv-travel'
API = 'https://api.github.com'
UA = 'HualvDeployer/1.0'


def req(method, path, payload=None, raw=False, tries=3):
    last = None
    for i in range(tries):
        try:
            url = API + path
            data = None if payload is None else json.dumps(payload).encode()
            r = urllib.request.Request(url, data=data, method=method, headers={
                'Authorization': 'Bearer ' + TOKEN,
                'Accept': 'application/vnd.github+json',
                'User-Agent': UA,
                'Content-Type': 'application/json',
            })
            with urllib.request.urlopen(r, timeout=120) as resp:
                body = resp.read()
                return json.loads(body) if body and not raw else (body, resp.status)
        except urllib.error.HTTPError as ex:
            body = ex.read()
            try:
                err = json.loads(body)
            except Exception:
                err = {'message': body[:200].decode(errors='replace')}
            # 409/422 may be transient tree conflicts; retry a couple times
            last = err
            time.sleep(2 * (i + 1))
        except Exception as ex:
            last = {'message': str(ex)}
            time.sleep(2 * (i + 1))
    raise RuntimeError('%s %s failed: %s' % (method, path, last))


def collect_files():
    out = []
    skip_dirs = {'.git'}
    for p in sorted(ROOT.rglob('*')):
        if p.is_file():
            rel = p.relative_to(ROOT).as_posix()
            if any(rel.startswith(d + '/') for d in skip_dirs):
                continue
            if rel.endswith('.DS_Store'):
                continue
            out.append((rel, p))
    return out


def main():
    files = collect_files()
    print('files to push:', len(files))
    ref = req('GET', '/repos/%s/git/ref/heads/main' % REPO)
    base_commit = ref['object']['sha']
    commit = req('GET', '/repos/%s/git/commits/%s' % (REPO, base_commit))
    base_tree = commit['tree']['sha']

    entries = []
    for rel, p in files:
        blob = base64.b64encode(p.read_bytes()).decode()
        r = req('POST', '/repos/%s/git/blobs' % REPO,
                {'content': blob, 'encoding': 'base64'})
        entries.append({'path': rel, 'mode': '100644', 'type': 'blob', 'sha': r['sha']})
        print('  blob %-42s %7.1f KB' % (rel, p.stat().st_size / 1024))

    tree = req('POST', '/repos/%s/git/trees' % REPO,
               {'base_tree': base_tree, 'tree': entries})
    new_commit = req('POST', '/repos/%s/git/commits' % REPO, {
        'message': 'feat: 14 real Wikimedia photos inlined, photo cards refined',
        'tree': tree['sha'], 'parents': [base_commit]})
    req('PATCH', '/repos/%s/git/refs/heads/main' % REPO,
        {'sha': new_commit['sha'], 'force': False})
    print('pushed commit', new_commit['sha'][:10], 'with', len(entries), 'files')


if __name__ == '__main__':
    main()
