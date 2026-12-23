"""Write the workbook. Run it as: python build.py
It writes the file, lets LibreOffice compute every formula, then writes it again with the
computed values stored inside, so previews that cannot calculate still show the numbers."""
import os, subprocess, sys, tempfile
from datetime import datetime

import xlsxwriter
from openpyxl import load_workbook
from openpyxl.utils.datetime import to_excel
from prep import d, prod, steps
OUT = os.path.dirname(os.path.abspath(__file__)) + '/Sales_Dashboard_Sample.xlsx'
vals = {}
if len(sys.argv) > 1:                      # second pass: store the computed values
    wb0 = load_workbook(sys.argv[1], data_only=True)
    vals = {w.title: w for w in wb0}
INK, SOFT, LINE, ACC, FILL, INP = '#1F2933', '#5B6770', '#D5DBE0', '#1F6F78', '#F3F6F7', '#FFF7DB'
wb = xlsxwriter.Workbook(OUT)
wb.set_properties({'title': 'Sales dashboard sample', 'author': 'Mohamed Aziz Jabari'})
wb.set_calc_mode('auto')
F = lambda **k: wb.add_format({'font_name': 'Arial', 'font_size': 10, 'font_color': INK, 'valign': 'vcenter', **k})
wb.formats[0].set_font_name('Arial'); wb.formats[0].set_font_size(10)
D, N, S, P, C, W = [wb.add_worksheet(n) for n in ('Dashboard', 'Notes', 'Sales', 'Products', 'Customers', 'Workings')]
def fx(ws, cell, f, fmt=None):
    v = vals[ws.name][cell].value if vals else 0
    if isinstance(v, datetime): v = to_excel(v)       # Excel stores dates as numbers
    ws.write_formula(cell, f, fmt, '' if v is None else v)
base, money, date, num = F(), F(num_format='#,##0.00'), F(num_format='dd mmm yyyy', align='left'), F(num_format='#,##0')
hin, hcalc = F(bold=True, font_color='white', bg_color=ACC), F(bold=True, bg_color=LINE)

# ---- Sales ---------------------------------------------------------------
T = 'Sales[[#This Row],[%s]]'
MON = lambda c: 'CHOOSE(MONTH(%s),"Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec")' % c
rows = d[['day','invoice','customer','Country','name','Quantity','UnitPrice']]
n = len(rows)
calc = {
 'Amount': f"={T%'Quantity'}*{T%'Price'}",
 'Category': f"=IFERROR(INDEX(Products[Category],MATCH({T%'Product'},Products[Product],0)),\"Not listed\")",
 'Shown': f"=IF(AND(OR(pick_country=\"All\",{T%'Country'}=pick_country),OR(pick_category=\"All\",{T%'Category'}=pick_category),"
          f"OR(pick_customer=\"All\",{T%'Customer'}=pick_customer),OR(pick_product=\"All\",IF(product_is_exact,{T%'Product'}=pick_product,"
          f"ISNUMBER(SEARCH(pick_product,{T%'Product'}))))),{T%'Amount'},0)",
 'Order shown': f"=IF({T%'Shown'}>0,{T%'Invoice'},\"\")"}
S.add_table(0, 0, n, 10, {'name': 'Sales', 'style': None, 'columns':
  [{'header': h, 'header_format': hin, 'format': f} for h, f in (('Date', date), ('Invoice', base), ('Customer', base), ('Country', base), ('Product', base), ('Quantity', num), ('Price', money))] +
  [{'header': h, 'header_format': hcalc, 'format': money if h in ('Amount', 'Shown') else base, 'formula': f} for h, f in calc.items()]})
for i, (day, inv, cu, co, na, q, p) in enumerate(rows.itertuples(index=False), 1):
    S.write_datetime(i, 0, day.to_pydatetime(), date); S.write_number(i, 1, inv, base); S.write_string(i, 2, cu, base)
    S.write_string(i, 3, co, base); S.write_string(i, 4, na, base); S.write_number(i, 5, q, num); S.write_number(i, 6, p, money)
    for c, (h, f) in zip('HIJK', calc.items()):
        fx(S, f'{c}{i+1}', f, money if c in 'HJ' else base)
for c, w in zip('ABCDEFGHIJK', (13, 10, 17, 12, 42, 10, 9, 11, 23, 11, 13)): S.set_column(f'{c}:{c}', w)
S.freeze_panes(1, 0)

# ---- Products, Customers ---------------------------------------------------
def dim(ws, name, cols, data):
    k = len(data); key = cols[0]; m = len(cols)
    c1 = f"=SUMIFS(Sales[Shown],Sales[{key}],{name}[[#This Row],[{key}]])"
    c2 = f"={name}[[#This Row],[Sales shown]]+ROW()/10^9"
    ws.add_table(0, 0, k, m+1, {'name': name, 'style': None, 'columns': [{'header': h, 'header_format': hin, 'format': base} for h in cols] +
        [{'header': 'Sales shown', 'header_format': hcalc, 'format': money, 'formula': c1}, {'header': 'Order key', 'header_format': hcalc, 'format': money, 'formula': c2}]})
    for i, r in enumerate(data, 1):
        for j, v in enumerate(r): ws.write(i, j, v, base)
        fx(ws, f'{chr(65+m)}{i+1}', c1, money); fx(ws, f'{chr(66+m)}{i+1}', c2, money)
    ws.freeze_panes(1, 0)
used = prod[prod.code.isin(d.StockCode)].sort_values('name', key=lambda s: s.str.lower())
dim(P, 'Products', ['Product', 'Category'], used[['name', 'category']].values.tolist())
P.set_column('A:A', 44); P.set_column('B:B', 24); P.set_column('C:D', 14)
cust = sorted(d.customer.unique())
dim(C, 'Customers', ['Customer'], [[x] for x in cust])
C.set_column('A:A', 20); C.set_column('B:C', 14)

# ---- Workings --------------------------------------------------------------
head, cats, countries = F(bold=True), sorted(used.category.unique()), ['France', 'Germany']
W.set_column('A:A', 26); W.set_column('B:B', 40); W.set_column('C:M', 15)
W.write('A1', 'This sheet feeds the dashboard. Nothing here needs editing, except to add a category or a country to the lists.', F(font_color=SOFT))
W.write('A3', 'Filter', head); W.write('B3', 'Value used', head)
for i, (l, nm, src) in enumerate((('Country', 'pick_country', 'B6'), ('Category', 'pick_category', 'E6'), ('Product', 'pick_product', 'H6'), ('Customer', 'pick_customer', 'K6')), 4):
    W.write(f'A{i}', l, base); fx(W, f'B{i}', f"=IF(TRIM(Dashboard!${src[0]}$6)=\"\",\"All\",TRIM(Dashboard!${src[0]}$6))", base)
    wb.define_name(nm, f'=Workings!$B${i}')
W.write('A8', 'Product is a full name', base); fx(W, 'B8', '=ISNUMBER(MATCH(pick_product,Products[Product],0))', base); wb.define_name('product_is_exact', '=Workings!$B$8')
kp = [('Sales shown', '=SUM(Sales[Shown])', money), ('Orders shown', '=IF(B9=0,0,SUMPRODUCT(--(FREQUENCY(Sales[Order shown],Sales[Order shown])>0)))', num),
      ('Customers shown', '=COUNTIF(Customers[Sales shown],">0")', num), ('Units shown', '=SUMIFS(Sales[Quantity],Sales[Shown],">0")', num),
      ('First sale', '=MIN(Sales[Date])', date), ('Last sale', '=MAX(Sales[Date])', date),
      ('Products not in list', '=COUNTIF(Sales[Category],"Not listed")', num), ('Sales with no listed customer', '=SUM(Sales[Shown])-SUM(Customers[Sales shown])', money)]
for i, (l, f, fm) in enumerate(kp, 9): W.write(f'A{i}', l, base); fx(W, f'B{i}', f, fm)
bm = 'INDEX(A20:A32,MATCH(MAX(C20:C32),C20:C32,0))'
W.write('A17', 'Best month', base); fx(W, 'B17', f'={MON(bm)}&" "&YEAR({bm})', base)
W.write('A19', 'Month', head); W.write('B19', 'Label', head); W.write('C19', 'Sales', head)
for i in range(13):
    r = 20+i
    fx(W, f'A{r}', f'=DATE(YEAR($B$14),MONTH($B$14)-{12-i},1)', date); fx(W, f'B{r}', f'={MON(f"A{r}")}&" "&RIGHT(YEAR(A{r}),2)', base)
    fx(W, f'C{r}', f'=SUMIFS(Sales[Shown],Sales[Date],">="&A{r},Sales[Date],"<"&EDATE(A{r},1))', money)
W.write_row('E19', ['Category list', 'Sales', 'Order key'], head); W.write_row('I19', ['Category', 'Sales'], head)
NC = 15                                   # room for three more categories
for i in range(NC):
    r = 20+i
    W.write(f'E{r}', cats[i] if i < len(cats) else '', base)
    fx(W, f'F{r}', f'=IF(E{r}="",0,SUMIFS(Sales[Shown],Sales[Category],E{r}))', money); fx(W, f'G{r}', f'=F{r}+ROW()/10^9', money)
    if i < 12:
        fx(W, f'J{r}', f'=INDEX($F$20:$F${19+NC},MATCH(LARGE($G$20:$G${19+NC},{i+1}),$G$20:$G${19+NC},0))', money)
        fx(W, f'I{r}', f'=IF(J{r}>0,INDEX($E$20:$E${19+NC},MATCH(LARGE($G$20:$G${19+NC},{i+1}),$G$20:$G${19+NC},0)),"")', base)
for col, t, k in (('A', 'Products', 'Product'), ('E', 'Customers', 'Customer')):
    a, b = col, chr(ord(col)+1); W.write(f'{a}38', f'Top 10 {t.lower()}', head); W.write(f'{b}38', 'Sales', head)
    for i in range(10):
        r = 39+i; m = f'MATCH(LARGE({t}[Order key],{i+1}),{t}[Order key],0)'
        fx(W, f'{b}{r}', f'=IFERROR(INDEX({t}[Sales shown],{m}),0)', money); fx(W, f'{a}{r}', f'=IF({b}{r}>0,INDEX({t}[{k}],{m}),"")', base)
# lists for the drop-downs, with All on top
W.write_row('P1', ['Countries', 'Categories', 'Products', 'Customers'], head); W.set_column('P:S', 26)
W.write_column('P2', ['All']+countries, base)
fx(W, 'Q2', '="All"', base)
for i in range(NC): fx(W, f'Q{3+i}', f'=IF(E{20+i}="","",E{20+i})', base)
for col, t, k, m in (('R', 'Products', 'Product', 4000), ('S', 'Customers', 'Customer', 1500)):
    W.write(f'{col}2', 'All', base)
    for i in range(1, m+1): fx(W, f'{col}{i+2}', f'=IF({i}>ROWS({t}[{k}]),"",INDEX({t}[{k}],{i}))', base)
wb.define_name('list_country', '=OFFSET(Workings!$P$2,0,0,COUNTA(Workings!$P$2:$P$60),1)')
wb.define_name('list_category', f'=OFFSET(Workings!$Q$2,0,0,1+COUNTIF(Workings!$E$20:$E${19+NC},"?*"),1)')
wb.define_name('list_product', '=OFFSET(Workings!$R$2,0,0,1+MIN(4000,ROWS(Products[Product])),1)')
wb.define_name('list_customer', '=OFFSET(Workings!$S$2,0,0,1+MIN(1500,ROWS(Customers[Customer])),1)')

# ---- Dashboard ---------------------------------------------------------------
D.hide_gridlines(2); D.set_column('A:A', 2); D.set_column('B:M', 11.3); D.set_column('N:N', 2)
D.set_row(0, 8); D.set_row(1, 30); D.set_row(3, 8); D.set_row(5, 24); D.set_row(7, 8); D.set_row(8, 18); D.set_row(9, 32); D.set_row(10, 8); D.set_row(11, 20); D.set_row(12, 6)
D.write('B2', 'Sales dashboard', F(font_size=20, bold=True))
fx(D, 'B3', '="Sales to Germany and France, "&' + '&" to "&'.join(f'DAY({c})&" "&{MON(c)}&" "&YEAR({c})' for c in ('Workings!B13','Workings!B14')) + '&", in British pounds"', F(font_color=SOFT))
inp = F(bg_color=INP, border=1, border_color='#D9C47A', indent=1, font_size=11, shrink=True)
for (a, b), l, nm, hint in ((('B','D'), 'Country', 'list_country', 'Pick from the list'), (('E','G'), 'Category', 'list_category', 'Pick from the list'),
                       (('H','J'), 'Product', 'list_product', 'Pick one, or type a word such as umbrella'), (('K','M'), 'Customer', 'list_customer', 'Pick from the list')):
    D.write(f'{a}5', l, F(bold=True)); D.merge_range(f'{a}6:{b}6', 'All', inp)
    D.data_validation(f'{a}6', {'validate': 'list', 'source': f'={nm}', **({'error_type': 'information', 'show_error': False} if l == 'Product' else
        {'error_title': l, 'error_message': 'Please pick a name from the list, or All.'})})
    D.write(f'{a}7', hint, F(font_size=9, font_color=SOFT))
kl, kv = F(font_color=SOFT, bg_color=FILL, indent=1), dict(font_size=18, bold=True, bg_color=FILL, indent=1, align='left')
for (a, b), l, f, nf in ((('B','D'), 'Sales', '=Workings!B9', '"£"#,##0'), (('E','F'), 'Orders', '=Workings!B10', '#,##0'), (('G','I'), 'Average order', '=IF(Workings!B10=0,0,Workings!B9/Workings!B10)', '"£"#,##0'),
                   (('J','K'), 'Customers', '=Workings!B11', '#,##0'), (('L','M'), 'Units', '=Workings!B12', '#,##0')):
    D.merge_range(f'{a}9:{b}9', l, kl); fm = F(num_format=nf, **kv); D.merge_range(f'{a}10:{b}10', '', fm); fx(D, f'{a}10', f, fm)
D.merge_range('B12:M12', '', F(bold=True))
fx(D, 'B12', '=IF(Workings!B15>0,"Sales lines with a product missing from the Products sheet: "&Workings!B15&". Add it there.",'
   'IF(ABS(Workings!B16)>0.005,"Some sales have a customer missing from the Customers sheet. Add it there.",'
   'IF(Workings!B9=0,"No sales match these filters. Set one of them back to All.",'
   '"Best month: "&Workings!B17&", £"&FIXED(MAX(Workings!C20:C32),0)&"."'
   '&IF(Workings!B11>10," The 10 biggest customers bring "&ROUND(100*SUM(Workings!F39:F48)/Workings!B9,0)&"% of these sales.",""))))', F(bold=True))
D.conditional_format('B12:M12', {'type': 'formula', 'criteria': '=OR(Workings!$B$15>0,ABS(Workings!$B$16)>0.005,Workings!$B$9=0)', 'format': wb.add_format({'font_color': '#B42318'})})
ft = lambda s=9, c=INK, b=False: {'name': 'Arial', 'size': s, 'color': c, 'bold': b}
def chart(kind, title, cat, val, pos, h):
    ch = wb.add_chart({'type': kind})
    ch.add_series({'name': title, 'categories': f'=Workings!{cat}', 'values': f'=Workings!{val}', 'fill': {'color': ACC}, 'gap': 45,
        **({'data_labels': {'value': True, 'num_format': '"£"#,##0;;', 'font': ft()}} if kind == 'bar' else {})})
    ch.set_title({'name': title, 'name_font': ft(12, INK, True), 'overlay': False, 'layout': {'x': 0.02, 'y': 0.02}}); ch.set_legend({'none': True})
    if kind == 'bar':
        ch.set_y_axis({'reverse': True, 'interval_unit': 1, 'num_font': ft(), 'line': {'color': LINE}, 'major_tick_mark': 'none'})
        ch.set_x_axis({'visible': False, 'major_gridlines': {'visible': False}, 'min': 0})
        x = 0.46 if 'product' in title else 0.36      # product names need more room
        ch.set_plotarea({'layout': {'x': x, 'y': 0.13, 'width': 0.88-x, 'height': 0.84}})
    else:
        ch.set_x_axis({'num_font': ft(9, SOFT), 'line': {'color': LINE}, 'major_tick_mark': 'none'})
        ch.set_y_axis({'num_font': ft(9, SOFT), 'num_format': '"£"#,##0', 'major_gridlines': {'visible': True, 'line': {'color': '#E6EAED', 'width': 0.75}}, 'line': {'none': True}, 'min': 0})
    ch.set_chartarea({'border': {'color': LINE}}); ch.set_size({'width': 500, 'height': h})
    D.insert_chart(pos, ch, {'object_position': 2, 'description': title})
chart('column', 'Sales by month', '$B$20:$B$32', '$C$20:$C$32', 'B14', 320)
chart('bar', 'Sales by category', '$I$20:$I$31', '$J$20:$J$31', 'H14', 320)
chart('bar', 'Top 10 products', '$A$39:$A$48', '$B$39:$B$48', 'B31', 320)
chart('bar', 'Top 10 customers', '$E$39:$E$48', '$F$39:$F$48', 'H31', 320)
D.freeze_panes(7, 0); D.set_landscape(); D.set_paper(9); D.fit_to_pages(1, 1); D.print_area('A1:N47'); D.set_margins(.4,.4,.4,.4)

# ---- Notes ---------------------------------------------------------------------
N.hide_gridlines(2); N.set_column('A:A', 2); N.set_column('B:B', 40); N.set_column('C:C', 14); N.set_column('D:D', 60)
h1, wrap = F(font_size=13, bold=True), F(text_wrap=True, valign='top')
r = 1
def para(t, f=wrap, h=None):
    global r
    N.merge_range(r, 1, r, 3, t, f)
    if h: N.set_row(r, h)
    r += 1
para('Using the dashboard', h1, 22)
para('Change the four yellow cells on the Dashboard sheet. Every number and chart follows.', h=18); r += 1
para('Adding new sales', h1, 22)
for t in ('1. Paste the new rows under the last row of the Sales sheet, in the first seven columns. The grey columns fill themselves.',
          '2. If a product or a customer is new, add its name under the last row of the Products or Customers sheet.',
          '3. If you forget one, the line above the charts turns red and says which sheet to update.'): para(t, h=18)
para('The month chart always shows the last 13 months in the file. The latest month may not be complete: here, December 2011 stops on the 9th.', h=30); r += 1
para('Cleaning done on the original file', h1, 22)
first = r
for i, (l, v) in enumerate(steps):
    b = i in (0, len(steps)-1)
    N.write(r, 1, l, F(bold=b)); N.set_row(r, 17)
    if i == len(steps)-1: fx(N, f'C{r+1}', f'=C{first+1}-SUM(C{first+2}:C{r})', F(bold=True, num_format='#,##0', top=1))
    else: N.write(r, 2, v, F(bold=b, num_format='#,##0'))
    r += 1
r += 1
para('Choices to know about', h1, 22)
para('The original file has no categories. I sorted the products into them by the words in their names, so a few could sit elsewhere. Change them on the Products sheet.', h=30)
para('Customers have a number in the original file, not a name.', h=18)
para('Part refunds are not subtracted. Sales that were cancelled in full are left out.', h=18); r += 1
para('Source', h1, 22)
para('Real sales of a UK online gift shop: Online Retail, by Daqing Chen, UCI Machine Learning Repository, licence CC BY 4.0. Only Germany and France are used here.', h=30)
N.write_url(r, 1, 'https://archive.ics.uci.edu/dataset/352/online+retail', F(font_color=ACC, underline=1)); r += 1
N.write(r, 1, 'Built by Mohamed Aziz Jabari', F(font_color=SOFT))
N.set_landscape(); N.set_paper(9); N.fit_to_pages(1, 0)
for w, c in ((D, ACC), (N, ACC)): w.set_tab_color(c)
D.activate(); wb.close()
if not vals:
    with tempfile.TemporaryDirectory() as tmp:
        blank = os.path.join(tmp, 'blank.xlsx')
        load_workbook(OUT).save(blank)       # drops the empty values, so LibreOffice computes them all
        subprocess.run(['soffice', '--headless', '--convert-to', 'xlsx', '--outdir', tmp + '/out', blank], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([sys.executable, __file__, tmp + '/out/blank.xlsx'], check=True)
else:
    print('built', OUT)
