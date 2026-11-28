from collections import Counter
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parent
SIZE = 1024
SCALE = 3
PAPER = '#f7f2e7'
INK = '#16233f'
GOLD = '#b8860b'
RED = '#9b2226'
SEA = '#5b7186'
RULE = '#b8afa0'
MARGIN = 24
WIDTH = SIZE - 2 * MARGIN
FONT_ROOT = Path('/usr/share/fonts/truetype/noto')
FALLBACK_ROOT = Path('/usr/share/fonts/truetype/dejavu')
FONT_FILES = {
    'masthead': ('NotoSerifDisplay-Black.ttf', 'DejaVuSerif-Bold.ttf'),
    'headline': ('NotoSerifDisplay-Bold.ttf', 'DejaVuSerif-Bold.ttf'),
    'small_headline': ('NotoSerifDisplay-CondensedBold.ttf', 'DejaVuSerif-Bold.ttf'),
    'body': ('NotoSans-Condensed.ttf', 'DejaVuSans.ttf'),
    'bold': ('NotoSans-CondensedBold.ttf', 'DejaVuSans-Bold.ttf'),
    'compact': ('NotoSans-ExtraCondensed.ttf', 'DejaVuSans.ttf'),
}

FEATURES = [
    (1, 'ASIA', 'Disaster', 'Blast beside Afghan school kills 10',
     'A depot of mining explosives blows up beside a school in Asadabad, Kunar; most of the dead are children and about 110 people are wounded.'),
    (2, 'ASIA', 'Politics', 'Taiwan votes as China sends warplanes',
     'The KMT holds Taipei and New Taipei; the DPP nearly doubles its seats as 33 warplanes circle.'),
    (3, 'OCEANIA', 'Politics', 'Victoria turns after 12 years of Labor',
     'The Liberals win a landslide; Jess Wilson will be the first woman to win the premiership at an election.'),
    (4, 'MIDDLE EAST', 'War & security', 'US disables ship in the Gulf of Oman',
     'Aircraft hit the Palau-flagged Pacific Archer, the second vessel struck for breaching the Iran blockade.'),
    (5, 'EUROPE', 'War & security', 'A record night of drones over Russia',
     "Moscow says it downed 1,246 Ukrainian drones; Kyiv's drones sink a Russian corvette off Libya."),
    (6, 'AMERICAS', 'Culture', "Macy's finally marches — two days late",
     'The 100th parade steps off on Saturday after the first postponement in its history.'),
    (7, 'MIDDLE EAST', 'War & security', 'Two MSF guards killed in Gaza City',
     'Israel confirms the strike and calls the men Hamas; the WHO condemns it; 17 MSF staff now dead in Gaza.'),
    (8, 'MIDDLE EAST', 'War & security', 'Missile aimed at Riyadh shot down',
     'Saudi defences destroy a Houthi cruise missile; strikes on Sanaa wound at least 15.'),
    (9, 'SPORT', 'Sport', 'Gukesh–Sindarov: fourth draw, 2–2',
     "Gukesh's 9.Qb1 surprise meets the Petrov; 34 moves in 3 hours 35 minutes, ten games left."),
]

BRIEFS = [
    (10, 'ASIA', 'Disaster', 'An airstrike on a Myanmar wedding venue kills about 20, children among them.'),
    (11, 'MIDDLE EAST', 'War & security', 'Italy says an Iranian-made drone killed two Italians in Kuwait.'),
    (12, 'EUROPE', 'Politics', 'Spain votes Sunday in a snap election; polls put the conservatives ahead.'),
    (13, 'AMERICAS', 'Justice', "A tribunal rejects Argentina's bid to halt Falklands oil drilling, 18–3."),
    (14, 'MIDDLE EAST', 'Politics', 'Netanyahu offers a rotating premiership to Eisenkot, two years each.'),
    (15, 'EUROPE', 'Politics', 'EU leaders fail to agree the 2028–2034 budget; talks resume in December.'),
    (16, 'EUROPE', 'Politics', 'Germany passes a record €556bn budget for 2027, 317 votes to 260.'),
    (17, 'AMERICAS', 'Markets & business', 'S&P 500 gains 1.6% in a short Black Friday session; online spending hits $13.1bn.'),
    (18, 'EUROPE', 'Markets & business', 'UK energy bills to rise 26% in January as gas prices surge.'),
    (19, 'AFRICA', 'Health', "Uganda starts Africa's first mRNA Ebola vaccine trial."),
    (20, 'AFRICA', 'Justice', 'Kenya convicts cult leader Mackenzie over 123 more deaths.'),
    (21, 'AMERICAS', 'Disaster', 'A Peruvian Air Force helicopter crashes in the VRAEM; eight dead.'),
    (22, 'AMERICAS', 'Disaster', 'El Niño rains flood Peru and Ecuador; 34 dead in Ecuador.'),
    (23, 'WORLD', 'Disaster', 'The UN warns hunger will deepen in 16 countries in six months.'),
    (24, 'EUROPE', 'Politics', 'Student protests turn violent in Tirana; thousands demand Rama resign.'),
    (25, 'AMERICAS', 'Justice', "Canada's top court largely upholds Quebec's religious-symbols ban."),
    (26, 'ASIA', 'Science', 'Denisovan remains and an unknown archaic lineage found in China.'),
    (27, 'AMERICAS', 'Disaster', 'Storms leave nearly 700,000 US homes without power.'),
    (28, 'AMERICAS', 'Transport', 'Two American Airlines jets clip wingtips in Washington.'),
    (29, 'AMERICAS', 'Tech', "Reuters reports an intrusion at the US Air Force's cloud platform; the Pentagon denies any security issue."),
    (30, 'AMERICAS', 'Politics', 'Lula names banker Trabuco finance minister; the real falls 1.65%.'),
    (31, 'MIDDLE EAST', 'War & security', 'Baghdad moves to control Kurdish oil exports and borders.'),
    (32, 'AFRICA', 'Politics', 'South Sudan closes voter registration for its first elections since independence.'),
    (33, 'WORLD', 'Health', 'Measles deaths hit a historic low, but the US, Mexico and Bolivia lose elimination status.'),
    (34, 'EUROPE', 'Disaster', 'At least eight bodies found on a migrant boat in the Canary Islands.'),
    (35, 'EUROPE', 'Markets & business', "S&P cuts France's outlook."),
    (36, 'MIDDLE EAST', 'War & security', "Hamas says its leader's son survived an Israeli strike in Gaza."),
]

STORIES = [
    {'number': number, 'region': region, 'field': field, 'headline': headline, 'deck': deck}
    for number, region, field, headline, deck in FEATURES
] + [
    {'number': number, 'region': region, 'field': field, 'brief': brief}
    for number, region, field, brief in BRIEFS
]

LEAD_BULLETS = [
    'The depot held explosives for mining companies; officials blame carelessness, and the exact cause is not yet established.',
    'Children were rushed to hospital in Asadabad; the toll may rise.',
    "Kunar is a mountainous province in Afghanistan's east, run by the Taliban since 2021.",
]

HEADLINE_LINES = {
    2: ['Taiwan votes as China', 'sends warplanes'],
    3: ['Victoria turns after', '12 years of Labor'],
    4: ['US disables ship', 'in the Gulf of Oman'],
    5: ['A record night of', 'drones over Russia'],
    6: ["Macy's finally marches", '— two days late'],
    7: ['Two MSF guards killed', 'in Gaza City'],
    8: ['Missile aimed at Riyadh', 'shot down'],
    9: ['Gukesh–Sindarov:', 'fourth draw, 2–2'],
}

NUMBERS = [
    ('10', 'killed in the Kunar school blast'),
    ('110', 'wounded in Kunar'),
    ('1,246', 'Ukrainian drones Russia says it downed'),
    ('33', 'Chinese warplanes around Taiwan'),
    ('556', "€bn — Germany's record 2027 budget"),
    ('123', 'followers in the Mackenzie cult verdict'),
]

PINS = [
    (1, 'Kunar', 71.15, 34.87, 6, -20),
    (2, 'Taipei', 121.56, 25.04, 14, -3),
    (3, 'Melbourne', 144.96, -37.81, -4, -3),
    (4, 'Gulf of Oman', 58.5, 24.5, 18, 17),
    (5, 'Benghazi', 20.08, 32.12, -31, 25),
    (6, 'Gaza City', 34.47, 31.5, -17, -5),
    (7, 'Riyadh', 46.68, 24.71, -3, 31),
    (8, 'New York', -74.0, 40.71, -2, -8),
    (9, 'Geneva', 6.15, 46.2, 3, -19),
    (10, 'Madrid', -3.7, 40.42, -24, -3),
]

CONTINENTS = [
    [(-168, 71), (-149, 71), (-135, 61), (-125, 51), (-126, 42), (-118, 32), (-110, 28), (-99, 16), (-83, 9), (-77, 9), (-86, 21), (-81, 26), (-82, 33), (-66, 45), (-54, 53), (-63, 60), (-82, 64), (-94, 77), (-120, 75), (-143, 69)],
    [(-73, 60), (-52, 59), (-22, 76), (-30, 83), (-49, 83), (-62, 76)],
    [(-81, 12), (-69, 10), (-59, 6), (-50, -2), (-35, -7), (-40, -23), (-51, -31), (-67, -55), (-75, -49), (-73, -31), (-80, -7)],
    [(-17, 36), (9, 37), (31, 31), (35, 23), (44, 12), (51, 11), (42, -10), (34, -25), (18, -35), (10, -26), (10, -5), (-5, 4), (-16, 13)],
    [(-10, 36), (-10, 44), (-1, 49), (4, 55), (12, 55), (8, 62), (23, 71), (34, 69), (44, 60), (63, 69), (95, 77), (139, 70), (177, 65), (178, 52), (156, 49), (145, 39), (131, 31), (121, 22), (107, 11), (103, 1), (96, 6), (93, 21), (82, 8), (74, 20), (66, 25), (57, 26), (53, 13), (44, 12), (35, 29), (28, 36), (18, 40), (12, 36), (6, 43), (-1, 36)],
    [(112, -11), (131, -12), (139, -17), (146, -15), (154, -27), (146, -39), (131, -34), (115, -35), (112, -24)],
    [(47, -13), (51, -16), (49, -25), (44, -26)],
    [(129, 31), (133, 34), (141, 42), (146, 45), (143, 35), (135, 31)],
    [(95, 5), (105, -6), (114, -8), (118, -6), (110, 0), (102, 5)],
    [(119, 6), (125, 7), (128, -3), (120, -5)],
    [(130, -3), (148, -4), (152, -9), (140, -10)],
    [(166, -35), (175, -37), (178, -41), (171, -45), (166, -46), (170, -39)],
    [(-9, 50), (1, 51), (-3, 59), (-7, 58)],
    [(-24, 63), (-14, 64), (-16, 67), (-22, 67)],
    [(119, 22), (122, 26), (123, 24)],
    [(-85, 22), (-74, 20), (-67, 18), (-76, 18)],
]


@lru_cache(maxsize=None)
def font(role, size):
    preferred, fallback = FONT_FILES[role]
    path = FONT_ROOT / preferred
    if not path.is_file():
        path = FALLBACK_ROOT / fallback
    return ImageFont.truetype(str(path), round(size * SCALE))


def contains_point(longitude, latitude, polygon):
    inside = False
    previous = polygon[-1]
    for current in polygon:
        if (current[1] > latitude) != (previous[1] > latitude):
            crossing = ((previous[0] - current[0]) * (latitude - current[1])
                        / (previous[1] - current[1]) + current[0])
            if longitude < crossing:
                inside = not inside
        previous = current
    return inside


class Newspaper:
    def __init__(self):
        self.image = Image.new('RGB', (SIZE * SCALE, SIZE * SCALE), PAPER)
        self.draw = ImageDraw.Draw(self.image)
        self.text_boxes = []
        self.story_numbers = []
        self.pin_numbers = []

    def rectangle(self, bounds, fill, outline=None, width=1):
        self.draw.rectangle(tuple(round(value * SCALE) for value in bounds),
                            fill=fill, outline=outline, width=round(width * SCALE))

    def polygon(self, points, fill):
        self.draw.polygon([(round(horizontal * SCALE), round(vertical * SCALE))
                           for horizontal, vertical in points], fill=fill)

    def line(self, points, fill=RULE, width=0.6):
        self.draw.line([(round(horizontal * SCALE), round(vertical * SCALE))
                        for horizontal, vertical in points], fill=fill,
                       width=max(1, round(width * SCALE)))

    def ellipse(self, bounds, fill, outline=None, width=1):
        self.draw.ellipse(tuple(round(value * SCALE) for value in bounds),
                          fill=fill, outline=outline, width=round(width * SCALE))

    def measure(self, text, role, size):
        return self.draw.textlength(text, font=font(role, size)) / SCALE

    def text(self, text, horizontal, vertical, role='body', size=11, fill=INK,
             max_width=None):
        assert size >= 11, ('Undersized type', text, size)
        face = font(role, size)
        position = (round(horizontal * SCALE), round(vertical * SCALE))
        bounds = self.draw.textbbox(position, text, font=face, anchor='lt')
        bounds = tuple(value / SCALE for value in bounds)
        if max_width is not None:
            assert bounds[2] <= horizontal + max_width + 0.6, ('Text too wide', text, bounds)
        assert min(bounds[:2]) >= 20, ('Outside margin', text, bounds)
        assert max(bounds[2:]) <= SIZE - 20, ('Outside margin', text, bounds)
        self.draw.text(position, text, font=face, fill=fill, anchor='lt', stroke_width=0)
        self.text_boxes.append((text, bounds))
        return bounds

    def centered(self, text, bounds, role='body', size=11, fill=INK):
        left, top, right, bottom = bounds
        face = font(role, size)
        ink_bounds = self.draw.textbbox((0, 0), text, font=face, anchor='lt')
        height = (ink_bounds[3] - ink_bounds[1]) / SCALE
        width = self.measure(text, role, size)
        return self.text(text, (left + right - width) / 2,
                         (top + bottom - height) / 2, role, size, fill,
                         max_width=right - left)

    def wrap(self, text, width, role='body', size=11):
        lines = []
        current = ''
        for word in text.split():
            candidate = f'{current} {word}'.strip()
            if current and self.measure(candidate, role, size) > width:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
        assert ' '.join(lines) == text
        assert all(self.measure(line, role, size) <= width for line in lines), text
        return lines

    def paragraph(self, text, horizontal, vertical, width, role='body', size=11,
                  leading=12, fill=INK, bottom=None):
        lines = self.wrap(text, width, role, size)
        for index, line in enumerate(lines):
            bounds = self.text(line, horizontal, vertical + index * leading,
                               role, size, fill, max_width=width)
            if bottom is not None:
                assert bounds[3] <= bottom, ('Paragraph overflows', text, bounds, bottom)
        return vertical + len(lines) * leading

    def chips(self, items, vertical, height, role='bold', size=11):
        labels = [f'{label} {count}' for label, count in items]
        widths = [self.measure(label, role, size) + 10 for label in labels]
        spare = WIDTH - sum(widths) - 3 * (len(labels) - 1)
        assert spare >= 0, ('Chip bar is too wide', labels, spare)
        horizontal = MARGIN
        for label, width in zip(labels, widths):
            width += spare / len(labels)
            self.rectangle((horizontal, vertical, horizontal + width, vertical + height), '#eae4d7')
            self.centered(label, (horizontal, vertical, horizontal + width, vertical + height), role, size)
            horizontal += width + 3

    def header(self, regions, fields):
        self.text('LATE EDITION · ALL THE NEWS OF ONE DAY ON ONE PAGE', 24, 23, 'bold', 11)
        issue = 'No. 2026-332'
        self.text(issue, 1000 - self.measure(issue, 'bold', 11), 23, 'bold', 11)
        self.line([(24, 36), (1000, 36)], INK, 0.8)
        self.centered('THE SATURDAY WORLD', (24, 42, 1000, 100), 'masthead', 74)
        self.rectangle((24, 106, 1000, 133), INK)
        self.centered('SATURDAY, 28 NOVEMBER 2026 — 36 STORIES · 8 REGIONS · ONE PAGE',
                      (24, 106, 1000, 133), 'bold', 18.5, PAPER)
        self.chips(list(regions.items()), 138, 12)
        self.chips(list(fields.items()), 154, 13, 'compact', 11)
        self.line([(24, 173), (1000, 173)], INK, 1)

    def lead(self):
        lead = STORIES[0]
        self.story_numbers.append(lead['number'])
        self.text('1', 24, 179, 'bold', 11, RED)
        self.text('ASIA · DISASTER — THE LEAD', 39, 179, 'bold', 11, RED)
        self.text(lead['headline'], 24, 194, 'headline', 42, max_width=WIDTH)
        self.paragraph(lead['deck'], 24, 239, WIDTH, 'body', 13, 14, bottom=253)
        with Image.open(ROOT / 'hero.png') as source:
            hero = ImageOps.fit(source.convert('RGB'), (468 * SCALE, 99 * SCALE),
                                method=Image.Resampling.LANCZOS, centering=(0.5, 0.88))
        self.image.paste(hero, (24 * SCALE, 257 * SCALE))
        self.rectangle((30, 262, 163, 276), INK)
        self.text('GENERATED ILLUSTRATION', 34, 264, 'compact', 11, PAPER, max_width=126)
        vertical = 259
        for bullet in LEAD_BULLETS:
            self.ellipse((507, vertical + 3, 511, vertical + 7), RED)
            vertical = self.paragraph(bullet, 520, vertical, 480, 'body', 13.5,
                                      15, bottom=356) + 5

    def illustration(self, number, left, top, width, height):
        def point(horizontal, vertical):
            return left + horizontal * width / 235, top + vertical * height / 19

        def rectangle(bounds, fill):
            self.rectangle((*point(bounds[0], bounds[1]), *point(bounds[2], bounds[3])), fill)

        def polygon(points, fill):
            self.polygon([point(horizontal, vertical) for horizontal, vertical in points], fill)

        def ellipse(bounds, fill):
            self.ellipse((*point(bounds[0], bounds[1]), *point(bounds[2], bounds[3])), fill)

        def line(points, fill, stroke=1):
            self.line([point(horizontal, vertical) for horizontal, vertical in points], fill, stroke)

        backgrounds = {2: '#bfd4c9', 3: '#edcfad', 4: '#a9bfc9', 5: '#354762',
                       6: '#c1d8de', 7: '#c6d1bd', 8: '#e7cdb4', 9: '#cdb790'}
        rectangle((0, 0, 235, 19), backgrounds[number])
        if number == 2:
            polygon([(24, 17), (28, 9), (34, 3), (37, 2), (36, 9), (30, 17)], '#526c54')
            rectangle((68, 8, 106, 19), INK)
            polygon([(65, 8), (83, 4), (109, 7), (105, 9)], '#9b2226')
            polygon([(78, 1), (94, 2), (92, 10), (77, 9)], PAPER)
            line([(81, 5), (85, 8), (90, 3)], RED, 1.3)
            for horizontal, roof in [(120, 10), (133, 6), (144, 8), (155, 2), (166, 9)]:
                rectangle((horizontal, roof, horizontal + 8, 19), '#728b80')
            for horizontal in [183, 201, 219]:
                polygon([(horizontal - 5, 5), (horizontal, 3), (horizontal + 6, 5),
                         (horizontal + 1, 6), (horizontal, 10)], INK)
        elif number == 3:
            ellipse((17, 2, 32, 15), '#b8860b')
            rectangle((51, 8, 151, 17), '#b08b5e')
            polygon([(47, 8), (100, 1), (155, 8)], INK)
            for horizontal in range(60, 148, 15):
                rectangle((horizontal, 9, horizontal + 5, 16), PAPER)
            rectangle((47, 17, 155, 19), INK)
            rectangle((179, 6, 210, 19), '#385b83')
            polygon([(177, 6), (186, 3), (214, 6)], INK)
            polygon([(187, 1), (202, 2), (200, 11), (185, 10)], PAPER)
            line([(188, 6), (192, 9), (198, 4)], '#385b83', 1.3)
        elif number == 4:
            rectangle((0, 12, 235, 19), SEA)
            polygon([(41, 10), (185, 10), (176, 17), (52, 17)], INK)
            rectangle((56, 7, 124, 10), '#b8860b')
            rectangle((135, 3, 163, 10), PAPER)
            rectangle((142, 1, 148, 3), INK)
            rectangle((141, 5, 158, 7), SEA)
            polygon([(189, 3), (204, 2), (200, 5), (211, 8), (201, 8), (195, 6), (189, 6)], INK)
            line([(185, 6), (178, 9)], RED, 1.1)
            for horizontal in [10, 65, 125, 190]:
                line([(horizontal, 18), (horizontal + 23, 18)], '#cbd7d7', 0.6)
        elif number == 5:
            for horizontal in range(6, 235, 18):
                polygon([(horizontal - 4, 4), (horizontal, 2), (horizontal + 4, 4),
                         (horizontal + 1, 5), (horizontal, 8)], PAPER)
            for horizontal, roof in [(13, 13), (28, 10), (46, 12), (72, 9), (96, 13),
                                     (119, 10), (144, 12), (167, 8), (190, 11), (213, 13)]:
                rectangle((horizontal, roof, horizontal + 13, 19), '#1b2b43')
            polygon([(159, 8), (167, 4), (175, 8)], '#a44e42')
            line([(164, 3), (167, 1), (171, 3)], '#e9ba6d')
        elif number == 6:
            for horizontal, roof in [(6, 8), (22, 5), (40, 9), (59, 3), (80, 7),
                                     (161, 8), (179, 3), (198, 6), (217, 9)]:
                rectangle((horizontal, roof, horizontal + 11, 18), '#7d959f')
            polygon([(113, 0), (117, 5), (126, 5), (119, 9), (122, 14), (113, 11),
                     (105, 14), (107, 8), (101, 5), (109, 5)], '#c7952f')
            ellipse((139, 1, 153, 11), RED)
            line([(113, 11), (109, 19)], INK, 0.6)
            line([(146, 11), (143, 19)], INK, 0.6)
            for horizontal in range(8, 231, 9):
                ellipse((horizontal, 16, horizontal + 3, 19), INK)
            for horizontal, vertical in [(86, 2), (96, 12), (128, 1), (158, 3), (174, 13)]:
                line([(horizontal, vertical), (horizontal + 2, vertical + 2)], GOLD, 0.8)
        elif number == 7:
            rectangle((77, 3, 155, 19), PAPER)
            rectangle((87, 0, 145, 4), '#77927e')
            rectangle((109, 6, 122, 9), RED)
            rectangle((114, 3, 117, 12), RED)
            for horizontal in [83, 97, 129, 143]:
                rectangle((horizontal, 12, horizontal + 6, 16), '#7d9996')
            for horizontal in [57, 169]:
                ellipse((horizontal, 6, horizontal + 5, 10), INK)
                polygon([(horizontal - 1, 10), (horizontal + 6, 10),
                         (horizontal + 8, 19), (horizontal - 2, 19)], INK)
            rectangle((0, 17, 48, 19), '#819487')
            rectangle((187, 15, 235, 19), '#819487')
        elif number == 8:
            rectangle((0, 17, 235, 19), '#ac8c76')
            for horizontal, roof in [(13, 12), (35, 9), (61, 13), (142, 11), (172, 12), (208, 8)]:
                rectangle((horizontal, roof, horizontal + 15, 18), '#8c807c')
            polygon([(99, 18), (102, 2), (116, 2), (120, 18)], INK)
            rectangle((107, 3, 112, 7), '#e7cdb4')
            line([(141, 4), (158, 9)], RED, 1.7)
            polygon([(158, 9), (151, 5), (150, 10)], RED)
            line([(182, 18), (160, 7)], GOLD, 1.4)
            for angle in range(0, 360, 60):
                radians = math.radians(angle)
                line([(159, 7), (159 + 5 * math.cos(radians), 7 + 3 * math.sin(radians))], PAPER, 0.8)
        elif number == 9:
            for column in range(16):
                for row in range(2):
                    if (column + row) % 2 == 0:
                        rectangle((column * 15, row * 9.5, min(235, (column + 1) * 15), (row + 1) * 9.5), '#b49a72')
            for horizontal, fill in [(81, PAPER), (145, INK)]:
                rectangle((horizontal - 9, 16, horizontal + 9, 19), fill)
                polygon([(horizontal - 7, 16), (horizontal - 4, 7),
                         (horizontal + 4, 7), (horizontal + 7, 16)], fill)
                rectangle((horizontal - 6, 5, horizontal + 6, 8), fill)
                rectangle((horizontal - 1, 0, horizontal + 1, 6), fill)
                rectangle((horizontal - 4, 2, horizontal + 4, 3), fill)

    def features(self):
        cell_width = 235
        for index, story in enumerate(STORIES[1:9]):
            column = index % 4
            row = index // 4
            horizontal = 24 + column * 247
            vertical = 365 + row * 106
            self.illustration(story['number'], horizontal, vertical, cell_width, 19)
            self.story_numbers.append(story['number'])
            field = 'CHESS' if story['number'] == 9 else ('WAR' if story['field'] == 'War & security' else story['field'].upper())
            kicker = f"{story['number']} · {story['region']} · {field}"
            self.text(kicker, horizontal, vertical + 22, 'bold', 11, RED, max_width=cell_width)
            lines = HEADLINE_LINES[story['number']]
            assert ' '.join(lines) == story['headline']
            headline_size = next(size for size in [20, 19.5, 19, 18.5, 18]
                                 if all(self.measure(line, 'small_headline', size) <= cell_width - 1 for line in lines))
            for offset, line in enumerate(lines):
                self.text(line, horizontal, vertical + 34 + offset * 20,
                          'small_headline', headline_size, max_width=cell_width)
            self.paragraph(story['deck'], horizontal, vertical + 75, cell_width,
                           'compact', 11, 11.5, bottom=vertical + 100)
        for separator in [265, 512, 759]:
            self.line([(separator, 365), (separator, 571)], RULE, 0.5)
        self.line([(24, 468), (1000, 468)], RULE, 0.5)

    def numbers(self):
        self.rectangle((24, 578, 1000, 628), '#eae3d4')
        self.line([(24, 578), (1000, 578)], INK, 0.8)
        self.line([(24, 628), (1000, 628)], INK, 0.8)
        column_width = WIDTH / 6
        for index, (number, label) in enumerate(NUMBERS):
            horizontal = 24 + index * column_width
            if index:
                self.line([(horizontal, 583), (horizontal, 623)], '#c5b9a2', 0.6)
            self.centered(number, (horizontal, 580, horizontal + column_width, 602), 'masthead', 29, RED)
            lines = self.wrap(label, column_width - 14, 'compact', 11)
            assert len(lines) <= 2
            for offset, line in enumerate(lines):
                self.centered(line, (horizontal + 7, 604 + offset * 11.5,
                                     horizontal + column_width - 7, 615.5 + offset * 11.5),
                              'compact', 11)

    def briefs(self):
        self.text('ALSO ON SATURDAY 28 NOVEMBER', 24, 635, 'bold', 13)
        columns = [STORIES[9:23], STORIES[23:]]
        bottoms = []
        for column, stories in enumerate(columns):
            horizontal = 24 + column * 294
            vertical = 652
            for story in stories:
                self.story_numbers.append(story['number'])
                full_text = f"{story['number']} {story['region']} — {story['brief']}"
                lines = self.wrap(full_text, 282, 'compact', 11)
                for offset, line in enumerate(lines):
                    if offset == 0:
                        prefix = f"{story['number']} {story['region']} — "
                        assert line.startswith(prefix)
                        prefix_width = self.measure(prefix, 'compact', 11)
                        self.text(prefix, horizontal, vertical, 'compact', 11, RED)
                        bounds = self.text(line[len(prefix):], horizontal + prefix_width,
                                           vertical, 'compact', 11,
                                           max_width=282 - prefix_width)
                    else:
                        bounds = self.text(line, horizontal, vertical, 'compact', 11, max_width=282)
                    assert bounds[3] <= 966, ('Brief section overflow', full_text, bounds)
                    vertical += 11.5
                vertical += 0.25
            bottoms.append(vertical)
        self.line([(312, 652), (312, 965)], RULE, 0.5)
        self.line([(610, 634), (610, 966)], INK, 0.6)
        return bottoms

    def atlas(self):
        self.text('WHERE IT HAPPENED', 622, 635, 'bold', 13)
        left, top, width, height = 622, 655, 378, 191
        self.rectangle((left, top, left + width, top + height), SEA)

        def project(longitude, latitude):
            return (left + (longitude + 180) * width / 360,
                    top + (85 - latitude) * height / 145)

        for latitude in [-30, 0, 30, 60]:
            self.line([project(-180, latitude), project(180, latitude)], '#708497', 0.35)
        for longitude in [-120, -60, 0, 60, 120]:
            self.line([project(longitude, 85), project(longitude, -60)], '#708497', 0.35)
        for latitude in range(-55, 84, 4):
            for longitude in range(-175, 180, 5):
                if any(contains_point(longitude, latitude, polygon) for polygon in CONTINENTS):
                    horizontal, vertical = project(longitude, latitude)
                    self.ellipse((horizontal - 1, vertical - 1, horizontal + 1, vertical + 1), '#eee8d9')
        centers = []
        for number, label, longitude, latitude, offset_x, offset_y in PINS:
            anchor_x, anchor_y = project(longitude, latitude)
            horizontal, vertical = anchor_x + offset_x, anchor_y + offset_y
            assert left + 9 <= horizontal <= left + width - 9
            assert top + 9 <= vertical <= top + height - 9
            for previous in centers:
                assert math.dist((horizontal, vertical), previous) >= 19, ('Map pin collision', number)
            centers.append((horizontal, vertical))
            self.line([(anchor_x, anchor_y), (horizontal, vertical)], PAPER, 1)
            self.ellipse((anchor_x - 1.5, anchor_y - 1.5, anchor_x + 1.5, anchor_y + 1.5), RED)
            self.ellipse((horizontal - 9, vertical - 9, horizontal + 9, vertical + 9), RED, PAPER, 0.7)
            self.centered(str(number), (horizontal - 9, vertical - 9, horizontal + 9, vertical + 9), 'bold', 11, PAPER)
            self.pin_numbers.append(number)
        self.text('NUMBERED DATELINES', 622, 855, 'bold', 11, GOLD)
        for index, (number, label, *_) in enumerate(PINS):
            column = index // 5
            row = index % 5
            horizontal = 622 + column * 191
            vertical = 875 + row * 18
            self.ellipse((horizontal, vertical - 1, horizontal + 15, vertical + 14), RED)
            self.centered(str(number), (horizontal, vertical - 1, horizontal + 15, vertical + 14), 'bold', 11, PAPER)
            self.text(label, horizontal + 22, vertical, 'body', 12)

    def footer(self):
        self.rectangle((24, 974, 1000, 1001), INK)
        self.rectangle((24, 974, 28, 1001), GOLD)
        self.text('DATE CHECK — Every item on this page happened, or was first reported, on Saturday 28 November 2026.',
                  35, 977, 'bold', 11.5, PAPER, max_width=954)
        self.text('Nothing here is from an earlier day. Sources: BBC, Reuters, AP, CNN, The Guardian, NPR, Al Jazeera, ChessBase.',
                  35, 990, 'body', 11, PAPER, max_width=954)

    def validate(self):
        assert self.story_numbers == list(range(1, 37)), self.story_numbers
        assert self.pin_numbers == list(range(1, 11)), self.pin_numbers
        for index, (text, bounds) in enumerate(self.text_boxes):
            for other_text, other_bounds in self.text_boxes[index + 1:]:
                overlap_x = min(bounds[2], other_bounds[2]) - max(bounds[0], other_bounds[0])
                overlap_y = min(bounds[3], other_bounds[3]) - max(bounds[1], other_bounds[1])
                assert overlap_x <= 0.5 or overlap_y <= 0.5, ('Overlapping text', text, other_text, bounds, other_bounds)


def main():
    region_order = ['ASIA', 'OCEANIA', 'MIDDLE EAST', 'EUROPE', 'AMERICAS', 'AFRICA', 'WORLD', 'SPORT']
    field_order = ['Disaster', 'Politics', 'War & security', 'Culture', 'Sport', 'Justice',
                   'Markets & business', 'Health', 'Science', 'Transport', 'Tech']
    region_counts = Counter(story['region'] for story in STORIES)
    field_counts = Counter(story['field'] for story in STORIES)
    regions = {region: region_counts[region] for region in region_order}
    fields = {field: field_counts[field] for field in field_order}
    assert list(regions.values()) == [4, 1, 7, 8, 10, 3, 2, 1]
    assert list(fields.values()) == [7, 9, 7, 1, 1, 3, 3, 2, 1, 1, 1]
    assert sum(regions.values()) == sum(fields.values()) == len(STORIES) == 36
    newspaper = Newspaper()
    newspaper.header(regions, fields)
    newspaper.lead()
    newspaper.features()
    newspaper.numbers()
    brief_bottoms = newspaper.briefs()
    newspaper.atlas()
    newspaper.footer()
    newspaper.validate()
    image = newspaper.image.resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    ink_bounds = ImageChops.difference(image, Image.new('RGB', image.size, PAPER)).getbbox()
    assert ink_bounds[0] >= 20 and ink_bounds[1] >= 20
    assert ink_bounds[2] <= SIZE - 20 and ink_bounds[3] <= SIZE - 20
    output = ROOT / 'entry.png'
    image.save(output, format='PNG', optimize=True, compress_level=9)
    if output.stat().st_size > 1048576:
        image.save(output, format='JPEG', quality=82, optimize=True, subsampling=0)
    assert output.stat().st_size <= 1048576
    with Image.open(output) as saved:
        assert saved.size == (1024, 1024)
        format_name = saved.format
    print(json.dumps({
        'image': output.name,
        'dimensions': [SIZE, SIZE],
        'format': format_name,
        'bytes': output.stat().st_size,
        'sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
        'regions': regions,
        'fields': fields,
        'story_numbers': newspaper.story_numbers,
        'map_pin_numbers': newspaper.pin_numbers,
        'text_boxes_checked': len(newspaper.text_boxes),
        'minimum_font_px': 11,
        'brief_column_bottoms': brief_bottoms,
        'text_overlap_check': 'passed',
        'rendered_ink_bounds': ink_bounds,
    }, indent=2))


if __name__ == '__main__':
    main()
