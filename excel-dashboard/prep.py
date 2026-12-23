"""Clean the Germany and France sales, name the products, give each a category."""
import re
from pathlib import Path
from urllib.request import urlretrieve

import pandas as pd

RAW = Path(__file__).parent / 'data' / 'raw' / 'online-retail.csv'
URL = ('https://raw.githubusercontent.com/databricks/Spark-The-Definitive-Guide/'
       'master/data/retail-data/all/online-retail-dataset.csv')
if not RAW.exists():
    RAW.parent.mkdir(parents=True, exist_ok=True)
    urlretrieve(URL, RAW)
r = pd.read_csv(RAW, encoding='latin-1', dtype={'InvoiceNo': str, 'StockCode': str})
d = r[r.Country.isin(['Germany', 'France'])].copy()
steps = [('Lines in the original file', len(d))]
def drop(mask, label):
    global d
    steps.append((label, int(mask.sum()))); d = d[~mask]
drop(d.duplicated(), 'Repeated lines')
canc = d[d.InvoiceNo.str.startswith('C')]
drop(d.InvoiceNo.str.startswith('C'), 'Cancellation lines')
drop(d.CustomerID.isna(), 'Lines with no customer number')
drop(~d.StockCode.str.match(r'^\d{5}'), 'Postage, fees and samples')
drop((d.Quantity <= 0) | (d.UnitPrice <= 0), 'Lines with no quantity or no price')
d['day'] = pd.to_datetime(d.InvoiceDate, format='%m/%d/%Y %H:%M').dt.normalize()
canc = canc.assign(day=pd.to_datetime(canc.InvoiceDate, format='%m/%d/%Y %H:%M').dt.normalize())
last = {}
for c in canc.itertuples():
    k = (c.CustomerID, c.StockCode, c.UnitPrice, -c.Quantity); last[k] = max(last.get(k, c.day), c.day)
drop(pd.Series([last.get((x.CustomerID, x.StockCode, x.UnitPrice, x.Quantity), pd.Timestamp(0)) >= x.day
                for x in d.itertuples()], index=d.index), 'Sales cancelled in full later')
steps.append(('Lines used in this workbook', len(d)))

RULES = [  # first match wins; words come from the product name
 ('Christmas', r'CHRISTMAS|XMAS|SANTA|REINDEER|ADVENT|SNOWMAN|NOEL|SNOWFLAKE|\bFAIRY LIGHT|ROBIN\b|ANGEL'),
 ('Bags & travel', r'\bBAGS?\b|SHOPPER|RUCKSACK|BACKPACK|PURSE|LUGGAGE|PASSPORT|UMBRELLA|PARASOL|SUITCASE|WASHBAG|HOLDALL|WALLET'),
 ('Lunch & picnic', r'LUNCH|SNACK|PICNIC|WATER BOTTLE|DRINK|BEAKER|FLASK|CUTLERY'),
 ('Kitchen & baking', r'CAKE|BAK(E|ING)\b|\bTEA\b|TEAPOT|TEACUP|MUGS?\b|\bCUPS?\b|BOWL|PLATES?\b|JUG|JAM|JAR|JELLY|APRON|KITCHEN|SPOON|COOK|EGG|COASTER|TEA TOWEL|PANTRY|SCALES|TOAST|SUGAR|RECIPE|COFFEE|COLANDER|TRAY|SAUCER|ICE CREAM|ICE LOLLY|\bLOLLY|BREAD|NAPKINS?|DISH|GLASS(ES)?\b|TUMBLER|PLACEMAT|OVEN|DOIL|POPCORN|BOTTLE|CHOPSTICK|BUTTER|MEASURING|TABLECLOTH|PEPPER|RAMEKIN|TRIVET|WHISK|CANNISTER|MILK|CHILLI|TEASPOON|STRAWS|CAKESTAND|FONDUE'),
 ('Toys & children', r'CHILD|GIRL|BOY\b|SPACEBOY|DOLL|PLAYHOUSE|TOY|GAME|PUZZLE|JIGSAW|BABY|SKITTLES|HARMONICA|MAGIC|DOMINO|KIDS|TEDDY|BINGO|SPINNING|YO.?YO|NAUGHTS|SOLDIER|GUMBALL|SKIPPING|FELTCRAFT|NURSERY|BABUSHKA|INFLATABLE|LUDO|SNAKES|BUILDING BLOCK|TRAFFIC|MONEY ?BA?N?O?X?K?|SOFT|BALLOON FLYER|SEW|BLOCK WORD (?!LOVE|HOME)|SPACE'),
 ('Stationery & gift wrap', r'WRAP|CARD\b|CARDS|PEN\b|PENS|PENCIL|NOTEBOOK|STICKER|RIBBON|GIFT|PAPER|STATIONERY|RUBBER|ERASER|RULER|CHALK|TAPE|STAMP|SCRAPBOOK|JOURNAL|MEMO|LETTER|CALCULATOR|TISSUE|ENVELOPE|POSTCARD|TAGS?\b|PLANNER|DIARY|SKETCHBOOK|PAINT'),
 ('Party', r'PARTY|BUNTING|GARLAND|BALLOON|BIRTHDAY|CONFETTI|FLAG'),
 ('Clocks & lighting', r'CLOCK|LIGHT|LAMP|CANDLE|LANTERN|\bLED\b|T-?LIGHT|CHANDELIER|TORCH|BULB'),
 ('Storage', r'\bBOX(ES)?\b|STORAGE|TINS?\b|DRAWER|BASKET|CABINET|CRATE|RACK|HOOK|HANGER|\bBIN\b|HOLDER|TIDY|SHELF|BUCKET|CHEST'),
 ('Beauty & wellbeing', r'PLASTER|SOAP|BATH|MIRROR|SEWING|MANICURE|WARMER|HOT WATER|TOWEL|SPONGE|COSMETIC|HAND|NAIL|BRUSH|TISSUES|EYE MASK|LIP'),
 ('Home & garden', r'GARDEN|PLANT|BIRD|SEED|FLOWER|HERB|GREENHOUSE|WATERING|GNOME|THERMOMETER|FEEDER'),
 ('Beauty & wellbeing', r'NECKLACE|EARRING|BRACELET|RING\b|BROOCH|JEWEL|BANGLE|HAIR|CHARM|KEY.?RING|DIAMANTE|TRINKET'),
 ('Home & garden', r'.'),
]
best = (d.assign(n=d.Description.str.strip().str.replace(r'\s+', ' ', regex=True))
         .groupby('StockCode').n.agg(lambda s: s.value_counts().sort_index().sort_values(ascending=False, kind='stable').index[0]))
def nice(t):
    t = t.capitalize().replace('Set of4','Set of 4').strip(' ,.')
    t = re.sub(r'\bset of ?(\d)', r'set of \1', t); t = re.sub(r'^Set of ?(\d)', r'Set of \1', t)
    t = t.replace('*', '')
    for a, b in (('christmas','Christmas'),('london','London'),('paris','Paris'),('english','English'),('french','French'),('i love','I love'),(' led ',' LED '),('t-light','T-light')): t = t.replace(a, b)
    return t[0].upper()+t[1:]
prod = pd.DataFrame({'code': best.index, 'raw': best.values})
def cat(t):
    t = t.upper()
    if 'HOT WATER BOTTLE' in t or 'PLASTERS' in t or 'HAND WARMER' in t: return 'Beauty & wellbeing'
    if 'PAPER CHAIN' in t: return 'Party' if not re.search('CHRISTMAS',t) else 'Christmas'
    if 'MAGNET' in t or 'DOORMAT' in t or 'ACAPULCO' in t or 'SIGN' in t.split(): return 'Home & garden'
    if 'CHRISTMAS' in t or "50'S XMAS" in t: return 'Christmas'
    if 'CRACKER' in t or 'BUNTING' in t or 'PARTY CANDLE' in t: return 'Party'
    if 'COAT RACK' in t or 'HANGER' in t or 'TRINKET BOX' in t or 'STORAGE' in t: return 'Storage'
    if 'EXERCISE BOOK' in t or 'COLOURING SET' in t or 'SPACEBOY PEN' in t: return 'Stationery & gift wrap'
    if 'CLOTHES PEG' in t or 'SEAT CUSHION' in t: return 'Home & garden'
    if 'PETIT FOUR' in t or 'FRYING PAN' in t: return 'Kitchen & baking'
    if 'HOTTIE' in t: return 'Beauty & wellbeing'
    if 'CAKE CASES' in t or 'EGG CUP' in t: return 'Kitchen & baking'
    if 'KNICK KNACK' in t: return 'Storage'
    if 'ALARM CLOCK' in t: return 'Clocks & lighting'
    return next(c for c, p in RULES if re.search(p, t))
prod['category'] = prod.raw.map(cat)
prod['name'] = prod.raw.map(nice)
dup = prod.name.str.lower().duplicated(keep=False)
prod.loc[dup, 'name'] = prod.name[dup] + ' (' + prod.code[dup] + ')'
assert not prod.name.str.lower().duplicated().any()
d = d.merge(prod[['code','name','category']], left_on='StockCode', right_on='code')
d['invoice'] = d.InvoiceNo.astype(int); d['customer'] = 'Customer ' + d.CustomerID.astype(int).astype(str)
d['amount'] = (d.Quantity * d.UnitPrice).round(2)
d = d.sort_values(['day','invoice','name'], kind='stable')
if __name__ == '__main__':
    print(steps)
    print(d.groupby('category').amount.agg(['sum', 'size']).sort_values('sum', ascending=False))
