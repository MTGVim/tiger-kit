"""Validate the declared comparison columns in static HTML and rendered pages."""
from html.parser import HTMLParser
import json
from math import isfinite
import re

from comparison_table import HUES, LEGACY_PALETTE, colored, rank_bands


def load_spec(path):
    spec = json.loads(path.read_text(encoding='utf-8'))
    tables = spec.get('tables') if isinstance(spec, dict) else None
    if not isinstance(tables, list) or not tables:
        raise ValueError('comparison spec needs a nonempty tables array')
    expected = {}
    for table in tables:
        if not isinstance(table, dict) or set(table) != {'id', 'columns'}:
            raise ValueError('comparison table needs id and columns')
        name, columns = table['id'], table['columns']
        if not isinstance(name, str) or not name.strip() or name in expected:
            raise ValueError('comparison table needs a unique nonempty id')
        if not isinstance(columns, list) or not columns:
            raise ValueError(f'{name}: expected a nonempty columns array')
        expected[name] = {}
        for column in columns:
            if not isinstance(column, dict) or set(column) != {'index', 'higher_is_better', 'values'}:
                raise ValueError(f'{name}: expected index, higher_is_better and values')
            index, higher, values = column['index'], column['higher_is_better'], column['values']
            if type(index) is not int or index < 0 or index in expected[name] or type(higher) is not bool:
                raise ValueError(f'{name}: expected a unique nonnegative column index and boolean higher_is_better')
            if not isinstance(values, list) or not values or not all(
                v is None or type(v) is int or (type(v) is float and isfinite(v)) for v in values
            ):
                raise ValueError(f'{name}[{index}]: expected a nonempty array of numbers or null')
            bands = rank_bands(values, higher_is_better=higher)
            expected[name][index] = [bands.get(v) for v in values]
    return expected


class ComparisonParser(HTMLParser):
    def __init__(self, expected):
        super().__init__()
        self.expected = expected
        self.seen = set()
        self.errors = []
        self.name = None
        self.inert = 0
        self.depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'template':
            self.inert += 1
        if self.inert:
            return
        if tag == 'table':
            if self.name:
                self.depth += 1
            elif attrs.get('id') in self.expected:
                self.name = attrs['id']
                if self.name in self.seen:
                    self.errors.append(f'{self.name}: duplicate comparison table')
                self.section = self.cell = None
                self.row = self.col = -1
                self.legend = []
                self.legend_bands = set()
            return
        if not self.name or self.depth:
            return
        if tag in ('caption', 'thead', 'tbody', 'tfoot'):
            self.section = tag
        if self.section == 'caption' and tag == 'span':
            self.legend_bands.add(attrs.get('data-band'))
        if self.section in ('caption', 'thead', 'tfoot'):
            return
        if tag == 'tr':
            self.row += 1
            self.col = -1
            self.cell = None
        if tag in ('td', 'th'):
            self.col += 1
            self.cell = None
            bands = self.expected[self.name].get(self.col)
            if bands and 0 <= self.row < len(bands):
                self.cell = (self.name, self.row, self.col)
                if tag == 'td':
                    self.seen.add(self.cell)
                self.marked = False
        if self.cell:
            rank = 'tk-ot-rank' in (attrs.get('class') or '').split()
            hues = re.findall(r'(?:^|;)\s*--tk-ot-hue\s*:\s*([^;]*)', attrs.get('style') or '')
            if rank or 'data-band' in attrs or hues:
                band = self.expected[self.name][self.col][self.row]
                if (self.marked or tag not in ('span', 'td') or band is None or not rank
                        or attrs.get('data-band') != str(band) or [h.strip() for h in hues] != [str(HUES[band])]):
                    self.errors.append(f'{self.cell}: incorrect comparison rank, expected {band}')
                self.marked = True

    def handle_data(self, data):
        if self.name and not self.inert and not self.depth and self.section == 'caption':
            self.legend.append(data)

    def handle_endtag(self, tag):
        if tag == 'template' and self.inert:
            self.inert -= 1
        if self.inert or not self.name:
            return
        if self.depth:
            if tag == 'table':
                self.depth -= 1
            return
        if tag == self.section:
            self.section = None
        if tag in ('td', 'th', 'tr'):
            if self.cell and not self.marked and self.expected[self.name][self.col][self.row] is not None:
                self.errors.append(f'{self.cell}: missing comparison rank')
            self.cell = None
        if tag == 'table':
            if not {'0', '9'} <= self.legend_bands and not all(word in ''.join(self.legend) for word in ('초록', '빨강')):
                self.errors.append(f'{self.name}: missing comparison legend in caption')
            for col, bands in self.expected[self.name].items():
                if self.row + 1 != len(bands):
                    self.errors.append(f'{self.name}[{col}]: expected {len(bands)} body rows, found {self.row + 1}')
            self.seen.add(self.name)
            self.name = None


def static_errors(text, expected):
    parser = ComparisonParser(expected)
    parser.feed(text)
    parser.close()
    for name, columns in expected.items():
        if name not in parser.seen:
            parser.errors.append(f'missing comparison table: {name}')
            continue
        for col, bands in columns.items():
            for row in range(len(bands)):
                if (name, row, col) not in parser.seen:
                    parser.errors.append(f'{name}: missing td at row {row}, column {col}')
    return parser.errors


def browser_runtime(runtime, expected):
    palette = LEGACY_PALETTE + ''.join(colored('span', str(i), i) for i in range(len(HUES)))
    return ('() => { const view = (' + runtime + ')(); const tables = ' + json.dumps(list(expected.items()))
            + '; const palette = ' + json.dumps(palette) + ';' + BROWSER_CHECK + 'return view; }')


BROWSER_CHECK = r'''
  const theme = document.documentElement.dataset.theme;
  view.comparison_theme = ['dark','light'].includes(theme) ? theme :
    (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
  const frame = document.createElement('iframe');
  frame.hidden = true;
  document.body.append(frame);
  try {
    const ref = frame.contentDocument;
    ref.documentElement.dataset.theme = view.comparison_theme;
    ref.body.innerHTML = palette;
    const colors = [...ref.querySelectorAll('span')].map(el => getComputedStyle(el).color);
    if (colors.length !== 10 || new Set(colors).size !== 10)
      throw Error('comparison palette could not be computed');
    const visible = el => el?.checkVisibility({checkOpacity:true,checkVisibilityCSS:true});
    for (const [id, columns] of tables) {
      const table = document.getElementById(id);
      const legend = table?.caption;
      const ends = [0, 9].map(b => legend?.querySelector('span[data-band="' + b + '"]'));
      if (!visible(legend) || (ends.some(Boolean)
          ? !ends.every((el, i) => visible(el) && el.innerText.trim() && getComputedStyle(el).color === colors[i * 9])
          : !['초록','빨강'].every(word => legend.innerText.includes(word))))
        view.errors.push(id + ': comparison legend missing or incorrect');
      const rows = [...(table?.tBodies || [])].flatMap(body => [...body.rows]);
      for (const [col, bands] of Object.entries(columns)) {
        if (rows.length !== bands.length) view.errors.push(id + ': comparison row count changed');
        bands.forEach((band, row) => {
          const cell = rows[row]?.cells[col];
          const marker = '.tk-ot-rank[data-band]';
          const target = cell?.matches(marker) ? cell : cell?.querySelector(marker);
          const label = id + '[' + row + ',' + col + ']';
          if (cell?.tagName !== 'TD' || !visible(cell) ||
              (band === null ? target : !visible(target) || target.dataset.band !== String(band))) {
            view.errors.push(label + ': comparison cell or rank not verifiable');
            return;
          }
          const text = document.createTreeWalker(cell, NodeFilter.SHOW_TEXT);
          let checked = false;
          for (let part; (part = text.nextNode());) {
            if (!part.data.trim() || !visible(part.parentElement)) continue;
            if (target && !target.contains(part)) {
              view.errors.push(label + ': text outside comparison rank');
              continue;
            }
            checked = true;
            const color = getComputedStyle(part.parentElement).color;
            if (band === null ? colors.includes(color) : color !== colors[band])
              view.errors.push(label + ': unexpected comparison color ' + color + ', expected ' + (colors[band] || 'neutral'));
          }
          if (!checked) view.errors.push(label + ': no visible comparison text');
        });
      }
    }
  } finally {
    frame.remove();
  }
'''
