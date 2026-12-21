"""Render the public GitHub calendar as a self-contained animated SVG."""
from collections import Counter
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
import re


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.counts = {}
        self.tip = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'td' and 'data-date' in a:
            self.days[a['id']] = (date.fromisoformat(a['data-date']), int(a['data-level']))
        if tag == 'tool-tip':
            self.tip = a.get('for')

    def handle_endtag(self, tag):
        if tag == 'tool-tip':
            self.tip = None

    def handle_data(self, text):
        m = re.match(r'\s*(No|[\d,]+) contributions? on ', text)
        if self.tip and m:
            self.counts[self.tip] = int(m[1].replace(',', '')) if m[1] != 'No' else 0


cal = Calendar()
req = Request('https://github.com/users/SaifDevAI/contributions',
              headers={'User-Agent': 'SaifDevAI-profile', 'Accept-Language': 'en-US'})
with urlopen(req, timeout=30) as response:
    cal.feed(response.read().decode())
days = sorted((day, level, cal.counts[key]) for key, (day, level) in cal.days.items())
start, end = days[0][0], days[-1][0]
assert 365 <= len(days) <= 371 and (end-start).days == len(days)-1
assert all((level > 0) == (n > 0) for _, level, n in days)
months = Counter()
for day, _, n in days:
    months[day.strftime('%b %y')] += n
total = sum(months.values())
active = sum(n > 0 for _, _, n in days)
best = max(n for _, _, n in days)
print(start, end, total, active, best)
colors = ['#272742','#54417f','#9273db','#e78fc8','#64eed7']
svg = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="432" viewBox="0 0 1000 432">
<title>{total} contributions across {active} days from {start} to {end}</title>
<style>
text{{font-family:Arial,sans-serif;fill:#eceaff}}
.small{{font:14px monospace;fill:#bbb8da}}
.num{{font-size:32px;font-weight:bold}}
.trail{{transform:translateX(-160px)}}
@media (prefers-reduced-motion:no-preference){{
.trail{{animation:scan 14s linear infinite}}
.bar{{transform-box:fill-box;transform-origin:bottom;animation:grow 14s ease-out infinite}}
@keyframes scan{{from{{transform:translateX(-160px)}}to{{transform:translateX(1010px)}}}}
@keyframes grow{{0%{{transform:scaleY(.05)}}8%,100%{{transform:scaleY(1)}}}}
}}
</style>
<defs>
<linearGradient id="night" x2="1" y2=".5"><stop stop-color="#0C1021"/><stop offset="1" stop-color="#24163D"/></linearGradient>
<linearGradient id="glow"><stop stop-color="#6afce0" stop-opacity="0"/><stop offset="1" stop-color="#6afce0" stop-opacity=".22"/></linearGradient>
<clipPath id="grid"><rect x="70" y="118" width="901" height="119"/></clipPath>
</defs>
<rect width="1000" height="432" rx="20" fill="url(#night)"/>"""]
add = svg.append
for x, value, label in [(32,total,'contributions'),(342,active,'active days'),(596,best,'best day')]:
    add(f'<text x="{x}" y="55" class="num">{value:,}</text><text x="{x+len(format(value,","))*19+12}" y="54" class="small">{label}</text>')
add(f'<text x="966" y="53" text-anchor="end" class="small">{end:%d %b %Y}</text>')
for row, label in [(1,'Mon'),(3,'Wed'),(5,'Fri')]:
    add(f'<text x="24" y="{130+row*17}" class="small">{label}</text>')
last = -60
for i,(day,level,n) in enumerate(days):
    x,y = 70+i//7*17,118+i%7*17
    if day.day <= 7 and i%7 == 0 and x-last > 52 and x < 940:
        add(f'<text x="{x}" y="104" class="small">{day:%b}</text>')
        last=x
    add(f'<rect x="{x}" y="{y}" width="14" height="14" rx="4" fill="{colors[level]}"/>')
add('<g clip-path="url(#grid)"><g class="trail"><rect x="0" y="118" width="122" height="119" fill="url(#glow)"/><rect x="122" y="118" width="2" height="119" fill="#93ffed"/></g></g>')
add('<text x="32" y="277" class="small">CONTRIBUTIONS BY MONTH</text><text x="966" y="277" text-anchor="end" class="small">First and last months may be partial</text>')
for i,(month,n) in enumerate(months.items()):
    x=round(32+(i+.5)*936/len(months))
    h=max(2,round(72*n/max(1,max(months.values()))))
    color = '#64eed7' if n==max(months.values()) else '#b19aef' if n else '#545071'
    add(f'<rect class="bar" style="animation-delay:{i*.1:.1f}s" x="{x-20}" y="{382-h}" width="40" height="{h}" rx="{min(5,h//2)}" fill="{color}"/>')
    add(f'<text x="{x}" y="{373-h}" text-anchor="middle" font-size="14">{n}</text><text x="{x}" y="406" text-anchor="middle" class="small">{month}</text>')
add('</svg>')
Path('activity.svg').write_text('\n'.join(svg)+'\n', encoding='utf-8')
