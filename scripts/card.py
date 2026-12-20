"""Render a self-contained language table for GitHub's image proxy."""
from html import escape

COLORS = {
    'Kotlin': '#b59aff', 'JavaScript': '#f5da6a', 'Python': '#66bdff',
    'PowerShell': '#64e7cc', 'Objective-C': '#64cfff', 'Java': '#ffb879',
    'HTML': '#fc906e', 'CSS': '#dd97ef', 'C#': '#a2e29c', 'C': '#b1c6d7',
    'Shell': '#a0d8a4', 'Groovy': '#78d5e6', 'XAML': '#fa97b5'
}


def duration(minutes):
    h, m = divmod(minutes, 60)
    return f'{h}h {m:02d}m' if h else f'{m}m'


def render(data, date):
    rows = sorted(data.items(), key=lambda x: (-x[1], x[0]))
    total = sum(data.values())
    if total <= 0:
        raise ValueError('Empty source data')
    height = 158 + len(rows) * 42
    desc = ', '.join(f'{name} {duration(n)}' for name, n in rows)
    parts = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 {height}" width="800" height="{height}" role="img">
<title>Estimated development time by language</title>
<desc>{escape(desc)}</desc>
<rect x="1" y="1" width="798" height="{height-2}" rx="16" fill="#0e161f" stroke="#30424e"/>
<g font-family="system-ui,-apple-system,Segoe UI,sans-serif" fill="#edf5fd">
<text x="30" y="43" font-size="24" font-weight="650">Language activity</text>
<text x="770" y="42" text-anchor="end" font-size="17" fill="#83efce">≈ {duration(total)} total</text>
<text x="30" y="70" font-size="16" fill="#a5b8ca">Estimated from source changes · Since Dec 2026</text>
<text x="770" y="70" text-anchor="end" font-size="16" fill="#a5b8ca">{date}</text>''']
    x = 30
    for name, n in rows:
        width = n / total * 740
        color = COLORS.get(name, '#7fded2')
        parts.append(f'<rect x="{x:.2f}" y="91" width="{width:.2f}" height="10" fill="{color}"/>')
        x += width
    for i, (name, n) in enumerate(rows):
        y = 142 + i * 42
        share = f"{n / total:.1%}" if n / total >= .001 else "&lt;0.1%"
        color = COLORS.get(name, '#7fded2')
        width = max(2, n / total * 334)
        parts.append(f'''<g font-size="19">
<circle cx="37" cy="{y-7}" r="5" fill="{color}"/>
<text x="56" y="{y}" font-weight="550">{escape(name)}</text>
<rect x="214" y="{y-12}" width="334" height="9" rx="4.5" fill="#23313d"/>
<rect x="214" y="{y-12}" width="{width:.2f}" height="9" rx="4.5" fill="{color}"/>
<g font-family="SFMono-Regular,Consolas,monospace" text-anchor="end" font-size="18">
<text x="670" y="{y}">{duration(n)}</text>
<text x="770" y="{y}" fill="#a5b8ca">{share}</text></g></g>''')
    parts.append('</g></svg>')
    return '\n'.join(parts) + '\n'
