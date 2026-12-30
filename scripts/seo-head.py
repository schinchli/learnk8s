#!/usr/bin/env python3
"""Add canonical, description, Open Graph and JSON-LD to every page, plus a
no-JavaScript outline for the animated labs. Safe to re-run: it replaces its
own block. Run from the repo root: python3 scripts/seo-head.py"""
import glob, html, json, re

ORIGIN = 'https://schinchli.github.io'
BASE = ORIGIN + '/learnk8s/'
START, END = '<!-- seo:start -->', '<!-- seo:end -->'
# Pages with no description of their own and no LAB_CONFIG to derive one from.
DESCRIPTIONS = {
    'lab-1-deploying-pods/animated-commands.html': 'Watch kubectl commands run against an animated Kubernetes cluster: namespaces, pods, services, deployments, rolling updates, crash recovery and scaling.',
    'lab-1-deploying-pods/cluster-explained.html': 'A labelled cluster diagram explaining control plane, namespaces, nodes, pods, deployments, StatefulSets and Services.',
    'lab-1-deploying-pods/deep-dive.html': 'What each Kubernetes component stores, where and why, including Secrets, how pods consume them and the storage path.',
    'lab-1-deploying-pods/visual-concepts.html': 'Animated explanations of the Kubernetes Secrets security ladder, scaling from 1 to 6 pods and zero-downtime rolling updates.',
}
esc = lambda s: html.escape(s, quote=True)
unjs = lambda s: s.replace("\\'", "'")

for path in sorted(glob.glob('**/*.html', recursive=True)):
    if path == 'index.html' or path.startswith('api/'):
        continue  # redirect stub and the API demo page
    s = open(path, encoding='utf-8').read()
    s = re.sub(re.escape(START) + '.*?' + re.escape(END) + r'\n?', '', s, flags=re.S)
    head = s[:s.index('</head>')]
    title = html.unescape(re.search(r'<title>(.*?)</title>', head, re.S).group(1).strip())
    cfg = re.search(r"LAB_CONFIG=\{.*?title:'((?:[^'\\]|\\.)*)',subtitle:'((?:[^'\\]|\\.)*)'", s)
    own = re.search(r'<meta name="description" content="([^"]*)"', head)
    desc = html.unescape(own.group(1)) if own else (f'{unjs(cfg.group(1))}: {unjs(cfg.group(2))}.' if cfg else DESCRIPTIONS[path])
    url = BASE + path
    kind = 'Flashcards' if path.startswith('course-flashcards/') else 'Animated lab'
    ld = {'@context': 'https://schema.org', '@type': 'LearningResource', 'name': title, 'description': desc, 'url': url,
          'inLanguage': 'en', 'learningResourceType': kind,
          'author': {'@type': 'Person', '@id': ORIGIN + '/#person', 'name': 'Shashank Chinchli', 'url': ORIGIN + '/'}}
    tags = [f'<link rel="canonical" href="{url}">', '<meta name="author" content="Shashank Chinchli">']
    if not own:
        tags.append(f'<meta name="description" content="{esc(desc)}">')
    for prop, val in (('og:type', 'website'), ('og:title', title), ('og:description', desc)):
        if f'property="{prop}"' not in head:
            tags.append(f'<meta property="{prop}" content="{esc(val)}">')
    tags += [f'<meta property="og:url" content="{url}">',
             '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('</', '<\\/') + '</script>']
    s = s.replace('</head>', START + '\n' + '\n'.join(tags) + '\n' + END + '\n</head>', 1)
    if cfg and '<h1' not in s:  # the lab is drawn by JavaScript: give no-JS readers and crawlers its outline
        steps = [unjs(m) for m in re.findall(r"\{section:'(?:[^'\\]|\\.)*',title:'((?:[^'\\]|\\.)*)'", s)]
        outline = (f'{START}<noscript><h1>{esc(unjs(cfg.group(1)))}</h1><p>{esc(unjs(cfg.group(2)))}</p><ol>'
                   + ''.join(f'<li>{esc(t)}</li>' for t in steps) + f'</ol><p>By <a href="{ORIGIN}/">Shashank Chinchli</a>.</p></noscript>{END}\n')
        s = re.sub(r'(<body[^>]*>\n?)', lambda m: m.group(1) + outline, s, count=1)
    open(path, 'w', encoding='utf-8').write(s)
    print(path, len(desc))
