# Vastra

Outfit ideas from Indian shops for your occasion, your budget and the colours you like.

**[Try it in your browser](https://nodenexus.github.io/MyAainaa/)** · **[Open the live app](https://myaainaa.onrender.com)**

[![Vastra, shown in its browser demo](https://nodenexus.github.io/MyAainaa/preview.png)](https://nodenexus.github.io/MyAainaa/)

## What it does

- Knows 113 real items from Myntra, Manyavar, Bewakoof and Amazon, for weddings, festivals, pooja, office, college and every day.
- Tells you why an item is there: within your budget, comes in maroon, a saree.
- Shows the four closest items when nothing fits the budget, instead of an empty page.
- Sorts by match, price, rating or delivery time, and searches by name, shop or colour.
- Keeps saved and bought items in your own browser. There is no account.

## Run it

1. Get the code:
   ```bash
   git clone https://github.com/NodeNexus/MyAainaa.git
   cd MyAainaa
   pip install -r requirements.txt
   python app.py
   ```
2. Open <http://127.0.0.1:5000>.

## How it works

An item gets up to 50 points for the price, 30 for a colour you like and 20 for a garment you like. Above the budget, the points for the price shrink with every rupee. The shops write colours in many ways, so "wine" counts as maroon and "ivory" as white.

## Tested

25 tests for the scores, the search, wrong input and the page itself.

```bash
pytest
```

## Good to know

- The catalogue is from April 2026. Prices and stock may have changed, so check the shop before you buy.
- It suggests clothes by rules. It does not look at photos of you.
- The live app sleeps when nobody uses it and takes about half a minute to wake up.

## Licence

[MIT](LICENSE)
