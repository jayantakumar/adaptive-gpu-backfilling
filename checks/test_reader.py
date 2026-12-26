# SPDX-License-Identifier: MIT
"""Verify the tracked reading editions using only Python's standard library."""
from pathlib import Path
from html.parser import HTMLParser
from collections import Counter
import sys
import re
import base64
import json

root=Path(__file__).resolve().parents[1]


class Audit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=[]
        self.fragments=set()
        self.charts=[]
        self.meta={}
        self.counts=Counter()

    def handle_starttag(self, tag, attrs):
        attr=dict(attrs)
        self.counts[tag]+=1
        if 'id' in attr:
            self.ids.append(attr['id'])
        if tag=='a' and attr['href'].startswith('#'):
            self.fragments.add(attr['href'][1:])
        if tag=='img':
            assert attr['alt'] and attr['src'].startswith('data:image/png;base64,')
            self.charts.append(base64.b64decode(attr['src'].split(',',1)[1],validate=True))
        if tag=='script':
            assert 'src' not in attr
        if tag=='meta' and 'name' in attr:
            self.meta[attr['name']]=attr.get('content')


def audit(directory):
    page=(directory/'paper.html').read_text()
    md=(directory/'paper.md').read_text()
    data=Audit()
    data.feed(page)
    assert len(data.ids)==len(set(data.ids))
    assert not data.fragments-set(data.ids)
    assert all(f'equation-{i}' in data.ids for i in range(1,9))
    assert all(f'theorem-{i}' in data.ids for i in range(1,5))
    assert all(f'proposition-{i}' in data.ids for i in range(1,4))
    assert all(f'bib-b{i}' in data.ids for i in range(1,21))
    assert data.counts['table']==10 and data.counts['img']==3
    assert {'corollary-1','table-8','sec-model','sec-scope'} <= set(data.ids)
    assert 'Fourth revision' in page and 'Fourth revision' in md
    assert '12,378' in page and '19,126' in md
    assert data.counts['math']>=700 and not data.counts['merror']
    assert 'katex-error' not in page and '@@' not in page
    assert data.charts==[(directory/f'figures/{name}.png').read_bytes() for name in ['frontier','timing','validation']]
    assert 'Use of generative AI' in md and 'Use of generative AI' in page
    assert set(re.findall(r'\]\(#([-\w]+)\)',md))<=set(re.findall(r'<a name="([-\w]+)"',md))
    assert data.counts['math']==md.count(chr(96)*3+'math\n')+md.count('$'+chr(96))
    record=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', page,re.S)[1])
    assert record['author']['name']==data.meta['citation_author']=='Zeno Sama'
    assert record['license']=='https://creativecommons.org/licenses/by/4.0/'
    assert 'CC BY 4.0' in md and 'LICENSES/MIT.txt' in page
    assert record['headline']==data.meta['citation_title']==md.splitlines()[0][2:]
    assert record['url']==data.meta['citation_abstract_html_url']
    assert record['encoding']['contentUrl']==data.meta['citation_pdf_url']
    print(f"Reader verified. {len(data.ids)} unique anchors, {data.counts['math']} expressions, all tables, charts and citations.")


if __name__=='__main__':
    audit(Path(sys.argv[1]) if len(sys.argv)>1 else root)
