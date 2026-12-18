"""Counsellor briefing PDF. One education category and one semester."""

from datetime import datetime

from fpdf import FPDF

from services.semester_report import MIN_INTERPRET, MIN_STAGE, semester_report
from utils.semester import _KL

# shortcut: Helvetica is latin-1, so an em dash is printed as "-", upgrade with a Unicode font.
_DASH = '-'

PRIMARY = (112, 65, 199)
LILAC = (243, 239, 249)
INK = (38, 51, 72)
LOW = (67, 132, 106)
MOD = (194, 138, 54)
HIGH = (196, 94, 94)
MUTED = (90, 96, 110)
RULE = (226, 220, 236)
TRACK = (236, 232, 242)
LOW_BAND = (232, 243, 237)
MOD_BAND = (248, 241, 226)
HIGH_BAND = (248, 233, 233)
_STABLE_HOURS = {'7 h', '8 h', '9 h'}
_LIKERT = (LOW, (107, 158, 132), MOD, HIGH)


def _text(value) -> str:
    if value is None:
        return _DASH
    text = str(value)
    for src, dst in (
        ('\u2019', "'"),
        ('\u2018', "'"),
        ('\u201c', '"'),
        ('\u201d', '"'),
        ('\u2013', '-'),
        ('\u2014', '-'),
    ):
        text = text.replace(src, dst)
    return text.encode('latin-1', 'replace').decode('latin-1')


def _num(value, digits=1) -> str:
    if value is None:
        return _DASH
    return f'{value:.{digits}f}'


def _pct(value) -> str:
    if value is None:
        return _DASH
    return f'{value}%'


def _signed(value, digits=1) -> str:
    if value is None:
        return _DASH
    text = f'{value:.{digits}f}'
    return f'+{text}' if value > 0 else text


def _share(count, total) -> str:
    if not total:
        return _DASH
    return f'{round(100.0 * count / total, 1)}%'


class _BriefingPDF(FPDF):
    def __init__(self, title: str, subtitle: str):
        super().__init__(format='A4')
        self._title = title
        self._subtitle = subtitle
        self.set_margins(14, 12, 14)
        self.set_auto_page_break(auto=True, margin=16)

    def header(self):
        self.set_text_color(*INK)
        self.set_font('Helvetica', 'B', 14)
        self.cell(0, 7, _text(self._title), new_x='LMARGIN', new_y='NEXT')
        self.set_font('Helvetica', '', 9)
        self.set_text_color(*MUTED)
        self.cell(0, 5, _text(self._subtitle), new_x='LMARGIN', new_y='NEXT')
        self.ln(1)
        self.set_draw_color(*PRIMARY)
        self.set_line_width(0.5)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(3)
        self.set_text_color(0, 0, 0)
        self.set_draw_color(0, 0, 0)
        self.set_line_width(0.2)

    def footer(self):
        self.set_y(-12)
        self.set_font('Helvetica', '', 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 8, _text(f'page {self.page_no()}  '), align='C')
        self.set_text_color(0, 0, 0)

    def section(self, heading: str):
        if self.will_page_break(18):
            self.add_page()
        self.ln(2)
        self.set_font('Helvetica', 'B', 12)
        self.set_text_color(*INK)
        self.cell(0, 7, _text(heading), new_x='LMARGIN', new_y='NEXT')
        self.set_draw_color(*PRIMARY)
        self.set_line_width(0.3)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(2)
        self.set_draw_color(0, 0, 0)
        self.set_line_width(0.2)
        self.set_text_color(0, 0, 0)
        self.set_font('Helvetica', '', 10)

    def body(self, text: str):
        self.set_x(self.l_margin)
        self.set_font('Helvetica', '', 10)
        self.set_text_color(*INK)
        self.multi_cell(0, 5, _text(text), new_x='LMARGIN', new_y='NEXT')
        self.set_text_color(0, 0, 0)

    def note(self, text: str):
        self.set_x(self.l_margin)
        self.set_font('Helvetica', '', 9)
        self.set_text_color(*MUTED)
        self.multi_cell(0, 4.4, _text(text), new_x='LMARGIN', new_y='NEXT')
        self.set_text_color(0, 0, 0)
        self.set_font('Helvetica', '', 10)

    def bullets(self, lines: list[str], empty: str):
        self.set_font('Helvetica', '', 10)
        self.set_text_color(*INK)
        if not lines:
            self.set_x(self.l_margin)
            self.multi_cell(0, 5, _text(empty), new_x='LMARGIN', new_y='NEXT')
        for line in lines:
            self.set_x(self.l_margin)
            self.multi_cell(0, 5, _text(f'- {line}'), new_x='LMARGIN', new_y='NEXT')
            self.ln(1)
        self.set_text_color(0, 0, 0)

    def _content_width(self) -> float:
        return self.w - self.l_margin - self.r_margin

    def table(self, headers: list[str], rows: list[list[str]], widths: list[float]):
        self._wrapped(headers, widths, header=True)
        for row in rows:
            self._wrapped(row, widths, header=False)

    def _wrapped(self, values: list[str], widths: list[float], header: bool):
        line_h = 4.2
        pad = 1.3
        self.set_font('Helvetica', 'B' if header else '', 8)
        self.set_text_color(*INK)
        wrapped = []
        for value, width in zip(values, widths):
            inner = max(4, width - pad * 2)
            lines = self.multi_cell(
                inner, line_h, _text(value), dry_run=True, output='LINES',
            )
            wrapped.append(list(lines) or [''])
        height = line_h * max(len(parts) for parts in wrapped) + pad * 2
        if self.will_page_break(height):
            self.add_page()
        y0 = self.get_y()
        if header:
            self.set_fill_color(*LILAC)
            self.rect(self.l_margin, y0, sum(widths), height, style='F')
        self.set_draw_color(*RULE)
        self.line(self.l_margin, y0 + height, self.l_margin + sum(widths), y0 + height)
        x = self.l_margin
        for parts, width in zip(wrapped, widths):
            for index, piece in enumerate(parts):
                self.set_xy(x + pad, y0 + pad + index * line_h)
                self.cell(max(4, width - pad * 2), line_h, piece)
            x += width
        self.set_xy(self.l_margin, y0 + height)
        self.set_fill_color(255, 255, 255)
        self.set_text_color(0, 0, 0)


def _pairs(block: dict) -> tuple[int, list[dict]]:
    rows = list(block.get('rows') or [])
    return int(block.get('total') or 0), rows


def _key_findings(pdf: _BriefingPDF, data: dict):
    pdf.section('Key findings')
    insights = data.get('insights') or {}
    findings = list(insights.get('findings') or [])
    limits = list(insights.get('limits') or [])
    untagged = data.get('untagged') or 0
    if untagged:
        limits.append(
            f'{untagged} story sessions are in this semester but not in a stage. '
            'That count includes too-fast and unscored sessions. '
            'Missing stages are not zero strain.'
        )
    pdf.set_font('Helvetica', 'B', 10)
    pdf.set_text_color(*INK)
    pdf.cell(0, 6, 'What the numbers show', new_x='LMARGIN', new_y='NEXT')
    pdf.bullets(findings, 'No comparative finding is supported by the current counts.')
    pdf.ln(1)
    pdf.set_font('Helvetica', 'B', 10)
    pdf.set_text_color(*INK)
    pdf.cell(0, 6, 'Limits on interpretation', new_x='LMARGIN', new_y='NEXT')
    pdf.bullets(limits, 'No threshold caution on this semester.')


def _kpi(pdf: _BriefingPDF, x, y, width, height, value, label, detail):
    pdf.set_fill_color(*LILAC)
    pdf.rect(x, y, width, height, style='F')
    pdf.set_xy(x + 3, y + 2)
    pdf.set_font('Helvetica', 'B', 14)
    pdf.set_text_color(*INK)
    pdf.cell(width - 6, 8, _text(value))
    pdf.set_xy(x + 3, y + 11)
    pdf.set_font('Helvetica', 'B', 8)
    pdf.cell(width - 6, 4, _text(label))
    pdf.set_xy(x + 3, y + 16)
    pdf.set_font('Helvetica', '', 7)
    pdf.set_text_color(*MUTED)
    pdf.multi_cell(width - 6, 3.4, _text(detail))
    pdf.set_text_color(0, 0, 0)


def _glance(pdf: _BriefingPDF, data: dict):
    pdf.section('Semester at a glance')
    snap = data.get('snapshot')
    if not snap:
        pdf.body('No plays are tagged to this semester.')
        return
    gap = 4
    width = (pdf._content_width() - gap * 2) / 3
    height = 30
    if pdf.will_page_break(height + 22):
        pdf.add_page()
    y = pdf.get_y()
    high = _pct(snap.get('highRiskShare'))
    fast = _pct(snap.get('flaggedShare'))
    cards = (
        (str(snap.get('participants') or 0), 'Participants', 'Distinct players, excluding too-fast sessions.'),
        (high, 'High-risk plays', f'{snap.get("highRisk") or 0} of {snap.get("scored") or 0} scored plays.'),
        (fast, 'Too-fast sessions', f'{snap.get("flagged") or 0} of {snap.get("sessions") or 0} sessions.'),
    )
    for index, (value, label, detail) in enumerate(cards):
        _kpi(pdf, pdf.l_margin + index * (width + gap), y, width, height, value, label, detail)
    pdf.set_xy(pdf.l_margin, y + height + 4)
    started = snap.get('started') or 0
    finished = snap.get('finishedAllThree') or 0
    unfinished = snap.get('didNotFinish') or 0
    pdf.set_font('Helvetica', 'B', 9)
    pdf.set_text_color(*INK)
    pdf.cell(0, 5, 'Journey completion', new_x='LMARGIN', new_y='NEXT')
    pdf.note('Eligible sessions only. Too-fast sessions are left out. One journey is one playthrough.')
    if not started:
        pdf.body('No journeys recorded among eligible sessions.')
        return
    y = pdf.get_y() + 1
    bar_w = pdf._content_width()
    done_w = bar_w * finished / started
    pdf.set_fill_color(*LOW)
    if done_w:
        pdf.rect(pdf.l_margin, y, done_w, 5, style='F')
    pdf.set_fill_color(*TRACK)
    if bar_w - done_w:
        pdf.rect(pdf.l_margin + done_w, y, bar_w - done_w, 5, style='F')
    pdf.set_xy(pdf.l_margin, y + 6)
    pdf.set_font('Helvetica', '', 8)
    pdf.set_text_color(*INK)
    pdf.cell(
        0, 4,
        _text(
            f'Finished all 3: {finished} of {started} ({_share(finished, started)}).  '
            f'Did not finish: {unfinished} of {started} ({_share(unfinished, started)}).'
        ),
        new_x='LMARGIN', new_y='NEXT',
    )
    pdf.ln(1)


def _bands(pdf: _BriefingPDF, x, y, width, height):
    cuts = (0, 3.5, 6.5, 10)
    for index, color in enumerate((LOW_BAND, MOD_BAND, HIGH_BAND)):
        left = x + width * cuts[index] / 10
        right = x + width * cuts[index + 1] / 10
        pdf.set_fill_color(*color)
        pdf.rect(left, y, right - left, height, style='F')


def _strain(pdf: _BriefingPDF, data: dict):
    pdf.section('Scenario strain overview')
    pdf.note(
        'Higher scores show greater observed strain. '
        'Low is up to 3.5, moderate up to 6.5, and high is above 6.5. '
        'Counts are scored plays that were not too fast, so they can differ from a count of every session.'
    )
    snap = data.get('snapshot') or {}
    rows = list(snap.get('scenarios') or (
        {'label': 'Assignment', 'avg': None, 'count': 0},
        {'label': 'Sleep', 'avg': None, 'count': 0},
        {'label': 'Social', 'avg': None, 'count': 0},
    ))
    label_w = 28
    track = 108
    row_h = 10
    if pdf.will_page_break(row_h * len(rows) + 14):
        pdf.add_page()
    pdf.ln(1)
    for row in rows:
        y = pdf.get_y()
        pdf.set_xy(pdf.l_margin, y + 2)
        pdf.set_font('Helvetica', '', 9)
        pdf.set_text_color(*INK)
        pdf.cell(label_w, 5, _text(row.get('label') or 'Scenario'))
        x = pdf.l_margin + label_w
        _bands(pdf, x, y + 2, track, 5)
        avg = row.get('avg')
        if avg is not None:
            pdf.set_fill_color(*PRIMARY)
            filled = track * min(10.0, max(0.0, float(avg))) / 10.0
            if filled:
                pdf.rect(x, y + 3.2, filled, 2.6, style='F')
            caption = f'{_num(avg)}   {row.get("count") or 0} plays'
        else:
            caption = 'No scored plays'
        pdf.set_xy(x + track + 2, y + 2)
        pdf.set_font('Helvetica', '', 8)
        pdf.cell(40, 5, _text(caption))
        pdf.set_xy(pdf.l_margin, y + row_h)
    pdf.set_font('Helvetica', '', 7)
    pdf.set_text_color(*LOW)
    pdf.cell(28, 4, '')
    pdf.cell(track * 0.35, 4, 'Low')
    pdf.set_text_color(*MOD)
    pdf.cell(track * 0.30, 4, 'Moderate')
    pdf.set_text_color(*HIGH)
    pdf.cell(track * 0.35, 4, 'High', new_x='LMARGIN', new_y='NEXT')
    pdf.set_text_color(0, 0, 0)
    pdf.ln(1)


def _stage_line(pdf: _BriefingPDF, stages: list[dict]):
    ready = [
        index for index, stage in enumerate(stages)
        if stage.get('avg') is not None and (stage.get('scored') or 0) >= MIN_STAGE
    ]
    linked = any(b == a + 1 for a, b in zip(ready, ready[1:]))
    if not linked:
        pdf.note(
            f'A progression line needs two neighbouring stages with at least {MIN_STAGE} scored plays each. '
            'Stages below that stay in the table and are not joined as if the gap were observed.'
        )
        return
    width = 150
    height = 28
    if pdf.will_page_break(height + 12):
        pdf.add_page()
    x0 = pdf.l_margin + 8
    y_base = pdf.get_y() + height
    _bands(pdf, x0, y_base - height, width, height)
    points = {}
    for index, stage in enumerate(stages):
        if stage.get('avg') is None or (stage.get('scored') or 0) < MIN_STAGE:
            continue
        x = x0 + (width * index / (len(stages) - 1) if len(stages) > 1 else width / 2)
        y = y_base - height * min(10.0, max(0.0, float(stage['avg']))) / 10.0
        points[index] = (x, y)
    pdf.set_draw_color(*PRIMARY)
    pdf.set_line_width(0.4)
    for index in range(len(stages) - 1):
        if index in points and index + 1 in points:
            pdf.line(*points[index], *points[index + 1])
    pdf.set_fill_color(*PRIMARY)
    for x, y in points.values():
        pdf.ellipse(x - 0.8, y - 0.8, 1.6, 1.6, style='F')
    pdf.set_font('Helvetica', '', 7)
    pdf.set_text_color(*INK)
    for index, stage in enumerate(stages):
        x = x0 + (width * index / (len(stages) - 1) if len(stages) > 1 else width / 2)
        pdf.set_xy(x - 12, y_base + 1)
        pdf.cell(24, 4, _text(stage.get('label') or ''), align='C')
    pdf.set_draw_color(0, 0, 0)
    pdf.set_line_width(0.2)
    pdf.set_xy(pdf.l_margin, y_base + 6)
    pdf.ln(1)


def _progression(pdf: _BriefingPDF, data: dict):
    pdf.section('Semester progression')
    stages = list(data.get('stages') or [])
    covered = sum(1 for stage in stages if (stage.get('scored') or 0) > 0)
    pdf.note(
        f'Stage coverage: {covered} of {len(stages) or 4} stages have at least one scored play. '
        'Order is teaching weeks, mid-sem break, study week, then final exam.'
    )
    _stage_line(pdf, stages)
    rows = []
    for stage in stages:
        if stage.get('avg') is None:
            rows.append([stage.get('label') or '', str(stage.get('scored') or 0), _DASH, _DASH, _DASH])
        else:
            rows.append([
                stage.get('label') or '',
                str(stage.get('scored') or 0),
                _num(stage.get('avg')),
                _pct(stage.get('highRiskShare')),
                _signed(stage.get('changeFromPrevious')),
            ])
    pdf.table(
        ['Stage', 'Scored plays', 'Mean strain', 'High-risk plays', 'vs previous stage'],
        rows or [['-', '0', _DASH, _DASH, _DASH]],
        [40, 30, 32, 40, 40],
    )
    pdf.ln(1)


def _compare(pdf: _BriefingPDF, data: dict):
    previous = data.get('comparePrevious')
    if not previous:
        return
    pdf.section('Semester-over-semester comparison')
    snap = data.get('snapshot') or {}
    pdf.note(f'Compared with the previous {data.get("educationCategory")} semester: {previous.get("name")}.')
    pdf.table(
        ['Measure', 'This semester', 'Last semester', 'Change'],
        [
            ['Mean strain', _num(snap.get('avg')), _num(previous.get('avg')), _signed(previous.get('deltaAvg'))],
            ['High-risk plays', _pct(snap.get('highRiskShare')), _pct(previous.get('highRiskShare')), _signed(previous.get('deltaHighRiskShare'))],
            ['Did not finish all 3', _pct(snap.get('didNotFinishShare')), _pct(previous.get('didNotFinishShare')), _signed(previous.get('deltaDidNotFinishShare'))],
        ],
        [48, 44, 46, 44],
    )


def _group_cells(group: dict) -> list[str]:
    people = group.get('participants') or 0
    name = group.get('name') or ''
    if people == 0:
        return [name, '0', _DASH, _DASH, _DASH, 'No eligible plays']
    if not group.get('reliable'):
        return [name, str(people), _DASH, _DASH, _DASH, 'Too few']
    scored = group.get('scored') or 0
    if group.get('avg') is None:
        mean = _DASH
        note = 'No scored plays'
    else:
        unit = 'play' if scored == 1 else 'plays'
        mean = f'{_num(group.get("avg"))} ({scored} {unit})'
        note = 'OK'
    return [
        name,
        str(people),
        mean,
        _pct(group.get('highRiskShare')),
        group.get('worstScenario') or _DASH,
        note,
    ]


def _groups(pdf: _BriefingPDF, data: dict):
    label = data.get('groupLabel')
    if not label:
        return
    pdf.section(f'{label} overview')
    pdf.note(
        f'Groups with fewer than {MIN_INTERPRET} eligible participants are marked Too few. '
        'Their mean strain, high-risk share, and highest-strain scenario are not shown. '
        'No eligible plays means every session in that group was too fast or had no player to count.'
    )
    groups = list(data.get('groups') or [])
    pdf.table(
        [label, 'People', 'Mean strain', 'High-risk plays', 'Highest-strain scenario', 'Note'],
        [_group_cells(group) for group in groups] or [['-', '0', _DASH, _DASH, _DASH, _DASH]],
        [42, 16, 34, 26, 40, 24],
    )


def _choice_bars(pdf: _BriefingPDF, title: str, block: dict, unit: str):
    total, rows = _pairs(block)
    if pdf.will_page_break(12 + 6 * max(1, len(rows))):
        pdf.add_page()
    pdf.set_font('Helvetica', 'B', 10)
    pdf.set_text_color(*INK)
    pdf.cell(0, 6, _text(f'{title} ({total} {unit})'), new_x='LMARGIN', new_y='NEXT')
    if not rows:
        pdf.note('No responses yet.')
        return
    peak = max(row.get('count') or 0 for row in rows) or 1
    label_w = 62
    bar_w = 78
    pdf.set_font('Helvetica', '', 8)
    for row in rows:
        if pdf.will_page_break(7):
            pdf.add_page()
        y = pdf.get_y()
        count = int(row.get('count') or 0)
        pdf.set_xy(pdf.l_margin, y)
        pdf.set_text_color(*INK)
        pdf.cell(label_w, 6, _text(row.get('label') or ''))
        x = pdf.l_margin + label_w
        pdf.set_fill_color(*TRACK)
        pdf.rect(x, y + 1.6, bar_w, 3, style='F')
        if count:
            pdf.set_fill_color(*PRIMARY)
            pdf.rect(x, y + 1.6, bar_w * count / peak, 3, style='F')
        pdf.set_xy(x + bar_w + 2, y)
        pdf.cell(36, 6, _text(f'{count}   {_share(count, total)}'))
        pdf.set_xy(pdf.l_margin, y + 6)
    pdf.ln(2)


def _hours(pdf: _BriefingPDF, block: dict):
    total, rows = _pairs(block)
    pdf.set_font('Helvetica', 'B', 10)
    pdf.set_text_color(*INK)
    nights = 'night' if total == 1 else 'nights'
    pdf.cell(0, 6, _text(f'Hours slept ({total} {nights} with bedtime and wake)'), new_x='LMARGIN', new_y='NEXT')
    pdf.note(
        'Game-derived from the bedtime and wake clocks in the scenario, not monitored sleep. '
        'Green columns are the 7 to 9 hour stable band in the scoring model. '
        'Purple columns are every other duration, including hours with no plays.'
    )
    if not rows:
        pdf.note('No scored nights yet.')
        return
    height = 28
    gap = 2
    col_w = min(12, (pdf._content_width() - gap * (len(rows) - 1)) / max(1, len(rows)))
    caption_h = 4
    block_h = caption_h + height + 12
    if pdf.will_page_break(block_h):
        pdf.add_page()
    peak = max(int(row.get('count') or 0) for row in rows) or 1
    y_base = pdf.get_y() + caption_h + height
    pdf.set_font('Helvetica', '', 6)
    for index, row in enumerate(rows):
        count = int(row.get('count') or 0)
        label = row.get('label') or ''
        x = pdf.l_margin + index * (col_w + gap)
        bar_h = height * count / peak if count else 0
        pdf.set_fill_color(*LOW if label in _STABLE_HOURS else PRIMARY)
        if bar_h:
            pdf.rect(x, y_base - bar_h, col_w, bar_h, style='F')
        pdf.set_text_color(*INK)
        pdf.set_xy(x - 1, y_base - bar_h - caption_h)
        pdf.cell(col_w + 2, caption_h, str(count), align='C')
        pdf.set_xy(x - 2, y_base + 1)
        pdf.cell(col_w + 4, 4, _text(label), align='C')
    pdf.set_xy(pdf.l_margin, y_base + 7)
    pdf.ln(2)


def _social(pdf: _BriefingPDF, indicators: list[dict], plays):
    pdf.set_font('Helvetica', 'B', 10)
    pdf.set_text_color(*INK)
    pdf.cell(0, 6, 'Social responses', new_x='LMARGIN', new_y='NEXT')
    play_text = _DASH if plays is None else str(plays)
    pdf.note(
        f'Social has {play_text} scored plays. Each indicator adds three answers from a play, '
        'so the bars count responses, not plays. A complete set is three times the plays, '
        'which is why a response total can be larger than the play count. '
        'Left to right on each bar: A, B, C, D, from lower strain to higher strain.'
    )
    if not indicators:
        pdf.note('No responses yet.')
        return
    width = pdf._content_width()
    for indicator in indicators:
        options = list(indicator.get('options') or [])
        total = int(indicator.get('total') or 0)
        if pdf.will_page_break(22):
            pdf.add_page()
        pdf.set_font('Helvetica', 'B', 9)
        pdf.set_text_color(*INK)
        pdf.cell(0, 5, _text(f'{indicator.get("label")} ({total} responses)'), new_x='LMARGIN', new_y='NEXT')
        y = pdf.get_y()
        pdf.set_fill_color(*TRACK)
        pdf.rect(pdf.l_margin, y, width, 6, style='F')
        cursor = pdf.l_margin
        if total:
            for index, option in enumerate(options):
                count = int(option.get('count') or 0)
                span = width * count / total
                if span:
                    pdf.set_fill_color(*_LIKERT[index % len(_LIKERT)])
                    pdf.rect(cursor, y, span, 6, style='F')
                cursor += span
        pdf.set_xy(pdf.l_margin, y + 7)
        pdf.set_font('Helvetica', '', 7)
        pdf.set_text_color(*INK)
        parts = [
            f'{option.get("key") or ""} {option.get("label")} {option.get("count") or 0} ({_share(int(option.get("count") or 0), total)})'
            for option in options
        ]
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(0, 3.6, _text('   '.join(parts)), new_x='LMARGIN', new_y='NEXT')
        pdf.ln(1)


def _choices(pdf: _BriefingPDF, data: dict):
    pdf.section('Student choices across scenarios')
    pdf.note('One play is one time a student went through that scenario. Options with no responses stay on the chart.')
    choices = data.get('choiceInsights') or {}
    _choice_bars(pdf, 'When they start the work', choices.get('assignment') or {}, 'plays')
    _choice_bars(pdf, 'At 10pm', choices.get('bedtime') or {}, 'plays')
    _hours(pdf, choices.get('sleepHours') or {})
    snap = data.get('snapshot') or {}
    plays = next((row.get('count') for row in snap.get('scenarios') or [] if row.get('label') == 'Social'), None)
    _social(pdf, list(choices.get('social') or []), plays)


def _guide(pdf: _BriefingPDF, data: dict):
    pdf.section('Reading guide')
    category = data.get('educationCategory') or 'this category'
    group = data.get('groupLabel')
    group_line = (
        f'{group} rows need at least {MIN_INTERPRET} eligible participants before strain figures are shown.'
        if group else
        f'{category} is not broken into faculty or programme rows.'
    )
    pdf.body(
        'Assignment is 40% of a journey: avoidance, sleep sacrifice, and withdrawal. '
        'Sleep is 35%: putting off sleep, hours slept, and how hard it is to get up. '
        'Social is 25%: social frequency, perceived support, belonging, and loneliness.'
    )
    pdf.ln(1)
    pdf.body(
        'A higher score means greater observed strain. Up to 3.5 is low, up to 6.5 is moderate, '
        'and above 6.5 is high. High-risk plays are those already banded high.'
    )
    pdf.ln(1)
    pdf.body(
        'A participant is a distinct player among sessions that were not too fast. '
        'A journey is one playthrough of the three scenarios. '
        'A play is one scenario session. A session is that same record, including too-fast ones. '
        'A response is one answer. Social indicators sum three answers per play.'
    )
    pdf.ln(1)
    pdf.body(
        'Too-fast sessions have an average response under 1,500 milliseconds. '
        'They stay out of means, journey counts, and choice charts. '
        'A caution appears when they are at least 15% of sessions. '
        f'A stage comparison needs at least {MIN_STAGE} scored plays on each side. '
        f'{group_line}'
    )
    pdf.ln(1)
    pdf.body(
        'These are aggregated game-based indicators. '
        'This report is not a clinical assessment and it does not identify a student.'
    )


def render_semester_report(pdf: _BriefingPDF, data: dict) -> None:
    pdf.add_page()
    pdf.note('Aggregated game indicators for counsellors. Not a clinical assessment, and not for identifying a student.')
    _key_findings(pdf, data)
    _glance(pdf, data)
    _strain(pdf, data)
    pdf.add_page()
    _progression(pdf, data)
    _compare(pdf, data)
    _groups(pdf, data)
    pdf.add_page()
    _choices(pdf, data)
    _guide(pdf, data)


def build_semester_report_pdf(education_category: str, semester_id: str | None = None) -> bytes:
    data = semester_report(education_category, semester_id)
    semester_name = (data.get('semester') or {}).get('name') or 'No semester'
    generated = datetime.now(_KL).strftime('%Y-%m-%d %H:%M +08')
    pdf = _BriefingPDF(
        f'{education_category} semester report',
        f'{semester_name}  |  generated {generated}',
    )
    render_semester_report(pdf, data)
    return bytes(pdf.output())
