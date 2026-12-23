# Excel sales dashboard

Change one of four yellow cells and every number and chart follows. No macros.

[Live page](https://1aziz1.github.io/excel-dashboard/) | [Download the workbook](Sales_Dashboard_Sample.xlsx)

```bash
pip install -r requirements.txt
python build.py         # needs LibreOffice; downloads 45 MB of sales, writes the workbook
pytest                  # compares the workbook with pandas, for six filter settings
```

- `prep.py`: 18,052 lines for Germany and France become 16,501 real sales, and 2,008 products get a category.
- `build.py`: sales, products and customers are Excel tables. Each sale checks the four filters, and the charts add up what is left.

## Limits

The categories come from words in the product names. Part refunds are not subtracted. New products and customers must be added to their lists; the dashboard warns when one is missing.

Data: Online Retail, by Daqing Chen, [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/352/online+retail) (CC BY 4.0).
