"""Draw a deterministic, wordless midnight fridge poker party using only Python."""
import math
import os
import struct
import sys
import zlib

MAX_PNG_DIMENSION = 1024
MAX_PNG_BYTES = 1024 * 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
IMAGE_SIZE = MAX_PNG_DIMENSION
SUPERSAMPLE_SCALE = 2
CANVAS_SIZE = IMAGE_SIZE * SUPERSAMPLE_SCALE
INK = (27, 43, 64)
CANVAS_PIXELS = bytearray(CANVAS_SIZE * CANVAS_SIZE * 3)


def rgb_bytes(c):
    """Pack an RGB tuple for repeated scanline writes."""
    return bytes(c)


def fill_span(y, x0, x1, c):
    """Fill a clipped horizontal span in supersampled pixel coordinates."""
    if 0 <= y < CANVAS_SIZE:
        x0, x1 = max(0, x0), min(CANVAS_SIZE, x1)
        if x1 > x0:
            a = (y * CANVAS_SIZE + x0) * 3
            CANVAS_PIXELS[a:a + (x1 - x0) * 3] = rgb_bytes(c) * (x1 - x0)


def fill_rectangle(x0, y0, x1, y1, c):
    """Fill a rectangle using scene coordinates."""
    for y in range(max(0, int(y0 * SUPERSAMPLE_SCALE)), min(CANVAS_SIZE, int(y1 * SUPERSAMPLE_SCALE))):
        fill_span(y, int(x0 * SUPERSAMPLE_SCALE), int(x1 * SUPERSAMPLE_SCALE), c)


def fill_ellipse(cx, cy, rx, ry, c):
    """Rasterize an ellipse at pixel centers using scene coordinates."""
    cx, cy, rx, ry = cx * SUPERSAMPLE_SCALE, cy * SUPERSAMPLE_SCALE, rx * SUPERSAMPLE_SCALE, ry * SUPERSAMPLE_SCALE
    for y in range(max(0, math.ceil(cy - ry)), min(CANVAS_SIZE, math.ceil(cy + ry))):
        q = (y + .5 - cy) / ry
        if abs(q) < 1:
            half = rx * math.sqrt(1 - q * q)
            fill_span(y, math.ceil(cx - half - .5), math.ceil(cx + half - .5), c)


def outlined_ellipse(cx, cy, rx, ry, fill, edge=INK, width=5):
    """Draw an ellipse border followed by its inset fill."""
    fill_ellipse(cx, cy, rx, ry, edge)
    fill_ellipse(cx, cy, rx - width, ry - width, fill)


def fill_polygon(points, c):
    """Fill a polygon with paired scanline intersections."""
    p = [(x * SUPERSAMPLE_SCALE, y * SUPERSAMPLE_SCALE) for x, y in points]
    for y in range(max(0, math.floor(min(v[1] for v in p))), min(CANVAS_SIZE, math.ceil(max(v[1] for v in p)))):
        yy = y + .5
        xs = []
        for (x1, y1), (x2, y2) in zip(p, p[1:] + p[:1]):
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for a, b in zip(xs[::2], xs[1::2]):
            fill_span(y, math.ceil(a - .5), math.ceil(b - .5), c)


def draw_line(x1, y1, x2, y2, c=INK, width=5):
    """Draw a thick line with round end caps."""
    dx, dy = x2 - x1, y2 - y1
    d = math.hypot(dx, dy)
    if d:
        nx, ny = -dy / d * width / 2, dx / d * width / 2
        fill_polygon([(x1+nx, y1+ny), (x2+nx, y2+ny), (x2-nx, y2-ny), (x1-nx, y1-ny)], c)
    fill_ellipse(x1, y1, width/2, width/2, c)
    fill_ellipse(x2, y2, width/2, width/2, c)


def outlined_polygon(points, fill, width=5, edge=INK):
    """Fill a polygon and stroke its closed boundary."""
    fill_polygon(points, fill)
    for a, b in zip(points, points[1:] + points[:1]):
        draw_line(*a, *b, edge, width)


def draw_path(points, c=INK, width=5):
    """Stroke an open sequence of connected line segments."""
    for a, b in zip(points, points[1:]):
        draw_line(*a, *b, c, width)


def blend_ellipse(cx, cy, rx, ry, c, alpha):
    """Blend a uniform translucent ellipse for lighting and shadows."""
    cx, cy, rx, ry = cx*SUPERSAMPLE_SCALE, cy*SUPERSAMPLE_SCALE, rx*SUPERSAMPLE_SCALE, ry*SUPERSAMPLE_SCALE
    for y in range(max(0, int(cy-ry)), min(CANVAS_SIZE, int(cy+ry)+1)):
        q = (y+.5-cy)/ry
        if abs(q) >= 1:
            continue
        d = rx * math.sqrt(1-q*q)
        for x in range(max(0, int(cx-d)), min(CANVAS_SIZE, int(cx+d)+1)):
            i = (y*CANVAS_SIZE+x)*3
            for k in range(3):
                CANVAS_PIXELS[i+k] = int(CANVAS_PIXELS[i+k]*(1-alpha)+c[k]*alpha)


def eyes(x, y, gap=30, glance=3):
    for xx in (x-gap/2, x+gap/2):
        outlined_ellipse(xx, y, 11, 14, (255, 253, 226), width=3)
        fill_ellipse(xx+glance, y+1, 4, 7, INK)


def heart(x, y, r=7, c=(214, 68, 70)):
    fill_ellipse(x-r*.48, y-r*.3, r*.58, r*.62, c)
    fill_ellipse(x+r*.48, y-r*.3, r*.58, r*.62, c)
    fill_polygon([(x-r, y-r*.15), (x+r, y-r*.15), (x, y+r*1.15)], c)


def card(cx, cy, tilt=0, suit=True):
    a = math.radians(tilt)
    def rotate_card_point(x, y):
        return (cx+x*math.cos(a)-y*math.sin(a), cy+x*math.sin(a)+y*math.cos(a))
    outlined_polygon([rotate_card_point(-21,-32),rotate_card_point(21,-32),rotate_card_point(21,32),rotate_card_point(-21,32)], (255, 249, 222), 3)
    if suit:
        heart(cx, cy, 11)
    else:
        outlined_polygon([rotate_card_point(0,-12),rotate_card_point(10,0),rotate_card_point(0,12),rotate_card_point(-10,0)], INK, 1)


def chips(x, y, n, c):
    for j in range(n):
        outlined_ellipse(x, y-j*9, 20, 8, c, width=2)
        draw_line(x-10, y-j*9-4, x-10, y-j*9+1, (250,240,207), 3)
        draw_line(x+9, y-j*9-4, x+9, y-j*9+1, (250,240,207), 3)


def draw_scene():
    """Paint the scene in a fixed back-to-front order."""
    fill_rectangle(0, 0, 1024, 1024, (12, 23, 43))
    # A sliver of sleeping kitchen, and the massive refrigerator shell.
    fill_rectangle(0, 868, 1024, 1024, (20, 34, 52))
    draw_line(0, 921, 1024, 921, (34, 49, 65), 3)
    outlined_polygon([(99,58),(821,58),(864,106),(864,959),(99,959),(61,917),(61,101)], (104, 143, 158), 9)
    outlined_polygon([(110,79),(815,79),(831,107),(831,927),(103,927),(83,902),(83,110)], (224,240,229), 6)
    fill_rectangle(113, 112, 805, 906, (113, 151, 165))
    outlined_polygon([(113,112),(170,145),(754,145),(805,112)], (211,231,220), 0)
    outlined_polygon([(113,112),(170,145),(170,859),(113,906)], (183,214,210), 0)
    outlined_polygon([(754,145),(805,112),(805,906),(754,859)], (123,165,178), 0)
    fill_rectangle(170,145,754,860,(133,166,161))
    # Soft bulb pool is deliberately warmer than the open door.
    blend_ellipse(314, 289, 239, 201, (255,239,155), .22)
    blend_ellipse(265, 219, 139, 105, (255,239,168), .25)
    outlined_ellipse(185,163,42,24,(115,143,145),width=4)
    outlined_ellipse(185,168,29,18,(255,224,121),width=3)
    fill_ellipse(185,173,18,10,(255,249,196))
    # Top shelf: clock with hands fixed at three, dozing eggs and cheese.
    outlined_ellipse(499,218,65,65,(113,153,157),width=5)
    outlined_ellipse(494,211,59,59,(255,243,204),width=5)
    for x,y in [(494,163),(542,211),(494,259),(446,211)]:
        fill_ellipse(x,y,3,3,(116,127,125))
    draw_line(494,211,494,172,INK,6)
    draw_line(494,211,528,211,INK,7)
    fill_ellipse(494,211,6,6,(211,94,73))
    # Closed-eye eggs tucked into their carton.
    outlined_polygon([(195,273),(349,273),(337,316),(207,316)],(150,166,143),5)
    for x,y in [(225,266),(274,257),(321,266)]:
        outlined_ellipse(x,y,25,35,(245,224,175),width=4)
        draw_path([(x-11,y),(x-5,y+4),(x+1,y)],width=3)
        draw_path([(x+5,y),(x+11,y+3),(x+16,y-1)],width=3)
    outlined_polygon([(193,285),(349,285),(337,316),(207,316)],(167,184,151),4)
    for x in (227,276,321):
        draw_line(x,292,x,307,(117,142,125),3)
    outlined_polygon([(607,245),(701,271),(701,312),(594,312)],(241,182,65),5)
    outlined_polygon([(607,245),(701,271),(594,279)],(255,222,111),4)
    for x,y,r in [(620,290,8),(676,292,9),(642,269,5)]:
        fill_ellipse(x,y,r,r,(212,143,48))
    draw_path([(641,287),(647,291),(654,287)],width=3)
    draw_path([(666,285),(672,289),(678,285)],width=3)
    # Two glass shelves, each with a dark shadow and a mint edge.
    for y in (320,740):
        fill_rectangle(129,y+7,789,y+22,(112,151,159))
        outlined_polygon([(143,y-9),(771,y-9),(792,y+4),(124,y+4)],(222,241,223),4)
        draw_line(131,y+6,783,y+6,(116,211,204),5)
    # The bulb spills a warm pool over the secret game, inside cool walls.
    blend_ellipse(443, 505, 298, 180, (255,220,139), .20)
    blend_ellipse(446, 546, 245, 115, (255,224,149), .16)
    # Milk, the lookout, peers over the party. Nightcap and flashlight.
    outlined_polygon([(395,400),(395,356),(428,328),(491,346),(516,379),(516,529),(398,529)],(245,244,210),6)
    outlined_polygon([(491,346),(516,379),(516,529),(488,514),(488,380)],(152,200,200),4)
    outlined_polygon([(395,356),(428,328),(491,346),(488,380)],(122,179,183),4)
    outlined_polygon([(395,400),(488,400),(488,440),(395,440)],(107,170,177),0)
    eyes(442,414,32,5)
    draw_path([(428,459),(440,454),(452,458)],width=4)
    outlined_polygon([(410,342),(431,298),(464,305),(487,345)],(89,128,153),5)
    outlined_polygon([(431,298),(479,291),(501,320),(464,305)],(89,128,153),4)
    fill_ellipse(502,321,10,10,(242,229,187))
    fill_polygon([(569,445),(807,349),(807,483),(572,466)],(243,222,147))
    draw_path([(507,461),(536,476),(553,458)],width=7)
    outlined_polygon([(540,441),(572,437),(578,467),(547,471)],(64,91,105),4)
    draw_line(573,440,577,464,(255,247,180),6)
    # Pickles lean out of the open jar to spy on everyone's cards.
    outlined_ellipse(666,541,68,26,(114,150,137),width=4)
    outlined_polygon([(604,409),(604,526),(617,552),(710,552),(730,525),(730,409)],(125,182,151),6)
    outlined_polygon([(617,428),(617,520),(628,536),(704,536),(717,519),(717,428)],(171,202,156),0)
    for x,y,rot in [(638,419,0),(685,402,0)]:
        outlined_ellipse(x,y,22,61,(107,157,77),width=4)
        for dx,dy in [(-7,-26),(9,-8),(-6,20),(7,36)]:
            fill_ellipse(x+dx,y+dy,3,4,(70,120,65))
    eyes(663,405,45,-4)
    outlined_ellipse(665,431,68,14,(193,219,179),width=4)
    draw_line(619,455,619,499,(223,238,203),5)
    # An open rim alone reads clearly; no detached lid above the players.
    # Takeout box: oversized eyebrows and a sly sideways glance.
    draw_line(219,431,185,343,(153,89,56),8)
    draw_line(237,425,226,339,(178,104,61),8)
    outlined_polygon([(189,436),(319,425),(307,579),(210,589)],(247,228,181),6)
    outlined_polygon([(189,436),(211,452),(224,578),(210,589)],(209,174,122),4)
    outlined_polygon([(189,436),(169,416),(220,409),(255,431),(299,400),(335,421),(319,444),(255,452)],(255,245,208),5)
    for x in (225,242,260,278):
        draw_path([(x,432),(x-6,419),(x+5,410)],(214,153,70),4)
    eyes(265,479,36,4)
    draw_line(240,457,252,452,INK,4)
    draw_line(280,452,292,457,INK,4)
    draw_path([(255,518),(266,524),(281,516)],width=4)
    # A small red decorative circle, not lettering.
    outlined_ellipse(261,557,20,16,(211,91,70),width=3)
    # Cake with an unmistakable bite missing in its right edge.
    cake = [(608,443),(677,417),(763,463),(763,478),(743,478),(744,497),(723,502),(729,523),(708,533),(725,552),(739,553),(739,598),(607,575)]
    outlined_polygon(cake,(243,189,121),6)
    fill_polygon([(611,499),(725,523),(708,533),(725,552),(739,552),(739,565),(611,539)],(183,91,70))
    fill_polygon([(611,544),(739,571),(739,585),(611,558)],(255,226,174))
    outlined_polygon([(608,443),(677,417),(763,463),(746,477),(728,472),(716,481),(695,472),(680,481),(658,470),(640,475),(608,464)],(255,235,204),5)
    outlined_ellipse(680,425,16,17,(218,70,70),width=3)
    draw_path([(680,409),(683,398),(693,393)],(77,121,76),3)
    eyes(655,503,36,5)
    draw_line(632,481,645,478,INK,4)
    draw_line(668,479,680,484,INK,4)
    fill_ellipse(662,534,8,10,INK)
    # Oversized crumbs make the scalloped missing bite visible at thumbnail.
    for x,y,r in [(760,520,8),(781,542,7),(758,559,9)]:
        outlined_polygon([(x-r,y-r),(x+r,y-2),(x+2,y+r)],(231,173,97),2)
    # The upside-down storage lid is a broad poker table.
    draw_line(406,666,379,723,INK,15)
    draw_line(566,666,592,723,INK,15)
    outlined_ellipse(466,637,244,91,(35,86,76),width=7)
    outlined_ellipse(466,617,244,87,(214,167,88),width=6)
    outlined_ellipse(466,610,227,72,(47,124,100),width=4)
    fill_ellipse(466,603,201,53,(79,148,107))
    # Community cards, readable red/black suits, and conspicuous chip towers.
    card(411,596,-12)
    card(458,590,0,False)
    card(505,596,12)
    chips(555,643,5,(219,96,77))
    chips(591,623,3,(239,204,113))
    chips(367,640,4,(94,167,181))
    chips(398,657,2,(239,204,113))
    fill_ellipse(477,654,10,6,(239,204,113))
    # Players' arms and private hands sit in front of the lid rim.
    draw_path([(214,511),(187,548),(248,580)],width=8)
    draw_path([(305,512),(333,534),(323,565)],width=8)
    card(287,561,-25,False)
    card(313,562,6)
    fill_ellipse(327,579,10,8,(245,222,172))
    draw_path([(605,468),(579,502),(560,546)],width=7)
    card(551,554,-16)
    card(577,556,12,False)
    fill_ellipse(549,579,10,8,(106,154,79))
    # Cake hides a stolen chip behind its back with a guilty sideways glance.
    draw_path([(732,546),(779,570),(780,594),(757,595)],width=7)
    outlined_ellipse(762,596,19,9,(218,94,76),width=3)
    draw_line(754,590,754,596,(255,237,190),3)
    draw_path([(615,539),(603,551),(614,565)],width=6)
    # Crisper drawer: sleepy carrot startled awake by the clandestine game.
    outlined_polygon([(147,785),(771,785),(756,890),(161,890)],(126,172,181),5)
    outlined_polygon([(161,798),(753,798),(741,873),(174,873)],(156,195,195),3)
    fill_ellipse(438,851,225,20,(138,182,180))
    for pts in [[(252,823),(235,780),(258,799)],[(253,822),(269,777),(272,809)],[(254,819),(294,794),(280,824)]]:
        outlined_polygon(pts,(75,133,103),3)
    outlined_polygon([(238,820),(282,829),(266,879)],(233,145,72),4)
    eyes(259,838,17,0)
    fill_rectangle(363,797,555,811,(112,160,168))
    draw_line(386,800,532,800,(208,228,215),5)
    # Condensation on the interior, sparse enough to leave a quiet background.
    for x,y,r in [(138,365,4),(151,389,3),(775,240,4),(776,267,3),(143,672,4),(764,701,3)]:
        fill_ellipse(x,y,r,r*1.6,(223,239,224))
    # Swung-open door, seen in perspective, with deep bottle pockets.
    outlined_polygon([(821,85),(983,161),(983,956),(821,929)],(210,231,221),8)
    outlined_polygon([(843,125),(959,181),(959,917),(843,895)],(143,181,185),5)
    outlined_polygon([(843,125),(866,151),(866,893),(843,895)],(238,243,223),3)
    for y in (344,608,838):
        outlined_polygon([(851,y-33),(967,y-5),(967,y+38),(851,y+14)],(206,226,211),5)
        outlined_polygon([(858,y-22),(957,y),(957,y+19),(858,y)],(167,200,195),0)
    # Tall sauce bottle in the top door pocket.
    outlined_polygon([(882,254),(882,219),(901,212),(920,221),(920,261),(933,277),(933,332),(878,318),(878,273)],(187,109,67),4)
    outlined_polygon([(880,213),(920,221),(920,240),(880,231)],(221,180,99),4)
    outlined_polygon([(888,274),(923,283),(923,308),(888,300)],(249,217,153),3)
    # Two jars; the spare bottle is omitted to keep the door quiet.
    outlined_polygon([(878,490),(913,498),(913,582),(878,574)],(118,155,94),4)
    outlined_polygon([(873,480),(917,491),(917,506),(873,495)],(224,192,109),4)
    outlined_polygon([(880,751),(936,764),(936,820),(880,808)],(208,147,74),4)
    outlined_polygon([(876,741),(941,756),(941,771),(876,756)],(107,142,145),4)
    # Foreground door lip completes the frame.
    draw_line(978,169,978,945,(239,242,218),8)
    draw_line(826,101,826,920,(246,247,226),8)


def downsample_canvas():
    """Average each 2 by 2 RGB block with the original rounding rule."""
    out = bytearray(IMAGE_SIZE*IMAGE_SIZE*3)
    for y in range(IMAGE_SIZE):
        a, b = y*2*CANVAS_SIZE*3, (y*2+1)*CANVAS_SIZE*3
        dest = y*IMAGE_SIZE*3
        for x in range(IMAGE_SIZE):
            i = x*6
            j = dest+x*3
            for k in range(3):
                out[j+k] = (CANVAS_PIXELS[a+i+k]+CANVAS_PIXELS[a+i+3+k]+CANVAS_PIXELS[b+i+k]+CANVAS_PIXELS[b+i+3+k]+2)//4
    return out


def encode_png(data, width, height):
    """Encode RGB pixels as deterministic filter-zero PNG scanlines."""
    def chunk(tag, body):
        return struct.pack('>I',len(body))+tag+body+struct.pack('>I',zlib.crc32(tag+body)&0xffffffff)
    raw = b''.join(b'\0'+data[y*width*3:(y+1)*width*3] for y in range(height))
    return PNG_SIGNATURE+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b'')


def validate_png(encoded):
    """Assert the PNG signature, header dimensions, and competition limits."""
    assert encoded.startswith(PNG_SIGNATURE), 'Invalid PNG signature'
    assert len(encoded) >= 33 and encoded[12:16] == b'IHDR', 'Missing PNG header'
    width, height = struct.unpack('>II', encoded[16:24])
    assert 0 < width <= MAX_PNG_DIMENSION, 'PNG width exceeds competition limits'
    assert 0 < height <= MAX_PNG_DIMENSION, 'PNG height exceeds competition limits'
    assert len(encoded) <= MAX_PNG_BYTES, 'PNG exceeds competition size limit'
    return width, height


def write_validated_png(target, encoded):
    """Validate in memory and on disk, checking the written bytes match."""
    dimensions = validate_png(encoded)
    with open(target, 'wb') as output_file:
        output_file.write(encoded)
    with open(target, 'rb') as output_file:
        written = output_file.read()
    validate_png(written)
    assert written == encoded, 'Written PNG differs from encoded bytes'
    return dimensions


def main():
    draw_scene()
    pixels = downsample_canvas()
    encoded = encode_png(pixels, IMAGE_SIZE, IMAGE_SIZE)
    output = os.environ.get('MAKEFUN_OUTPUT_DIR','/output')
    os.makedirs(output,exist_ok=True)
    target = os.path.join(output,'entry.png')
    width, height = write_validated_png(target, encoded)
    # Optional review artifact is always outside the entry output directory.
    if '--thumbnail' in sys.argv:
        thumb = bytearray(128*128*3)
        for y in range(128):
            for x in range(128):
                for k in range(3):
                    total = sum(pixels[((y*8+dy)*IMAGE_SIZE+x*8+dx)*3+k] for dy in range(8) for dx in range(8))
                    thumb[(y*128+x)*3+k] = (total+32)//64
        write_validated_png('/tmp/fridge-thumb.png', encode_png(thumb, 128, 128))
    print(f'{target}: {width}x{height}, {len(encoded)} bytes')


if __name__ == '__main__':
    main()
