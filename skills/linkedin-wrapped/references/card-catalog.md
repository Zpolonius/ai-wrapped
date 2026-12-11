# Card catalog and data format

The page is `assets/template.html` filled with one JSON file by `scripts/build_page.py`.
`assets/example-data.json` is a complete, working example; copy it and change the values.

## Top level

| Field | Meaning |
|---|---|
| `lang` | HTML language code, e.g. `da`, `en` |
| `locale` | Number formatting, e.g. `da-DK` (1.014) or `en-GB` (1,014) |
| `title` | Tab title, 2-4 words |
| `look` | Default look: `kvittering` (receipt), `blueprint`, `riso`, `avis` (newspaper), `midnight` (Midnight Kinetic, from zpolonius.dk) |
| `seconds` | Autoplay time per card (default 7) |
| `ui` | Button labels and look names in the person's language |
| `cards` | The story, in order. Start with `cover`, end with `receipt` |

## Fields every card can have

`type`, `tone` (`A`, `B`, `C`, `D` = the four colour fields of the look; alternate them so neighbouring
cards differ), `label` (top left, e.g. "Line 3"), `tag` (top right, one word), `big` (the headline
number or word; a string, or a list of parts like `[{"t":"1"},{"t":" in ","small":true},{"t":"4"}]`),
`count` (a number: the big number counts up from 0 to it; use `pre`/`suf` for text around it, e.g.
`"pre":"kl. "`), `title` (finishes the sentence the big number starts), `text` (one or two lines
above the picture), `quote`, `text2` (below the picture), `src` (where the numbers come from).

Order inside a card is fixed: label, big, title, text, picture, quote, text2, src.

## Card types

| Type | Picture | Its own fields |
|---|---|---|
| `cover` | A tilted order slip | `items`: `[[label, value], ...]` 4-5 rows, last row is the total; `itemsLabel` |
| `bars` | Vertical bars, e.g. per month | `values`, `labels`, `lowBelow` (bars under this are dimmed), `labelAbove` (values at or above it get a number on top), `alt` |
| `dots` | One dot per unit, coloured by group | `total`, `groups` (max 2: `[{n, label}]`), `restLabel`, `alt` |
| `clock` | Radial 24-hour chart | `hours` (`{"0": n, ..., "23": n}`), `highlightFrom`, `highlightTo`, `centerLabel`, `alt` |
| `rows` | Horizontal bars with values | `rows` `[[label, value]]` (8 max), `highlight` (how many from the top are solid), `labelWidth` in em, `accent` (true on dark tones: bars in the highlight colour) |
| `duo` | Before/after bars | `before` and `after`: `{label, value, amount}` |
| `stamps` | Chips, e.g. skill names | `items`, `top` (how many are filled) |
| `weeks` | A row of cells, some lit | `cells` `[{label, ok}]`, `caption`, `alt` |
| `receipt` | A printed receipt with confetti | `rows`, `totalLabel`, `totalValue`, `confetti` (false to turn off) |

## Making a card read well

- The big number and the title form one sentence: "1.014" + "commits. January and November were the year".
- The title states the finding, not the topic ("is your build day", not "Weekdays").
- Keep titles under about 60 characters and `text` to two lines on a phone.
- Put the honest caveat in `src` when a number is a lower bound or an estimate.
- Numbers in data are numbers (`742`), not strings, so they get the right thousands separator.

**Reveal (any card with `big`):** set `"reveal": true` (and optionally `"teaser": "?"`). The teaser shakes for about 2.5 s, then `big` pops in with confetti and the rows unblur. Use it for one surprise card, such as a top fan. Reduced motion shows the answer at once.
