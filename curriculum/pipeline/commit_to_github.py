#!/usr/bin/env python3
"""One commit with several files under curriculum/ on cmstreh/poker-solves main (git data API via gh).
usage: commit_to_github.py "message" local_path[:repo_subpath] ..."""
import subprocess, json, sys, base64, os, tempfile
REPO, BR, PREFIX = 'cmstreh/poker-solves', 'main', 'curriculum/'
def api(path, method='GET', body=None):
    cmd = ['gh', 'api', '-X', method, f'repos/{REPO}/{path}']
    if body is not None:
        with tempfile.NamedTemporaryFile('w', delete=False, suffix='.json') as f: json.dump(body, f)
        cmd += ['--input', f.name]
    return json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout)
msg, specs = sys.argv[1], sys.argv[2:]
head = api(f'git/ref/heads/{BR}')['object']['sha']
base_tree = api(f'git/commits/{head}')['tree']['sha']
tree = []
for s in specs:
    local, _, sub = s.partition(':'); sub = sub or local
    assert not sub.startswith('/') and '..' not in sub
    blob = api('git/blobs', 'POST', {'content': base64.b64encode(open(local, 'rb').read()).decode(), 'encoding': 'base64'})['sha']
    tree.append({'path': PREFIX + sub, 'mode': '100644', 'type': 'blob', 'sha': blob})
new_tree = api('git/trees', 'POST', {'base_tree': base_tree, 'tree': tree})['sha']
commit = api('git/commits', 'POST', {'message': msg, 'tree': new_tree, 'parents': [head]})['sha']
api(f'git/refs/heads/{BR}', 'PATCH', {'sha': commit, 'force': False})
print(f'https://github.com/{REPO}/commit/{commit}')
