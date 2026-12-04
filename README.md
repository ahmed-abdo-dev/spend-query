# spend-query

Ask a question about your spending in plain English, and get the number back.

```
$ python3 -m spendquery "how much did I spend on food in November"
You spent 280.00 EGP on food in November (all years). 3 expenses.

$ python3 -m spendquery "what did I spend the most on in November 2026"
Spending in November 2026, by category:
  1. shopping       2,100.00 EGP  (4 expenses)
  2. bills            760.00 EGP  (3 expenses)
  3. health           695.00 EGP  (2 expenses)
  4. food             280.00 EGP  (3 expenses)
  5. transport        220.00 EGP  (2 expenses)
```

It reads a CSV of expenses, works out what you are asking, filters the rows and
does the arithmetic. Python standard library only: nothing to install, no
internet, no API key.

## Run it

```bash
cd spend-query
python3 -m spendquery "how much did I spend in total"
python3 -m spendquery "how much did I spend on transport in November"
python3 -m spendquery "how much did I spend last month"
python3 -m spendquery "what did I spend the most on in 2026-11"
python3 -m spendquery "top 3 expenses in November"
python3 -m spendquery "list all expenses on food"
python3 -m spendquery help
```

Use your own file with `--file`, and `--today` to pretend a different date (handy
for trying "last month" against sample data):

```bash
python3 -m spendquery --file ~/my-spending.csv "how much did I spend this month"
python3 -m spendquery --today 2026-12-05 "how much did I spend last month"
```

## The CSV format

Four columns, dates as `YYYY-MM-DD`, amounts as plain numbers:

```csv
date,description,category,amount
2026-11-02,koshary lunch,food,50.00
2026-11-06,dentist visit,health,600.00
2026-11-12,bus tickets to Cairo,transport,120.00
```

`data/expenses.csv` is a sample file with 34 rows over three months. The currency
label (`EGP`) is one constant at the top of `spendquery/answer.py`.

## Questions it understands

| You ask | What it does |
| --- | --- |
| "how much did I spend in total" | total for everything |
| "how much did I spend on food" | total for one category |
| "how much did I spend on food in November 2026" | category + month |
| "how much did I spend last month" | works out the previous month |
| "what did I spend the most on" | ranks categories by amount |
| "top 3 expenses" | the biggest single rows |
| "list all expenses on transport" | every matching row, with a total |
| "help" | the examples above, plus the categories in your file |

Time can be a month name ("November"), a month and year ("November 2026"),
`2026-11`, a year ("2026"), "last month" or "this month".

## Run the tests

```bash
cd spend-query
python3 -m unittest discover -s tests -v
```

38 tests cover the parser (which question means what), the CSV loader (including
the error messages for a missing column or a bad date), the answers and the
command line.

## How it is built

| File | What is in it |
| --- | --- |
| `spendquery/parse.py` | turns a sentence into a `Query`: intent, category, month, year, limit |
| `spendquery/answer.py` | loads the CSV, filters the rows, formats the answer |
| `spendquery/cli.py` | the command line: read arguments, call the two modules, print |
| `tests/` | the tests |

The program is split so each part can be tested on its own. `parse()` takes the
list of categories that exist in the file, so it only recognises real ones, and
returns a small dataclass instead of trying to answer anything itself.

### About the "AI" part, honestly

This project is **rule-based**: `parse.py` uses regular expressions to find the
category, the month and the intent. There is no model and no API key, so it is
free to run and always gives the same answer for the same question.

The shape of the program is what matters: one module turns a sentence into
fields, and the rest of the code never sees the sentence. A version that calls a
real language model would change `parse.py` only: send the question and the list
of categories to the model, ask it to reply with JSON like
`{"intent": "total", "category": "food", "month": 11}`, and parse that into the
same `Query`. The tests for `answer.py` would not change at all.

## Ideas for next steps

- read the CSV from a Google Sheet or a bank export
- a `--chart` flag that draws a bar per category in the terminal
- an `add` command that appends a row to the CSV
- the LLM version of `parse.py` described above

---

## بالعربي

تسأل بالعربي؟ لأ، الأسئلة هنا بالإنجليزي. البرنامج بيقرأ ملف CSV للمصروفات
وبيرد على أسئلة زي "how much did I spend on food in November" من غير إنترنت
ومن غير أي API key، لأن التحليل كله بقواعد مكتوبة في `parse.py`.

```bash
cd spend-query
python3 -m spendquery "how much did I spend in total"
python3 -m unittest discover -s tests -v
```
