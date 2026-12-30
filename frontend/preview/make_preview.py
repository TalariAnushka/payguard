"""Preview render of the PayGuard checkout app (checkout + receipt phones).
Faithful PIL render mirroring the React UI; headless Chrome is blocked here."""
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 980
INK, MUTED, PINK, LINE, SOFT = (28,25,23), (120,113,108), (232,67,147), (236,228,232), (253,240,246)
GREEN, GREEN_BG = (19,122,63), (232,248,239)

def font(size, bold=False):
    name = 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
    return ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/{name}', size)

img = Image.new('RGB', (W, H), (253, 243, 248))
d = ImageDraw.Draw(img)

def phone(x, title):
    d.rounded_rectangle([x, 40, x+460, 900], 54, fill=(23,19,26))
    d.rounded_rectangle([x+12, 52, x+448, 888], 44, fill=(255,255,255))
    d.rounded_rectangle([x+175, 66, x+285, 92], 13, fill=(23,19,26))
    d.text((x+36, 116), 'PayGuard', font=font(26, True), fill=INK)
    d.rounded_rectangle([x+286, 116, x+424, 146], 15, fill=GREEN_BG)
    d.text((x+300, 122), 'Live - Spring', font=font(16, True), fill=GREEN)
    d.text((x+36, 926), title, font=font(19, True), fill=MUTED)
    # bottom nav
    d.line([x+12, 812, x+448, 812], fill=LINE, width=2)
    d.text((x+86, 830), 'Checkout', font=font(17, True), fill=PINK)
    d.text((x+300, 830), 'History', font=font(17, True), fill=(184,174,180))
    return x + 36

# --- Phone 1: checkout ---
x = phone(50, 'Checkout - UPI / card, Pay Rs 500')
d.text((x, 172), 'Checkout', font=font(38, True), fill=INK)
d.text((x, 222), 'Pay once. Never twice.', font=font(19), fill=MUTED)
d.rounded_rectangle([x, 266, x+388, 492], 22, outline=LINE, width=2)
items = [('Wireless earbuds', 'Demo Shop - Order #1042', 'Rs 500', True),
         ('Notebook set', 'Demo Shop - Order #1043', 'Rs 199', False),
         ('Backpack', 'Demo Shop - Order #1044', 'Rs 1,299', False)]
y = 282
for name, note, amt, sel in items:
    if sel:
        d.rounded_rectangle([x+10, y-6, x+378, y+52], 16, fill=SOFT, outline=(246,195,218), width=2)
    d.text((x+22, y), name, font=font(20, True), fill=INK)
    d.text((x+22, y+27), note, font=font(15), fill=MUTED)
    d.text((x+378-d.textlength(amt, font=font(20, True))-14, y+4), amt, font=font(20, True), fill=INK)
    y += 62
d.line([x+16, y-2, x+372, y-2], fill=LINE, width=2)
d.text((x+22, y+8), 'Total', font=font(20), fill=INK)
d.text((x+300, y+8), 'Rs 500', font=font(21, True), fill=INK)
d.text((x, 508), 'PAY WITH', font=font(15, True), fill=MUTED)
for i, (m, sub, sel) in enumerate([('UPI', 'ann@okbank', True), ('Card', '.. 4242', False)]):
    bx = x + i*198
    d.rounded_rectangle([bx, 534, bx+188, 606], 18, fill=SOFT if sel else (255,255,255),
                        outline=PINK if sel else LINE, width=3 if sel else 2)
    d.text((bx+18, 546), m, font=font(21, True), fill=INK)
    d.text((bx+18, 574), sub, font=font(15), fill=MUTED)
d.rounded_rectangle([x, 620, x+388, 656], 12, fill=(250,247,249), outline=LINE, width=2)
d.text((x+14, 629), 'Idempotency-Key: order-x8k2p9qa', font=font(16), fill=MUTED)
d.rounded_rectangle([x, 670, x+388, 734], 18, fill=PINK)
t = 'Pay Rs 500'; d.text((x+194-d.textlength(t, font=font(24, True))/2, 688), t, font=font(24, True), fill=(255,255,255))
d.rounded_rectangle([x, 748, x+388, 796], 16, outline=(242,201,198), width=2)
t = 'Simulate: kill server mid-payment'
d.text((x+194-d.textlength(t, font=font(17, True))/2, 762), t, font=font(17, True), fill=(179,38,30))

# --- Phone 2: receipt ---
x = phone(570, 'Receipt - duplicate blocked, charged once')
d.ellipse([x+146, 190, x+242, 286], fill=GREEN_BG)
d.text((x+178, 212), '✓', font=font(52, True), fill=GREEN)
t = 'Payment successful'
d.text((x+194-d.textlength(t, font=font(33, True))/2, 308), t, font=font(33, True), fill=INK)
d.rounded_rectangle([x+82, 362, x+306, 402], 10, outline=PINK, width=3)
t = 'DUPLICATE BLOCKED'
d.text((x+194-d.textlength(t, font=font(18, True))/2, 371), t, font=font(18, True), fill=PINK)
rows = [('Charged', 'Rs 500 x 1'), ('Double charges', '0'), ('Method', 'UPI'),
        ('Payment ID', 'pay_8f31ac'), ('Key', 'order-x8k2p9qa'), ('Status', 'SUCCESS')]
d.rounded_rectangle([x, 432, x+388, 700], 22, outline=LINE, width=2)
y = 452
for k, v in rows:
    d.text((x+22, y), k, font=font(18), fill=MUTED)
    d.text((x+366-d.textlength(v, font=font(18, True)), y), v,
           font=font(18, True), fill=GREEN if v == 'SUCCESS' else INK)
    y += 42
    if k != 'Status':
        d.line([x+22, y-8, x+366, y-8], fill=LINE, width=1)
d.rounded_rectangle([x, 724, x+388, 788], 18, fill=PINK)
t = 'New order'; d.text((x+194-d.textlength(t, font=font(23, True))/2, 741), t, font=font(23, True), fill=(255,255,255))

img.save('app.png')
print('app.png', img.size)
